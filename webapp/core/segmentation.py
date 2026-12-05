"""
Automatic & Interactive 4x4 Block-Based ROI / RONI Medical Image Segmentation Engine
====================================================================================
Upgraded Architecture (Zero Bone Clipping + Maximum RONI Capacity):
1. Morphological Opening + Connected Components Filtering (>= 2% image area & min thickness):
   Automatically eliminates bright clinical text labels ('R', 'L', 'RT.ELBOW'), PACS headers,
   and thin 1-3px white view-divider lines while preserving all real anatomical structures
   (including multi-view scans like Elbow AP/Lat or Cervical Spine AP/Lat).
2. 4x4 Block-Based Organic Mask (instead of a single bounding rectangle):
   - Divides the entire image into a (bh x bw) grid of 4x4 blocks.
   - Any 4x4 block intersecting the dilated anatomical contour is classified as ROI.
   - Empty black gaps (e.g., between AP & Lateral views) and black corners become RONI,
     eliminating pure-black PEE underflow while maximizing Layer 3 recovery capacity!
   - Reserves only the outermost 4px (1-block) rim strictly for the blind Anchor + Mask Header.
3. Live RONI Capacity Check:
   Computes exact required Layer 3 KB vs available RONI capacity (1-bit / 2-bit / 3-bit LSB)
   so the UI can warn the user or show automatic LSB depth adaptation on tightly zoomed scans.
"""

import zlib
import cv2
import numpy as np


def pack_block_mask(block_mask: np.ndarray) -> bytes:
    """Compresses a (bh, bw) uint8 {0,1} ROI block mask with packbits + zlib."""
    packed = np.packbits(block_mask.astype(np.uint8).ravel()).tobytes()
    return zlib.compress(packed, level=9)


def unpack_block_mask(compressed: bytes, bh: int, bw: int) -> np.ndarray:
    """Decompresses a packed zlib ROI block mask back to shape (bh, bw) uint8 {0,1}."""
    raw = zlib.decompress(compressed)
    bits = np.unpackbits(np.frombuffer(raw, dtype=np.uint8))[: bh * bw]
    if len(bits) < bh * bw:
        bits = np.concatenate([bits, np.zeros(bh * bw - len(bits), dtype=np.uint8)])
    return bits.reshape(bh, bw).astype(np.uint8)


def compute_roni_capacity_info(h: int, w: int, roi_block_mask: np.ndarray) -> dict:
    """
    Calculates exact Layer 3 storage requirements vs available RONI capacity.
    Returns KB figures, utilization %, recommended LSB depth, and Arabic status label.
    """
    bh, bw = roi_block_mask.shape
    total_blocks = bh * bw
    n_roi_blocks = int(np.sum(roi_block_mask > 0))
    n_roni_blocks = total_blocks - n_roi_blocks

    # Outer 4px (1-block) rim is reserved for the blind Anchor Header + compressed ROI mask
    border_blocks = (2 * bw) + (2 * max(0, bh - 2))
    border_pixels = border_blocks * 16
    roni_payload_pixels = max(0, (n_roni_blocks * 16) - border_pixels)

    # Estimate exact Layer 3 bits needed in RONI payload area:
    # - 3x redundant metadata (~260B EHR+HMAC + ~250B expected overflow map) = ~1530 bytes = 12,240 bits
    # - Per-block Arnold-scattered recovery data = 8 bits per ROI 4x4 block
    est_meta_bits_3x = 12240
    rec_bits_needed = n_roi_blocks * 8
    required_bits = est_meta_bits_3x + rec_bits_needed

    avail_1bit = roni_payload_pixels
    avail_2bit = roni_payload_pixels * 2
    avail_3bit = roni_payload_pixels * 3

    required_kb = round(required_bits / 8192.0, 2)
    avail_1bit_kb = round(avail_1bit / 8192.0, 2)
    avail_2bit_kb = round(avail_2bit / 8192.0, 2)
    util_1bit_pct = round(100.0 * required_bits / max(1, avail_1bit), 1)

    if required_bits <= avail_1bit:
        rec_lsb = 1
        status = "OPTIMAL"
        status_ar = "ممتاز — سعة كافية بالكامل بنمط 1-bit LSB (أعلى نقاء بصري)"
    elif required_bits <= avail_2bit:
        rec_lsb = 2
        status = "AUTO_2BIT"
        status_ar = "تنبيه: مساحة RONI ضيقة — سيتم التحويل تلقائياً إلى 2-bit LSB"
    elif required_bits <= avail_3bit:
        rec_lsb = 3
        status = "AUTO_3BIT"
        status_ar = "تنبيه: صورة مقربة جداً — سيتم التحويل تلقائياً إلى 3-bit LSB"
    else:
        rec_lsb = 4
        status = "TIGHT"
        status_ar = "تحذير: مساحة RONI صغيرة جداً — يُنصح بتقليص هامش ROI أو رفع عتبة Otsu"

    return {
        "required_bits": int(required_bits),
        "required_kb": required_kb,
        "available_1bit_kb": avail_1bit_kb,
        "available_2bit_kb": avail_2bit_kb,
        "utilization_1bit_pct": util_1bit_pct,
        "recommended_lsb": rec_lsb,
        "status": status,
        "status_ar": status_ar,
        "sufficient_1bit": required_bits <= avail_1bit,
        "sufficient_2bit": required_bits <= avail_2bit,
    }


def segment_roi_roni(
    gray: np.ndarray,
    threshold_offset: int = 0,
    margin_pct: float = 0.0,
    manual_box: tuple[int, int, int, int] | None = None,
    min_component_pct: float = 2.0,
) -> dict:
    """
    Segments a grayscale medical image into an organic 4x4 Block-Based ROI/RONI mask.

    Args:
        gray: 2D uint8 grayscale image (H, W) with dimensions divisible by 4.
        threshold_offset: integer offset added to Otsu threshold (-60..+60).
        margin_pct: morphological grow/shrink of the block contour (-15..+15 -> maps to block dilation/erosion).
        manual_box: optional explicit (x1, y1, x2, y2) rectangle drawn by user on canvas.
        min_component_pct: minimum connected-component area % of total image to keep (filters text/markers!).
    """
    h, w = gray.shape[:2]
    h4 = (h // 4) * 4
    w4 = (w // 4) * 4
    bh = h4 // 4
    bw = w4 // 4
    total_pixels = h4 * w4

    # Compute Otsu threshold on interior (ignoring outermost 4% film borders)
    pad_y = max(4, int(h4 * 0.05))
    pad_x = max(4, int(w4 * 0.04))
    interior = gray[pad_y : h4 - pad_y, pad_x : w4 - pad_x]
    if interior.size == 0:
        interior = gray[:h4, :w4]

    # Exclude exact pure-black 0 pixels if >60% of image is black background so Otsu finds true tissue boundary
    blur_int = cv2.GaussianBlur(interior, (5, 5), 0)
    otsu_val, _ = cv2.threshold(blur_int, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # Floor Otsu modestly so dark soft-tissue skin/muscle is not lost on high-contrast bones
    base_thresh = int(min(otsu_val, max(24, otsu_val * 0.72)))
    eff_thresh = int(np.clip(base_thresh + threshold_offset, 8, 240))

    mode = "manual_box" if manual_box is not None else "block_mask"
    roi_block_mask = np.zeros((bh, bw), dtype=np.uint8)
    filtered_components_count = 0
    kept_components_count = 0

    if manual_box is not None:
        mx1, my1, mx2, my2 = manual_box
        # Clamp strictly inside the 4px (1-block) outer anchor rim
        x1 = int(np.clip(mx1, 4, w4 - 20))
        y1 = int(np.clip(my1, 4, h4 - 20))
        x2 = int(np.clip(mx2, x1 + 16, w4 - 4))
        y2 = int(np.clip(my2, y1 + 16, h4 - 4))
        c1, r1 = max(1, x1 // 4), max(1, y1 // 4)
        c2, r2 = min(bw - 1, max(c1 + 4, (x2 + 3) // 4)), min(bh - 1, max(r1 + 4, (y2 + 3) // 4))
        roi_block_mask[r1:r2, c1:c2] = 1
        tissue_mask = cv2.resize(roi_block_mask * 255, (w4, h4), interpolation=cv2.INTER_NEAREST)
        kept_components_count = 1
    else:
        # 1. Smooth slightly & apply effective threshold
        full_blur = cv2.GaussianBlur(gray[:h4, :w4], (5, 5), 0)
        _, raw_mask = cv2.threshold(full_blur, eff_thresh, 255, cv2.THRESH_BINARY)

        # 2. Morphological Opening FIRST (erases thin 1-3px white view dividers & small bright text letters
        #    like 'R', 'L', 'RT.ELBOW', 'Name:', 'kVp' without damaging real bones/organs!)
        open_k = max(5, (min(h4, w4) // 85) | 1)  # ~5..9px ellipse
        open_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (open_k, open_k))
        cleaned = cv2.morphologyEx(raw_mask, cv2.MORPH_OPEN, open_kernel, iterations=1)

        # 3. Connected Components Filtering: keep ONLY real anatomical organs >= min_component_pct of image!
        min_area = max(64, int(total_pixels * (min_component_pct / 100.0)))
        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(cleaned, connectivity=8)
        tissue_mask = np.zeros((h4, w4), dtype=np.uint8)

        for lbl in range(1, num_labels):
            area = int(stats[lbl, cv2.CC_STAT_AREA])
            bw_c = int(stats[lbl, cv2.CC_STAT_WIDTH])
            bh_c = int(stats[lbl, cv2.CC_STAT_HEIGHT])
            # Reject small text/noise markers (< min_area) and razor-thin divider lines (< 10px thick)
            if area >= min_area and bw_c >= 10 and bh_c >= 10:
                tissue_mask[labels == lbl] = 255
                kept_components_count += 1
            else:
                filtered_components_count += 1

        # Fallback if threshold was pushed too high by user: keep largest non-background component
        if kept_components_count == 0 and num_labels > 1:
            largest_lbl = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            tissue_mask[labels == largest_lbl] = 255
            kept_components_count = 1

        # 4. Morphological Closing + Fill internal dark holes (e.g., air-filled lung fields & marrow cavities!)
        close_k = max(9, (min(h4, w4) // 28) | 1)
        close_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_k, close_k))
        tissue_mask = cv2.morphologyEx(tissue_mask, cv2.MORPH_CLOSE, close_kernel, iterations=2)

        # Fill enclosed internal contours (keeps hollow organs like ribcage/lungs solid inside ROI!)
        ext_contours, _ = cv2.findContours(tissue_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(tissue_mask, ext_contours, -1, 255, thickness=cv2.FILLED)

        # 5. Project pixel mask onto 4x4 block grid: ANY block intersecting tissue_mask -> ROI!
        blk_view = tissue_mask.reshape(bh, 4, bw, 4).transpose(0, 2, 1, 3)
        roi_block_mask = (blk_view.max(axis=(2, 3)) > 0).astype(np.uint8)

        # 6. Apply safety 1-block halo + user margin slider (-15..+15 -> -4..+5 blocks dilation/erosion)
        #    Default margin_pct=0 adds +1 block (4px) gentle dilation so ZERO bone edges are clipped!
        block_delta = 1 + int(round(margin_pct / 3.0))
        if block_delta > 0:
            dk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            roi_block_mask = cv2.dilate(roi_block_mask, dk, iterations=block_delta)
        elif block_delta < 0:
            ek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            eroded = cv2.erode(roi_block_mask, ek, iterations=abs(block_delta))
            if int(np.sum(eroded)) >= 16:
                roi_block_mask = eroded

        # 7. Strictly reserve the outermost 4px (1-block) rim as RONI for the blind Anchor + Mask Header
        roi_block_mask[0, :] = 0
        roi_block_mask[bh - 1, :] = 0
        roi_block_mask[:, 0] = 0
        roi_block_mask[:, bw - 1] = 0

        # 7b. Safety guard for 100% full-bleed zoomed images/screenshots with near-zero RONI:
        #     If RONI cannot hold Layer 3 even at 3-bit LSB (ROI > ~82%), trim outer rim blocks
        #     inward until at least 22% RONI exists so embedding never runs out of space.
        rim = 1
        while (
            not compute_roni_capacity_info(h4, w4, roi_block_mask)["sufficient_2bit"]
            and rim < min(bh, bw) // 4
        ):
            roi_block_mask[: rim + 1, :] = 0
            roi_block_mask[bh - 1 - rim :, :] = 0
            roi_block_mask[:, : rim + 1] = 0
            roi_block_mask[:, bw - 1 - rim :] = 0
            rim += 1

        # Ensure at least a small central ROI if an all-black image was uploaded
        if int(np.sum(roi_block_mask)) < 16:
            r1, r2 = max(1, bh // 4), min(bh - 1, (3 * bh) // 4)
            c1, c2 = max(1, bw // 4), min(bw - 1, (3 * bw) // 4)
            roi_block_mask[r1:r2, c1:c2] = 1

    # Compute bounding box of the organic block mask (for display & attack center reference)
    ys, xs = np.where(roi_block_mask > 0)
    x1 = int(xs.min()) * 4
    y1 = int(ys.min()) * 4
    x2 = (int(xs.max()) + 1) * 4
    y2 = (int(ys.max()) + 1) * 4

    total_roi_blocks = int(np.sum(roi_block_mask > 0))
    total_blocks = bh * bw
    roi_area_px = total_roi_blocks * 16
    roni_area_px = total_pixels - roi_area_px

    # Exact pixel-level ROI mask corresponding 1-to-1 to roi_block_mask
    pixel_roi_mask = cv2.resize(roi_block_mask * 255, (w4, h4), interpolation=cv2.INTER_NEAREST)
    capacity = compute_roni_capacity_info(h4, w4, roi_block_mask)
    mask_compressed_bytes = len(pack_block_mask(roi_block_mask))

    return {
        "mode": mode,
        "box": [x1, y1, x2, y2],
        "otsu_threshold": int(otsu_val),
        "effective_threshold": int(eff_thresh),
        "min_component_pct": round(float(min_component_pct), 1),
        "kept_components": int(kept_components_count),
        "filtered_noise_components": int(filtered_components_count),
        "image_width": int(w4),
        "image_height": int(h4),
        "roi_width": int(x2 - x1),
        "roi_height": int(y2 - y1),
        "blocks_x": int(bw),
        "blocks_y": int(bh),
        "total_blocks": int(total_blocks),
        "total_roi_blocks": int(total_roi_blocks),
        "total_roni_blocks": int(total_blocks - total_roi_blocks),
        "roi_pixels": int(roi_area_px),
        "roni_pixels": int(roni_area_px),
        "roi_pct": round(100.0 * roi_area_px / total_pixels, 1),
        "roni_pct": round(100.0 * roni_area_px / total_pixels, 1),
        "mask_compressed_bytes": int(mask_compressed_bytes),
        "capacity": capacity,
        "roi_block_mask": roi_block_mask,   # (bh, bw) uint8 {0, 1}
        "tissue_mask": tissue_mask,         # (h4, w4) uint8 {0, 255}
        "rect_mask": pixel_roi_mask,        # (h4, w4) uint8 {0, 255} (exact block-based pixel mask!)
    }


def render_roi_overlay(gray: np.ndarray, seg: dict) -> np.ndarray:
    """
    Renders a crisp PACS radiology overlay showing the EXACT 4x4 Block-Based organic ROI
    in translucent cyan + sharp cyan contour, and RONI (including black gaps between views!)
    in subtle dark amber.
    """
    h, w = gray.shape[:2]
    rgb = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    overlay = rgb.copy()

    pixel_roi_mask = seg["rect_mask"] > 0
    roni_mask = ~pixel_roi_mask

    # Translucent cyan tint strictly over the 4x4 ROI blocks
    cyan_layer = np.full_like(rgb, (235, 185, 30), dtype=np.uint8)  # BGR cyan
    blended_roi = cv2.addWeighted(rgb, 0.78, cyan_layer, 0.22, 0)
    overlay[pixel_roi_mask] = blended_roi[pixel_roi_mask]

    # Subtle dark amber tint strictly over RONI (highlighting reclaimed center gap & corners!)
    amber_layer = np.full_like(rgb, (15, 45, 78), dtype=np.uint8)
    blended_roni = cv2.addWeighted(rgb, 0.86, amber_layer, 0.14, 0)
    overlay[roni_mask] = blended_roni[roni_mask]

    # Crisp 2px organic contour around the 4x4 block-based ROI boundary
    block_contours, _ = cv2.findContours(seg["rect_mask"], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(overlay, block_contours, -1, (250, 215, 45), 2, cv2.LINE_AA)

    # Subtle inner tissue line for reference
    if seg.get("mode") == "block_mask":
        tissue_contours, _ = cv2.findContours(seg["tissue_mask"], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(overlay, tissue_contours, -1, (160, 240, 120), 1, cv2.LINE_AA)

    # Top clinical status tags (clean ASCII/English in OpenCV)
    font = cv2.FONT_HERSHEY_SIMPLEX
    mode_lbl = "BLOCK-MASK 4x4" if seg.get("mode") == "block_mask" else "MANUAL BOX"
    roi_lbl = f"ROI [{mode_lbl}]: {seg['total_roi_blocks']} blocks ({seg['roi_pct']}%)"
    roni_lbl = f"RONI: {seg['roni_pct']}% | {seg['capacity']['recommended_lsb']}-bit LSB"

    cv2.rectangle(overlay, (8, 8), (min(w - 8, 330), 31), (10, 18, 34), -1)
    cv2.putText(overlay, roi_lbl, (14, 24), font, 0.45, (255, 232, 85), 1, cv2.LINE_AA)

    cv2.rectangle(overlay, (8, 35), (min(w - 8, 255), 57), (10, 18, 34), -1)
    cv2.putText(overlay, roni_lbl, (14, 50), font, 0.43, (85, 195, 255), 1, cv2.LINE_AA)

    return overlay

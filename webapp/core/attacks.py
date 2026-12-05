"""
Clinical Attack Simulator & Quantitative Evaluation Metrics Engine
==================================================================
Upgraded for Arbitrary 4x4 Block-Based Organic ROI Masks:
- Uses Distance Transform on the organic ROI mask so preset malicious attacks
  (lesion_erase, lesion_add, copy_move) ALWAYS target real anatomical tissue
  (never landing in empty black gaps between multi-view scans like Elbow AP/Lat!).
- Computes exact masked ROI PSNR/SSIM/MSE and block-level Localization Precision/Recall/F1.
"""

import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim_metric


def compute_image_metrics(
    ref_gray: np.ndarray,
    test_gray: np.ndarray,
    mask: np.ndarray | None = None,
) -> dict:
    """
    Computes exact MSE, PSNR (dB), and SSIM between two uint8 grayscale images.
    If `mask` (2D bool or uint8 > 0) is provided, MSE & PSNR are computed strictly over
    masked pixels (e.g., exact organic ROI!), and SSIM is computed over the image's ROI region.
    """
    a = ref_gray.astype(np.float64)
    b = test_gray.astype(np.float64)
    if mask is not None:
        m = mask > 0
        if np.any(m):
            diff = a[m] - b[m]
            mse = float(np.mean(diff * diff))
        else:
            mse = 0.0
    else:
        mse = float(np.mean((a - b) ** 2))

    if mse == 0.0:
        psnr = float("inf")
        psnr_display = "∞ dB (Exact 100%)"
    else:
        psnr = float(10.0 * np.log10((255.0 ** 2) / mse))
        psnr_display = f"{psnr:.2f} dB"

    try:
        if mask is not None and np.any(mask > 0):
            _, ssim_map = ssim_metric(ref_gray, test_gray, data_range=255, full=True)
            ssim_val = float(np.mean(ssim_map[mask > 0]))
        else:
            ssim_val = float(ssim_metric(ref_gray, test_gray, data_range=255))
    except Exception:
        ssim_val = 1.0 if mse == 0.0 else 0.0

    return {
        "mse": round(mse, 6),
        "psnr": round(psnr, 2) if np.isfinite(psnr) else None,
        "psnr_infinite": not np.isfinite(psnr),
        "psnr_display": psnr_display,
        "ssim": round(ssim_val, 5),
    }


def compute_localization_scores(
    gt_mask_full: np.ndarray,
    detected_grid: np.ndarray,
    roi_block_mask: np.ndarray,
) -> dict:
    """
    Computes block-level Precision, Recall, and F1-Score strictly over ROI 4x4 blocks
    against a known ground-truth tamper pixel mask.
    """
    bh, bw = roi_block_mask.shape
    h4, w4 = bh * 4, bw * 4
    gt_grid = (
        gt_mask_full[:h4, :w4]
        .reshape(bh, 4, bw, 4)
        .transpose(0, 2, 1, 3)
        .reshape(bh, bw, 16)
        .max(axis=2)
        > 0
    ).astype(np.uint8)
    # Only blocks inside the organic ROI are evaluated by Layer 2
    in_roi = roi_block_mask > 0
    gt_blocks = gt_grid & in_roi.astype(np.uint8)
    det_blocks = detected_grid & in_roi.astype(np.uint8)

    tp = int(np.sum((det_blocks == 1) & (gt_blocks == 1)))
    fp = int(np.sum((det_blocks == 1) & (gt_blocks == 0)))
    fn = int(np.sum((det_blocks == 0) & (gt_blocks == 1)))

    precision = (tp / (tp + fp)) if (tp + fp) > 0 else 1.0
    recall = (tp / (tp + fn)) if (tp + fn) > 0 else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision * 100.0, 2),
        "recall": round(recall * 100.0, 2),
        "f1_score": round(f1 * 100.0, 2),
    }


def _find_anatomical_anchor_point(
    roi_block_mask: np.ndarray,
    prefer_side: str = "best",
) -> tuple[int, int, int]:
    """
    Finds a guaranteed deep-interior pixel (cx, cy) and safe radius inside the organic ROI mask
    using Euclidean distance transform — works cleanly even on split multi-view scans!
    """
    bh, bw = roi_block_mask.shape
    px_mask = cv2.resize(roi_block_mask * 255, (bw * 4, bh * 4), interpolation=cv2.INTER_NEAREST)
    dist = cv2.distanceTransform(px_mask, cv2.DIST_L2, 5)

    if prefer_side == "left":
        sub = dist.copy()
        sub[:, sub.shape[1] // 2 :] = 0
        if float(sub.max()) >= 14.0:
            dist = sub
    elif prefer_side == "right":
        sub = dist.copy()
        sub[:, : sub.shape[1] // 2] = 0
        if float(sub.max()) >= 14.0:
            dist = sub

    max_idx = int(np.argmax(dist))
    cy, cx = divmod(max_idx, dist.shape[1])
    max_r = int(dist[cy, cx])
    safe_r = max(12, min(28, int(max_r * 0.45)))
    return int(cx), int(cy), int(safe_r)


def apply_attack(
    gray: np.ndarray,
    attack_type: str,
    params: dict,
    roi_block_mask: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, str]:
    """
    Applies a specified clinical attack to `gray`.
    Returns: (attacked_gray, ground_truth_tamper_mask, description_ar)
    """
    h, w = gray.shape
    out = gray.copy()
    gt_mask = np.zeros((h, w), dtype=np.uint8)

    if attack_type == "jpeg":
        qf = int(np.clip(params.get("quality", 70), 5, 100))
        ok, enc = cv2.imencode(".jpg", out, [int(cv2.IMWRITE_JPEG_QUALITY), qf])
        if ok:
            out = cv2.imdecode(enc, cv2.IMREAD_GRAYSCALE)
        gt_mask = (out != gray).astype(np.uint8) * 255
        desc = f"ضغط فقداني JPEG Compression (QF = {qf})"

    elif attack_type == "gaussian_noise":
        var = float(np.clip(params.get("variance", 0.003), 0.0001, 0.05))
        sigma = np.sqrt(var) * 255.0
        rng = np.random.default_rng(42)
        noise = rng.normal(0.0, sigma, size=out.shape)
        out = np.clip(out.astype(np.float64) + noise, 0, 255).astype(np.uint8)
        gt_mask = (out != gray).astype(np.uint8) * 255
        desc = f"تشويش غاوسي Gaussian Noise (σ² = {var})"

    elif attack_type == "salt_pepper":
        density = float(np.clip(params.get("density", 0.02), 0.001, 0.25))
        rng = np.random.default_rng(42)
        r = rng.random(out.shape)
        out[r < density / 2.0] = 0
        out[(r >= density / 2.0) & (r < density)] = 255
        gt_mask = (out != gray).astype(np.uint8) * 255
        desc = f"تشويش الملح والفلفل Salt & Pepper (d = {density})"

    elif attack_type == "median_filter":
        k = int(params.get("ksize", 3))
        k = k if k % 2 == 1 else k + 1
        k = max(3, min(9, k))
        out = cv2.medianBlur(out, k)
        gt_mask = (out != gray).astype(np.uint8) * 255
        desc = f"فلتر وسيطي Median Filter ({k}×{k})"

    elif attack_type == "gaussian_blur":
        k = int(params.get("ksize", 3))
        k = k if k % 2 == 1 else k + 1
        k = max(3, min(9, k))
        out = cv2.GaussianBlur(out, (k, k), 0)
        gt_mask = (out != gray).astype(np.uint8) * 255
        desc = f"تنعيم غاوسي Gaussian Blur ({k}×{k})"

    elif attack_type == "crop":
        pct = float(np.clip(params.get("percent", 15), 5, 45))
        crop_w = int(w * (pct / 100.0))
        out[:, w - crop_w :] = 0
        gt_mask[:, w - crop_w :] = 255
        desc = f"هجوم الاقتطاع Cropping Attack ({pct:.0f}% من الحافة اليمنى)"

    elif attack_type == "lesion_erase":
        cx, cy, rad = _find_anatomical_anchor_point(roi_block_mask, prefer_side="best")
        cv2.circle(out, (cx, cy), rad, 18, -1)
        cv2.circle(gt_mask, (cx, cy), rad, 255, -1)
        desc = f"تزوير طبي: محو نسيج/ورم داخل ROI (نصف قطر {rad}px)"

    elif attack_type == "lesion_add":
        cx, cy, rad = _find_anatomical_anchor_point(roi_block_mask, prefer_side="left")
        patch = np.zeros_like(out, dtype=np.float32)
        cv2.circle(patch, (cx, cy), rad, 225.0, -1)
        patch = cv2.GaussianBlur(patch, (0, 0), max(2.0, rad / 4.0))
        m = patch > 15
        out[m] = np.clip(out[m].astype(np.float32) * 0.3 + patch[m] * 0.7, 0, 255).astype(np.uint8)
        gt_mask[m] = 255
        desc = f"تزوير طبي: حقن عقدة/ورم مصطنع داخل ROI (نصف قطر {rad}px)"

    elif attack_type == "copy_move":
        # Pick two distinct deep-interior anatomical points inside the organic ROI
        sx, sy, sr = _find_anatomical_anchor_point(roi_block_mask, prefer_side="left")
        dx, dy, dr = _find_anatomical_anchor_point(roi_block_mask, prefer_side="right")
        half = max(12, min(22, sr, dr))
        # Ensure source & destination don't overlap identically
        if abs(dx - sx) < half * 2 and abs(dy - sy) < half * 2:
            dx = min(w - half - 8, sx + half * 2)
            dy = min(h - half - 8, sy + half)
        sy1, sy2 = max(4, sy - half), min(h - 4, sy + half)
        sx1, sx2 = max(4, sx - half), min(w - 4, sx + half)
        ph, pw = sy2 - sy1, sx2 - sx1
        dy1 = max(4, min(h - 4 - ph, dy - ph // 2))
        dx1 = max(4, min(w - 4 - pw, dx - pw // 2))
        out[dy1 : dy1 + ph, dx1 : dx1 + pw] = gray[sy1 : sy1 + ph, sx1 : sx1 + pw]
        gt_mask[dy1 : dy1 + ph, dx1 : dx1 + pw] = 255
        desc = f"هجوم النسخ واللصق Copy-Move داخل ROI ({pw}×{ph}px)"

    elif attack_type == "brush":
        strokes = params.get("strokes", [])
        for st in strokes:
            mode = st.get("mode", "erase")
            radius = max(4, int(st.get("radius", 16)))
            pts = st.get("points", [])
            if not pts:
                continue
            stroke_mask = np.zeros((h, w), dtype=np.uint8)
            for i in range(len(pts)):
                px, py = int(pts[i][0]), int(pts[i][1])
                cv2.circle(stroke_mask, (px, py), radius, 255, -1)
                if i > 0:
                    p0x, p0y = int(pts[i - 1][0]), int(pts[i - 1][1])
                    cv2.line(stroke_mask, (p0x, p0y), (px, py), 255, radius * 2)
            m = stroke_mask > 0
            if mode == "erase":
                out[m] = 15
            elif mode == "add":
                out[m] = 238
            elif mode == "smudge":
                blurred = cv2.GaussianBlur(out, (31, 31), 9)
                out[m] = blurred[m]
            gt_mask[m] = 255
        desc = f"تزوير يدوي بالفرشاة التفاعلية ({len(strokes)} ضربات فرشاة)"

    else:
        desc = "بدون هجوم (صورة أصلية موسومة)"

    return out, gt_mask, desc

"""
Layer 2: Reversible Integrity Protection & Block-Level Tamper Localization
==========================================================================
Upgraded for Arbitrary 4x4 Block-Based Organic ROI Masks:
- Operates ONLY on true anatomical 4x4 ROI blocks (selected by `roi_block_mask`),
  skipping black background gaps/corners so PEE avoids underflow and achieves higher PSNR!
- Intra-Block Rhombus Prediction-Error Expansion (PEE) strictly inside each 4x4 ROI block:
  * 8 checkerboard white reference pixels remain 100% unmodified.
  * 8 black embeddable pixels predicted strictly from intra-block white neighbors.
  * Zero cross-block error propagation!
- 6-bit Per-Block Cryptographic HMAC-SHA256 Seal bound to:
  (original 4x4 block pixels, true global (r, c) grid position, EHR digest, Secret Key K).
- 1-bit zlib Skip Mask guarantees MATHEMATICALLY EXACT 100% Reversibility
  (MSE = 0.0, PSNR = infinity dB, SSIM = 1.0000) whenever ROI is genuine!
"""

import zlib
import cv2
import numpy as np

from .hmac_engine import MedicalHMACEngine

# 8 checkerboard embeddable positions inside a 4x4 block, ordered best-predictor first.
BLACK_POSITIONS = [
    (1, 2, [(0, 2), (1, 1), (1, 3), (2, 2)]),
    (2, 1, [(1, 1), (2, 0), (2, 2), (3, 1)]),
    (0, 1, [(0, 0), (0, 2), (1, 1)]),
    (1, 0, [(0, 0), (1, 1), (2, 0)]),
    (2, 3, [(1, 3), (2, 2), (3, 3)]),
    (3, 2, [(2, 2), (3, 1), (3, 3)]),
    (0, 3, [(0, 2), (1, 3)]),
    (3, 0, [(2, 0), (3, 1)]),
]


def _predict_black_pixels(blocks_i16: np.ndarray) -> np.ndarray:
    """Vectorized intra-block Rhombus prediction for all 8 black squares -> shape (N, 8)."""
    n = blocks_i16.shape[0]
    preds = np.empty((n, 8), dtype=np.int16)
    for k, (_, _, nbrs) in enumerate(BLACK_POSITIONS):
        acc = np.zeros(n, dtype=np.int32)
        for nr, nc in nbrs:
            acc += blocks_i16[:, nr, nc]
        preds[:, k] = (acc // len(nbrs)).astype(np.int16)
    return preds


def _extract_black_pixels(blocks_i16: np.ndarray) -> np.ndarray:
    n = blocks_i16.shape[0]
    vals = np.empty((n, 8), dtype=np.int16)
    for k, (r, c, _) in enumerate(BLACK_POSITIONS):
        vals[:, k] = blocks_i16[:, r, c]
    return vals


def _write_black_pixels(blocks_u8: np.ndarray, vals: np.ndarray) -> None:
    for k, (r, c, _) in enumerate(BLACK_POSITIONS):
        blocks_u8[:, r, c] = vals[:, k].astype(np.uint8)


def pack_overflow_map(skip_mask: np.ndarray) -> bytes:
    """Compresses a 1-bit-per-black-pixel skip mask (shape (n_blocks, 8)) with zlib."""
    if not np.any(skip_mask):
        return b""
    packed = np.packbits(skip_mask.astype(np.uint8).ravel()).tobytes()
    return zlib.compress(packed, level=9)


def unpack_overflow_map(compressed: bytes, n_blocks: int) -> np.ndarray:
    """Decompresses 1-bit skip mask into boolean array of shape (n_blocks, 8)."""
    if not compressed:
        return np.zeros((n_blocks, 8), dtype=bool)
    try:
        raw = zlib.decompress(compressed)
        bits = np.unpackbits(np.frombuffer(raw, dtype=np.uint8))[: n_blocks * 8]
        if len(bits) < n_blocks * 8:
            pad = np.zeros(n_blocks * 8 - len(bits), dtype=np.uint8)
            bits = np.concatenate([bits, pad])
        return bits.reshape(n_blocks, 8).astype(bool)
    except Exception:
        return np.zeros((n_blocks, 8), dtype=bool)


def embed_layer2_roi(
    gray: np.ndarray,
    roi_block_mask: np.ndarray,
    ehr: dict,
    hmac_engine: MedicalHMACEngine,
    auth_bits: int = 6,
    pee_threshold: int = 7,
    chained: bool = False,
) -> dict:
    """
    Embeds Layer 2 Reversible Block-HMAC seals into EVERY 4x4 block where `roi_block_mask == 1`.
    Returns modified image, 1D ordered recovery bytes (8 bits/block), and compressed 1-bit skip mask.
    """
    bh, bw = roi_block_mask.shape
    h4, w4 = bh * 4, bw * 4

    all_blocks = gray[:h4, :w4].reshape(bh, 4, bw, 4).transpose(0, 2, 1, 3).copy()
    roi_coords = np.argwhere(roi_block_mask > 0)  # (n_blocks, 2) -> (r_idx, c_idx)
    n_blocks = int(len(roi_coords))

    if n_blocks == 0:
        raise ValueError("قناع الـ ROI فارغ! يرجى تعديل عتبة Otsu أو اختيار منطقة صالحة.")

    blocks_orig = all_blocks[roi_coords[:, 0], roi_coords[:, 1]].copy()  # (n_blocks, 4, 4)
    blocks_i16 = blocks_orig.astype(np.int16)

    # 1. Compute 8-bit Recovery Descriptor per ROI 4x4 block (6-bit mean + 2-bit std)
    flat_f = blocks_orig.reshape(n_blocks, 16).astype(np.float32)
    means = np.mean(flat_f, axis=1)
    stds = np.std(flat_f, axis=1)
    mu6 = np.clip((np.round(means).astype(np.int32) >> 2), 0, 63).astype(np.uint8)
    sigma2 = np.zeros(n_blocks, dtype=np.uint8)
    sigma2[stds >= 4.0] = 1
    sigma2[stds >= 10.0] = 2
    sigma2[stds >= 22.0] = 3
    recovery_bytes = ((mu6 << 2) | sigma2).astype(np.uint8)

    # 2. Compute per-block cryptographic HMAC-SHA256 seals bound to exact global (r_idx, c_idx)
    ehr_digest = hmac_engine.ehr_binding_digest(ehr)
    seals = np.empty(n_blocks, dtype=np.uint16)
    prev_seal = 0
    for idx in range(n_blocks):
        r_idx = int(roi_coords[idx, 0])
        c_idx = int(roi_coords[idx, 1])
        s = hmac_engine.compute_block_seal(
            blocks_orig[idx],
            r_idx,
            c_idx,
            ehr_digest,
            auth_bits=auth_bits,
            prev_seal=prev_seal,
            chained=chained,
        )
        seals[idx] = s
        prev_seal = s

    # 3. Intra-Block Rhombus PEE Embedding (Vectorized fast path + exact 1-bit overflow safety)
    preds = _predict_black_pixels(blocks_i16)
    orig_vals = _extract_black_pixels(blocks_i16)
    new_vals = orig_vals.copy()

    T = int(pee_threshold)
    M = T + 1
    skip_mask = np.zeros((n_blocks, 8), dtype=np.uint8)
    bits_embedded_counts = np.zeros(n_blocks, dtype=np.uint8)

    errors = orig_vals - preds
    exp_lo = preds + 2 * errors
    exp_hi = exp_lo + 1
    can_expand = (errors >= -T) & (errors <= T) & (exp_lo >= 0) & (exp_hi <= 255)
    fast_mask = np.all(can_expand[:, :auth_bits], axis=1)

    if np.any(fast_mask):
        fast_indices = np.where(fast_mask)[0]
        fast_seals = seals[fast_indices]
        for k in range(auth_bits):
            bit_k = ((fast_seals >> (auth_bits - 1 - k)) & 1).astype(np.int16)
            new_vals[fast_indices, k] = (
                preds[fast_indices, k] + 2 * errors[fast_indices, k] + bit_k
            )
        bits_embedded_counts[fast_indices] = auth_bits

    slow_indices = np.where(~fast_mask)[0]
    for idx in slow_indices:
        seal_val = int(seals[idx])
        embedded = 0
        for k in range(8):
            if embedded >= auth_bits:
                break
            x = int(orig_vals[idx, k])
            xh = int(preds[idx, k])
            e = x - xh

            if -T <= e <= T:
                bit = (seal_val >> (auth_bits - 1 - embedded)) & 1
                cand = xh + 2 * e + bit
                if 0 <= cand <= 255:
                    new_vals[idx, k] = cand
                    embedded += 1
                else:
                    skip_mask[idx, k] = 1
            elif e > T:
                cand = x + M
                if cand <= 255:
                    new_vals[idx, k] = cand
                else:
                    skip_mask[idx, k] = 1
            else:
                cand = x - T
                if cand >= 0:
                    new_vals[idx, k] = cand
                else:
                    skip_mask[idx, k] = 1
        bits_embedded_counts[idx] = embedded

    blocks_wm = blocks_orig.copy()
    _write_black_pixels(blocks_wm, new_vals)
    all_blocks[roi_coords[:, 0], roi_coords[:, 1]] = blocks_wm

    out_gray = gray.copy()
    out_gray[:h4, :w4] = all_blocks.transpose(0, 2, 1, 3).reshape(h4, w4)

    overflow_count = int(np.sum(skip_mask))
    overflow_bytes = pack_overflow_map(skip_mask)

    diff = blocks_orig.astype(np.float64) - blocks_wm.astype(np.float64)
    roi_mse = float(np.mean(diff * diff))
    roi_psnr = float(10.0 * np.log10((255.0 ** 2) / roi_mse)) if roi_mse > 0 else float("inf")

    return {
        "watermarked_gray": out_gray,
        "recovery_bytes": recovery_bytes,
        "overflow_bytes": overflow_bytes,
        "overflow_count": overflow_count,
        "total_blocks": n_blocks,
        "blocks_x": int(bw),
        "blocks_y": int(bh),
        "avg_bits_per_block": round(float(np.mean(bits_embedded_counts)), 2),
        "total_auth_bits_embedded": int(np.sum(bits_embedded_counts)),
        "roi_wm_psnr": round(roi_psnr, 2) if np.isfinite(roi_psnr) else 999.0,
        "roi_wm_mse": round(roi_mse, 4),
    }


def verify_and_reverse_layer2_roi(
    suspect_gray: np.ndarray,
    roi_block_mask: np.ndarray,
    ehr: dict,
    hmac_engine: MedicalHMACEngine,
    overflow_bytes: bytes,
    auth_bits: int = 6,
    pee_threshold: int = 7,
    chained: bool = False,
    morph_cleanup: bool = True,
) -> dict:
    """
    Performs Layer 2 Inverse PEE + Exact Reversibility + Block-HMAC Verification
    over an arbitrary (bh, bw) organic `roi_block_mask`.
    """
    bh, bw = roi_block_mask.shape
    h4, w4 = bh * 4, bw * 4

    all_blocks = suspect_gray[:h4, :w4].reshape(bh, 4, bw, 4).transpose(0, 2, 1, 3).copy()
    roi_coords = np.argwhere(roi_block_mask > 0)
    n_blocks = int(len(roi_coords))

    blocks_sus = all_blocks[roi_coords[:, 0], roi_coords[:, 1]].copy()
    blocks_i16 = blocks_sus.astype(np.int16)

    preds = _predict_black_pixels(blocks_i16)
    sus_vals = _extract_black_pixels(blocks_i16)
    rec_vals = sus_vals.copy()

    skip_mask = unpack_overflow_map(overflow_bytes, n_blocks)
    has_skip_block = np.any(skip_mask, axis=1)

    T = int(pee_threshold)
    M = T + 1
    e_prime = sus_vals - preds

    extracted_seals = np.zeros(n_blocks, dtype=np.uint16)
    extracted_counts = np.zeros(n_blocks, dtype=np.uint8)

    in_exp = (e_prime >= -2 * T) & (e_prime <= 2 * T + 1)
    fast_mask = np.all(in_exp[:, :auth_bits], axis=1) & (~has_skip_block)

    if np.any(fast_mask):
        fi = np.where(fast_mask)[0]
        acc_seal = np.zeros(len(fi), dtype=np.uint16)
        for k in range(auth_bits):
            ep = e_prime[fi, k]
            bit_k = (ep & 1).astype(np.uint16)
            acc_seal = (acc_seal << 1) | bit_k
            orig_e = ep >> 1
            rec_vals[fi, k] = np.clip(preds[fi, k] + orig_e, 0, 255)
        extracted_seals[fi] = acc_seal
        extracted_counts[fi] = auth_bits

    slow_indices = np.where(~fast_mask)[0]
    for idx in slow_indices:
        seal_acc = 0
        got = 0
        for k in range(8):
            if got >= auth_bits:
                break
            if skip_mask[idx, k]:
                continue
            ep = int(e_prime[idx, k])
            xh = int(preds[idx, k])
            if -2 * T <= ep <= 2 * T + 1:
                bit = ep & 1
                seal_acc = (seal_acc << 1) | bit
                orig_e = ep // 2
                rec_vals[idx, k] = int(np.clip(xh + orig_e, 0, 255))
                got += 1
            elif ep > 2 * T + 1:
                rec_vals[idx, k] = int(np.clip(int(sus_vals[idx, k]) - M, 0, 255))
            else:
                rec_vals[idx, k] = int(np.clip(int(sus_vals[idx, k]) + T, 0, 255))
        extracted_seals[idx] = seal_acc
        extracted_counts[idx] = got

    blocks_reversed = blocks_sus.copy()
    _write_black_pixels(blocks_reversed, rec_vals)

    # Verify per-block HMAC-SHA256
    ehr_digest = hmac_engine.ehr_binding_digest(ehr)
    raw_tamper_grid = np.zeros((bh, bw), dtype=np.uint8)
    prev_seal = 0

    for idx in range(n_blocks):
        r_idx = int(roi_coords[idx, 0])
        c_idx = int(roi_coords[idx, 1])
        got = int(extracted_counts[idx])
        expected_full = hmac_engine.compute_block_seal(
            blocks_reversed[idx],
            r_idx,
            c_idx,
            ehr_digest,
            auth_bits=auth_bits,
            prev_seal=prev_seal,
            chained=chained,
        )
        if got == auth_bits:
            match = int(extracted_seals[idx]) == expected_full
        elif got > 0:
            expected_trunc = expected_full >> (auth_bits - got)
            match = int(extracted_seals[idx]) == expected_trunc
        else:
            match = True

        if not match:
            raw_tamper_grid[r_idx, c_idx] = 1
        prev_seal = int(extracted_seals[idx]) if chained else expected_full

    # Morphological isolated-collision cleanup strictly inside roi_block_mask
    tamper_grid = raw_tamper_grid.copy()
    if morph_cleanup and int(np.sum(raw_tamper_grid)) >= 3:
        kernel = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], dtype=np.uint8)
        nbr_count = cv2.filter2D(raw_tamper_grid, -1, kernel, borderType=cv2.BORDER_CONSTANT)
        tamper_grid[(raw_tamper_grid == 0) & (roi_block_mask > 0) & (nbr_count >= 5)] = 1

    tampered_blocks = int(np.sum(tamper_grid))
    tamper_pct = round(100.0 * tampered_blocks / max(1, n_blocks), 2)
    is_authentic = tampered_blocks == 0

    all_blocks[roi_coords[:, 0], roi_coords[:, 1]] = blocks_reversed
    reversed_full = suspect_gray.copy()
    reversed_full[:h4, :w4] = all_blocks.transpose(0, 2, 1, 3).reshape(h4, w4)

    return {
        "is_authentic": is_authentic,
        "tampered_blocks": tampered_blocks,
        "total_roi_blocks": n_blocks,
        "tamper_pct": tamper_pct,
        "tamper_grid": tamper_grid,        # (bh, bw) full-image block grid uint8 {0, 1}
        "reversed_gray": reversed_full,
    }


def render_tamper_heatmap(
    suspect_gray: np.ndarray,
    roi_block_mask: np.ndarray,
    tamper_grid: np.ndarray,
) -> np.ndarray:
    """
    Renders a fiery red forensic tamper localization overlay highlighting forged 4x4 blocks
    along with the exact organic contour of the 4x4 Block-Based ROI mask!
    """
    h, w = suspect_gray.shape[:2]
    bh, bw = roi_block_mask.shape
    bgr = cv2.cvtColor(suspect_gray, cv2.COLOR_GRAY2BGR)

    roi_px_mask = cv2.resize(roi_block_mask * 255, (bw * 4, bh * 4), interpolation=cv2.INTER_NEAREST)
    tamper_px_mask = cv2.resize(tamper_grid * 255, (bw * 4, bh * 4), interpolation=cv2.INTER_NEAREST)

    tampered_any = int(np.sum(tamper_grid)) > 0
    border_col = (60, 70, 255) if tampered_any else (90, 230, 120)

    # Organic ROI contour (hugs bones cleanly instead of a giant box!)
    roi_contours, _ = cv2.findContours(roi_px_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(bgr, roi_contours, -1, border_col, 2, cv2.LINE_AA)

    if tampered_any:
        red_layer = np.zeros_like(bgr)
        red_layer[:, :] = (35, 35, 255)  # Fiery red in BGR
        m = tamper_px_mask > 0
        blended = cv2.addWeighted(bgr, 0.42, red_layer, 0.58, 0)
        bgr[: bh * 4, : bw * 4][m] = blended[: bh * 4, : bw * 4][m]

        t_contours, _ = cv2.findContours(tamper_px_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(bgr, t_contours, -1, (0, 220, 255), 2, cv2.LINE_AA)

    return bgr

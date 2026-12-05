"""
Layer 3: Chaotic Self-Recovery & Robust EHR Storage in Organic RONI
===================================================================
Upgraded for Arbitrary 4x4 Block-Based ROI Masks + 100% Blind PNG Extraction:
- Outer 4px (1-block) border rim (strictly guaranteed RONI) holds:
  1. 3x Redundant 22-byte Anchor Header (magic 'GP2B', compressed mask length, PEE/Arnold params, CRC32).
  2. Zlib-compressed 4x4 ROI Block Mask (with CRC32 + automatic 1-3x redundancy in the 4px rim!).
- Remaining Organic RONI pixels (including empty black gaps between AP/Lateral views and corners!) hold:
  1. 3x Majority-Vote Redundant Metadata Packet (EHR + 128-bit HMAC + 1-bit zlib Overflow Skip Mask).
  2. 1D-Indexed Arnold Cat Map Scrambled + 1D Logistic Map XOR Encrypted ROI Recovery Bytes
     (6-bit mean + 2-bit std per ROI block).
"""

import hmac
import hashlib
import struct
import zlib
import cv2
import numpy as np

from .hmac_engine import MedicalHMACEngine
from .segmentation import pack_block_mask, unpack_block_mask

MAGIC = b"GP2B"  # GP2 Block-Mask v2
ANCHOR_STRUCT = ">4sHBBBBBBBBII"  # 22 bytes (18 bytes core + 4 bytes CRC32) = 176 bits
ANCHOR_BYTES = struct.calcsize(ANCHOR_STRUCT)
ANCHOR_BITS = ANCHOR_BYTES * 8


def _derive_logistic_seed(secret_key: bytes) -> tuple[float, float]:
    h = hmac.new(secret_key, b"LOGISTIC_CHAOS_KEYSTREAM_V1", hashlib.sha256).digest()
    u1 = int.from_bytes(h[:8], "big") / (1 << 64)
    u2 = int.from_bytes(h[8:16], "big") / (1 << 64)
    x0 = 0.12 + 0.76 * u1
    r = 3.92 + 0.079 * u2
    return x0, r


def logistic_keystream_bytes(secret_key: bytes, length: int) -> np.ndarray:
    if length <= 0:
        return np.empty(0, dtype=np.uint8)
    x, r = _derive_logistic_seed(secret_key)
    for _ in range(250):
        x = r * x * (1.0 - x)
    out = np.empty(length, dtype=np.uint8)
    for i in range(length):
        x = r * x * (1.0 - x)
        out[i] = int(x * 1e9) & 0xFF
    return out


def arnold_permute_indices(
    n_blocks: int,
    p: int = 3,
    q: int = 5,
    iterations: int = 5,
    offset: int = 7,
) -> np.ndarray:
    """
    1D-Indexed Bijective Arnold Cat Map scrambling over [0..n_blocks-1].
    Works seamlessly on ANY arbitrary non-rectangular organic 4x4 ROI mask,
    with modular offset eliminating the (0,0) fixed-point collision!
    """
    side = int(np.ceil(np.sqrt(max(1, n_blocks))))
    idx = np.arange(n_blocks, dtype=np.int64)
    shifted = (idx + offset) % (side * side)
    x = shifted % side
    y = shifted // side

    for _ in range(iterations):
        x_new = (x + p * y) % side
        y_new = (q * x + (p * q + 1) * y) % side
        x, y = x_new, y_new

    mapped_2d = y * side + x
    return np.argsort(mapped_2d)


def _get_border_rim_pixels(h: int, w: int) -> tuple[np.ndarray, np.ndarray, list[np.ndarray]]:
    """
    Returns pixels in the outer 4px (1-block) border rim:
    - full_rim_px: all flat pixel indices in the outer 4px rim
    - mask_rim_px: rim pixels remaining after reserving 3 spaced Anchor Header slices
    - anchor_slices: 3 spaced flat pixel slices (each ANCHOR_BITS long) for 3x Anchor copies
    """
    mask = np.zeros((h, w), dtype=bool)
    b = 4
    mask[:b, :] = True
    mask[h - b :, :] = True
    mask[:, :b] = True
    mask[:, w - b :] = True
    full_rim_px = np.flatnonzero(mask.ravel())

    n_rim = len(full_rim_px)
    stride = max(ANCHOR_BITS, n_rim // 3)
    reserved = np.zeros(n_rim, dtype=bool)
    anchor_slices = []
    for copy_i in range(3):
        start = min(copy_i * stride, max(0, n_rim - ANCHOR_BITS))
        sl = full_rim_px[start : start + ANCHOR_BITS]
        anchor_slices.append(sl)
        reserved[start : start + len(sl)] = True

    mask_rim_px = full_rim_px[~reserved]
    return full_rim_px, mask_rim_px, anchor_slices


def _get_deterministic_slots(
    pixel_indices: np.ndarray,
    secret_key: bytes,
    lsb_depth: int,
    domain_tag: bytes,
) -> tuple[np.ndarray, np.ndarray]:
    n = len(pixel_indices)
    seed_bytes = hmac.new(secret_key, domain_tag, hashlib.sha256).digest()
    rng = np.random.default_rng(int.from_bytes(seed_bytes[:8], "big"))
    shuffled_px = pixel_indices[rng.permutation(n)]
    if lsb_depth == 1:
        return shuffled_px, np.zeros(n, dtype=np.uint8)
    px_rep = np.concatenate([shuffled_px for _ in range(lsb_depth)])
    bp_rep = np.concatenate([np.full(n, b, dtype=np.uint8) for b in range(lsb_depth)])
    return px_rep, bp_rep


def _get_sequential_slots(pixel_indices: np.ndarray, lsb_depth: int) -> tuple[np.ndarray, np.ndarray]:
    n = len(pixel_indices)
    if lsb_depth == 1:
        return pixel_indices, np.zeros(n, dtype=np.uint8)
    px_rep = np.concatenate([pixel_indices for _ in range(lsb_depth)])
    bp_rep = np.concatenate([np.full(n, b, dtype=np.uint8) for b in range(lsb_depth)])
    return px_rep, bp_rep


def _write_bits_to_slots(
    flat_img: np.ndarray,
    bits: np.ndarray,
    px_slots: np.ndarray,
    bp_slots: np.ndarray,
    offset: int,
) -> int:
    n = len(bits)
    px = px_slots[offset : offset + n]
    bp = bp_slots[offset : offset + n]
    clear_mask = ~(np.uint8(1) << bp)
    flat_img[px] = (flat_img[px] & clear_mask) | (bits.astype(np.uint8) << bp)
    return offset + n


def _read_bits_from_slots(
    flat_img: np.ndarray,
    n: int,
    px_slots: np.ndarray,
    bp_slots: np.ndarray,
    offset: int,
) -> np.ndarray:
    px = px_slots[offset : offset + n]
    bp = bp_slots[offset : offset + n]
    return ((flat_img[px] >> bp) & 1).astype(np.uint8)


def _pack_bytes_to_bits(data: bytes) -> np.ndarray:
    if not data:
        return np.empty(0, dtype=np.uint8)
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8))


def _unpack_bits_to_bytes(bits: np.ndarray) -> bytes:
    pad = (-len(bits)) % 8
    if pad:
        bits = np.concatenate([bits, np.zeros(pad, dtype=np.uint8)])
    return np.packbits(bits.astype(np.uint8)).tobytes()


def embed_layer3_roni(
    gray_with_layer2: np.ndarray,
    roi_block_mask: np.ndarray,
    ehr: dict,
    hmac_engine: MedicalHMACEngine,
    recovery_bytes: np.ndarray,
    overflow_bytes: bytes,
    auth_bits: int = 6,
    pee_threshold: int = 7,
    arnold_p: int = 3,
    arnold_q: int = 5,
    chained: bool = False,
) -> dict:
    """
    Embeds Layer 3 strictly inside the organic RONI (outside `roi_block_mask`):
    - Outer 4px rim: 3x Anchor Header + Zlib-Compressed ROI Block Mask (for 100% blind extraction!).
    - Organic RONI body: 3x EHR+HMAC+Overflow metadata + Arnold-scrambled Logistic-encrypted recovery bytes.
    """
    h, w = gray_with_layer2.shape
    bh, bw = roi_block_mask.shape
    out = gray_with_layer2.copy()
    flat = out.ravel()

    ehr_payload, canonical_msg, ehr_hmac = hmac_engine.encode_ehr_payload(ehr)

    # 1. Pack compressed ROI Block Mask + CRC32 into outer 4px rim
    raw_mask_bytes = pack_block_mask(roi_block_mask)
    mask_crc = zlib.crc32(raw_mask_bytes) & 0xFFFFFFFF
    mask_packet = raw_mask_bytes + struct.pack(">I", mask_crc)
    mask_bits = _pack_bytes_to_bits(mask_packet)

    full_rim_px, mask_rim_px, anchor_slices = _get_border_rim_pixels(h, w)
    n_mrim = len(mask_rim_px)

    # Choose best (mask_copies, mask_lsb) inside the 4px rim
    mask_copies = 3
    mask_lsb = 1
    if len(mask_bits) * 3 <= n_mrim:
        mask_copies, mask_lsb = 3, 1
    elif len(mask_bits) * 3 <= n_mrim * 2:
        mask_copies, mask_lsb = 3, 2
    elif len(mask_bits) * 3 <= n_mrim * 3:
        mask_copies, mask_lsb = 3, 3
    elif len(mask_bits) <= n_mrim * 2:
        mask_copies, mask_lsb = 1, 2
    else:
        mask_copies, mask_lsb = 1, 3

    m_px_slots, m_bp_slots = _get_sequential_slots(mask_rim_px, mask_lsb)
    m_cursor = 0
    for _ in range(mask_copies):
        if m_cursor + len(mask_bits) <= len(m_px_slots):
            m_cursor = _write_bits_to_slots(flat, mask_bits, m_px_slots, m_bp_slots, m_cursor)

    # 2. Build variable metadata packet (EHR+HMAC + Overflow Skip Mask + CRC32)
    meta_body = (
        struct.pack(">HI", len(ehr_payload), len(overflow_bytes))
        + ehr_payload
        + overflow_bytes
    )
    meta_crc = zlib.crc32(meta_body) & 0xFFFFFFFF
    meta_packet = meta_body + struct.pack(">I", meta_crc)
    meta_bits = _pack_bytes_to_bits(meta_packet)

    # 3. Determine organic RONI payload pixels (all pixels outside roi_block_mask and outside 4px rim)
    pixel_roi_mask = cv2.resize(roi_block_mask * 255, (bw * 4, bh * 4), interpolation=cv2.INTER_NEAREST) > 0
    roni_mask = np.ones((h, w), dtype=bool)
    roni_mask[: bh * 4, : bw * 4] = ~pixel_roi_mask
    roni_mask.ravel()[full_rim_px] = False
    roni_payload_px = np.flatnonzero(roni_mask.ravel())

    rec_bits_needed = len(recovery_bytes) * 8
    total_bits_needed = len(meta_bits) * 3 + rec_bits_needed

    lsb_depth = 1
    if total_bits_needed > len(roni_payload_px):
        lsb_depth = 2
    if total_bits_needed > len(roni_payload_px) * 2:
        lsb_depth = 3
    if total_bits_needed > len(roni_payload_px) * 3:
        lsb_depth = 4

    # 4. Write 3 copies of 22-byte Anchor Header into the spaced 4px rim slices
    flags = 1 if chained else 0
    anchor_core = struct.pack(
        ">4sHBBBBBBBBI",
        MAGIC,
        len(mask_packet),
        mask_lsb,
        mask_copies,
        auth_bits,
        pee_threshold,
        arnold_p,
        arnold_q,
        lsb_depth,
        flags,
        len(meta_packet),
    )
    anchor_crc = zlib.crc32(anchor_core) & 0xFFFFFFFF
    anchor_bytes = anchor_core + struct.pack(">I", anchor_crc)
    anchor_bits = _pack_bytes_to_bits(anchor_bytes)

    for sl in anchor_slices:
        if len(sl) == len(anchor_bits):
            flat[sl] = (flat[sl] & 0xFE) | anchor_bits

    # 5. Embed 3x Metadata + 1D Arnold-Scrambled & Logistic-Encrypted Recovery Bits into organic RONI
    px_slots, bp_slots = _get_deterministic_slots(
        roni_payload_px, hmac_engine.secret_key, lsb_depth, b"RONI_SCATTER_SLOTS_V2"
    )

    cursor = 0
    for _ in range(3):
        if cursor + len(meta_bits) <= len(px_slots):
            cursor = _write_bits_to_slots(flat, meta_bits, px_slots, bp_slots, cursor)

    n_blocks = len(recovery_bytes)
    keystream = logistic_keystream_bytes(hmac_engine.secret_key, n_blocks)
    encrypted_rec = np.bitwise_xor(recovery_bytes, keystream)

    perm = arnold_permute_indices(n_blocks, p=arnold_p, q=arnold_q, iterations=5)
    scrambled_rec = encrypted_rec[perm]
    rec_bits = _pack_bytes_to_bits(scrambled_rec.tobytes())

    avail_rec = min(len(rec_bits), len(px_slots) - cursor)
    if avail_rec > 0:
        _write_bits_to_slots(flat, rec_bits[:avail_rec], px_slots, bp_slots, cursor)

    watermarked = flat.reshape(h, w)

    # Measure RONI PSNR
    roni_all_mask = np.ones((h, w), dtype=bool)
    roni_all_mask[: bh * 4, : bw * 4] = ~pixel_roi_mask
    diff_roni = (
        gray_with_layer2[roni_all_mask].astype(np.float64)
        - watermarked[roni_all_mask].astype(np.float64)
    )
    roni_mse = float(np.mean(diff_roni * diff_roni)) if diff_roni.size else 0.0
    roni_psnr = float(10.0 * np.log10((255.0 ** 2) / roni_mse)) if roni_mse > 0 else 999.0

    return {
        "watermarked_gray": watermarked,
        "lsb_depth_used": lsb_depth,
        "mask_bytes": len(mask_packet),
        "ehr_hmac": ehr_hmac,
        "canonical_ehr": canonical_msg,
        "meta_bytes": len(meta_packet),
        "recovery_blocks_embedded": avail_rec // 8,
        "total_recovery_blocks": n_blocks,
        "roni_psnr": round(roni_psnr, 2),
        "arnold_params": {"p": arnold_p, "q": arnold_q, "iterations": 5},
    }


def extract_layer3_roni(
    suspect_gray: np.ndarray,
    hmac_engine: MedicalHMACEngine,
    fallback_roi_block_mask: np.ndarray | None = None,
) -> dict:
    """
    100% Blind Extraction of Anchor Header, Organic 4x4 ROI Block Mask,
    3x Redundant EHR+HMAC, Overflow Skip Mask, and Arnold-Unscrambled Recovery Bytes!
    """
    h, w = suspect_gray.shape
    bh, bw = h // 4, w // 4
    flat = suspect_gray.ravel()
    full_rim_px, mask_rim_px, anchor_slices = _get_border_rim_pixels(h, w)

    # 1. Recover 22-byte Anchor Header via 3-copy CRC check / bitwise majority vote
    copies = []
    valid_anchor = None
    for sl in anchor_slices:
        if len(sl) == ANCHOR_BITS:
            bits = (flat[sl] & 1).astype(np.uint8)
            copies.append(bits)
            raw = _unpack_bits_to_bytes(bits)
            if raw[:4] == MAGIC:
                expected_crc = struct.unpack(">I", raw[18:22])[0]
                if (zlib.crc32(raw[:18]) & 0xFFFFFFFF) == expected_crc:
                    valid_anchor = raw
                    break

    if valid_anchor is None and len(copies) == 3:
        maj = ((copies[0].astype(np.int32) + copies[1] + copies[2]) >= 2).astype(np.uint8)
        raw = _unpack_bits_to_bytes(maj)
        if raw[:4] == MAGIC:
            expected_crc = struct.unpack(">I", raw[18:22])[0]
            if (zlib.crc32(raw[:18]) & 0xFFFFFFFF) == expected_crc:
                valid_anchor = raw

    if valid_anchor is None:
        return {
            "header_found": False,
            "ehr_verification": {
                "valid": False,
                "ehr": {},
                "reason": "تعذر قراءة ترويسة الطبقة الثالثة من الـ RONI (قد تكون الصورة مضغوطة بـ JPEG أو غير موسومة)",
            },
            "roi_block_mask": fallback_roi_block_mask,
            "overflow_bytes": b"",
            "recovery_bytes": None,
        }

    (
        _magic,
        mask_len,
        mask_lsb,
        mask_copies,
        auth_bits,
        pee_threshold,
        arnold_p,
        arnold_q,
        lsb_depth,
        flags,
        meta_len,
    ) = struct.unpack(">4sHBBBBBBBBI", valid_anchor[:18])
    chained = bool(flags & 1)

    # 2. Extract Zlib-Compressed ROI Block Mask from 4px rim
    m_px_slots, m_bp_slots = _get_sequential_slots(mask_rim_px, mask_lsb)
    mask_bit_len = mask_len * 8
    m_copies_bits = []
    valid_mask_raw = None
    m_cursor = 0
    for _ in range(mask_copies):
        if m_cursor + mask_bit_len <= len(m_px_slots):
            mb = _read_bits_from_slots(flat, mask_bit_len, m_px_slots, m_bp_slots, m_cursor)
            m_cursor += mask_bit_len
            m_copies_bits.append(mb)
            raw_mp = _unpack_bits_to_bytes(mb)
            if len(raw_mp) >= 5:
                body_m = raw_mp[:-4]
                crc_m = struct.unpack(">I", raw_mp[-4:])[0]
                if (zlib.crc32(body_m) & 0xFFFFFFFF) == crc_m and valid_mask_raw is None:
                    valid_mask_raw = body_m

    if valid_mask_raw is None and len(m_copies_bits) == 3:
        maj_mb = ((m_copies_bits[0].astype(np.int32) + m_copies_bits[1] + m_copies_bits[2]) >= 2).astype(
            np.uint8
        )
        raw_mp = _unpack_bits_to_bytes(maj_mb)
        if len(raw_mp) >= 5:
            body_m = raw_mp[:-4]
            crc_m = struct.unpack(">I", raw_mp[-4:])[0]
            if (zlib.crc32(body_m) & 0xFFFFFFFF) == crc_m:
                valid_mask_raw = body_m

    if valid_mask_raw is not None:
        try:
            roi_block_mask = unpack_block_mask(valid_mask_raw, bh, bw)
        except Exception:
            roi_block_mask = fallback_roi_block_mask
    else:
        roi_block_mask = fallback_roi_block_mask

    if roi_block_mask is None:
        return {
            "header_found": True,
            "meta_valid": False,
            "roi_block_mask": None,
            "ehr_verification": {"valid": False, "ehr": {}, "reason": "تلف قناع كتل الـ ROI في الإطار الخارجي"},
            "overflow_bytes": b"",
            "recovery_bytes": None,
        }

    # 3. Reconstruct organic RONI payload pixel set
    pixel_roi_mask = cv2.resize(roi_block_mask * 255, (bw * 4, bh * 4), interpolation=cv2.INTER_NEAREST) > 0
    roni_mask = np.ones((h, w), dtype=bool)
    roni_mask[: bh * 4, : bw * 4] = ~pixel_roi_mask
    roni_mask.ravel()[full_rim_px] = False
    roni_payload_px = np.flatnonzero(roni_mask.ravel())

    px_slots, bp_slots = _get_deterministic_slots(
        roni_payload_px, hmac_engine.secret_key, lsb_depth, b"RONI_SCATTER_SLOTS_V2"
    )

    # 4. Extract 3x Redundant Metadata Packet
    meta_bit_len = meta_len * 8
    meta_copies = []
    valid_meta_body = None
    cursor = 0
    for _ in range(3):
        if cursor + meta_bit_len <= len(px_slots):
            mb = _read_bits_from_slots(flat, meta_bit_len, px_slots, bp_slots, cursor)
            cursor += meta_bit_len
            meta_copies.append(mb)
            raw_m = _unpack_bits_to_bytes(mb)
            if len(raw_m) >= 10:
                body = raw_m[:-4]
                crc_got = struct.unpack(">I", raw_m[-4:])[0]
                if (zlib.crc32(body) & 0xFFFFFFFF) == crc_got and valid_meta_body is None:
                    valid_meta_body = body

    if valid_meta_body is None and len(meta_copies) == 3:
        maj_m = ((meta_copies[0].astype(np.int32) + meta_copies[1] + meta_copies[2]) >= 2).astype(np.uint8)
        raw_m = _unpack_bits_to_bytes(maj_m)
        if len(raw_m) >= 10:
            body = raw_m[:-4]
            crc_got = struct.unpack(">I", raw_m[-4:])[0]
            if (zlib.crc32(body) & 0xFFFFFFFF) == crc_got:
                valid_meta_body = body

    if valid_meta_body is None:
        return {
            "header_found": True,
            "meta_valid": False,
            "roi_block_mask": roi_block_mask,
            "auth_bits": int(auth_bits),
            "pee_threshold": int(pee_threshold),
            "arnold_p": int(arnold_p),
            "arnold_q": int(arnold_q),
            "lsb_depth": int(lsb_depth),
            "chained": chained,
            "ehr_verification": {
                "valid": False,
                "ehr": {},
                "reason": "فشل فك تشفير بيانات الـ RONI — المفتاح السري خاطئ أو تم إتلاف الطبقة الثالثة (Key/Integrity Mismatch)",
            },
            "overflow_bytes": b"",
            "recovery_bytes": None,
        }

    ehr_len, ovf_len = struct.unpack(">HI", valid_meta_body[:6])
    ehr_payload = valid_meta_body[6 : 6 + ehr_len]
    overflow_bytes = valid_meta_body[6 + ehr_len : 6 + ehr_len + ovf_len]
    ehr_verif = hmac_engine.decode_ehr_payload(ehr_payload)

    # 5. Extract & 1D Arnold-Unscramble + Logistic-Decrypt ROI Recovery Bytes
    n_blocks = int(np.sum(roi_block_mask > 0))
    rec_bit_len = n_blocks * 8
    avail = min(rec_bit_len, len(px_slots) - cursor)

    recovery_bytes = None
    if avail >= rec_bit_len:
        rec_bits = _read_bits_from_slots(flat, rec_bit_len, px_slots, bp_slots, cursor)
        scrambled_rec = np.frombuffer(_unpack_bits_to_bytes(rec_bits), dtype=np.uint8)[:n_blocks]

        perm = arnold_permute_indices(n_blocks, p=arnold_p, q=arnold_q, iterations=5)
        encrypted_rec = np.empty(n_blocks, dtype=np.uint8)
        encrypted_rec[perm] = scrambled_rec

        keystream = logistic_keystream_bytes(hmac_engine.secret_key, n_blocks)
        recovery_bytes = np.bitwise_xor(encrypted_rec, keystream)

    return {
        "header_found": True,
        "meta_valid": True,
        "roi_block_mask": roi_block_mask,
        "auth_bits": int(auth_bits),
        "pee_threshold": int(pee_threshold),
        "arnold_p": int(arnold_p),
        "arnold_q": int(arnold_q),
        "lsb_depth": int(lsb_depth),
        "chained": chained,
        "ehr_verification": ehr_verif,
        "overflow_bytes": overflow_bytes,
        "recovery_bytes": recovery_bytes,
    }


def self_recover_roi(
    reversed_gray: np.ndarray,
    roi_block_mask: np.ndarray,
    tamper_grid: np.ndarray,
    recovery_bytes: np.ndarray | None,
) -> np.ndarray:
    """
    Reconstructs every tampered 4x4 ROI block using the 1D Arnold-unscrambled (6-bit mean)
    recovery values, applying gentle 5x5 Gaussian smoothing strictly over tampered pixels!
    """
    recovered = reversed_gray.copy()
    if recovery_bytes is None or int(np.sum(tamper_grid)) == 0:
        return recovered

    bh, bw = roi_block_mask.shape
    h4, w4 = bh * 4, bw * 4
    roi_coords = np.argwhere(roi_block_mask > 0)
    mu_vals = ((recovery_bytes >> 2).astype(np.int32) * 4 + 2).clip(0, 255).astype(np.uint8)

    tamper_px_mask = np.zeros((h4, w4), dtype=np.uint8)
    for idx in range(len(roi_coords)):
        r = int(roi_coords[idx, 0])
        c = int(roi_coords[idx, 1])
        if tamper_grid[r, c]:
            val = int(mu_vals[idx])
            recovered[r * 4 : (r + 1) * 4, c * 4 : (c + 1) * 4] = val
            tamper_px_mask[r * 4 : (r + 1) * 4, c * 4 : (c + 1) * 4] = 255

    smoothed = cv2.GaussianBlur(recovered[:h4, :w4], (5, 5), 1.1)
    m = tamper_px_mask > 0
    recovered[:h4, :w4][m] = smoothed[m]
    return recovered

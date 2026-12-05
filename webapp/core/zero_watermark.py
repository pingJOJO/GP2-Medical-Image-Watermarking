"""
Layer 1: Zero-Watermarking Engine (DWT + DCT + HMAC + SQLite Secure Registry)
=============================================================================
Implements Dr. Samer Khasawneh's Layer 1 specification:
- ZERO modification to the medical image (PSNR = infinity).
- Extracts a 256-bit robust invariant feature vector using 1-level 2D Haar DWT (LL subband)
  followed by 8x8 block 2D DCT low-frequency coefficient thresholding.
- Combines the feature vector with the patient's HMAC-derived binary signature via XOR
  to produce a Master Key stored in a secure local SQLite registry.
- Tolerates JPEG compression, Gaussian noise, Salt & Pepper noise, blur, and cropping.
"""

import os
import json
import time
import sqlite3
import hashlib
from contextlib import closing
import numpy as np
import cv2
from scipy.fft import dctn

from .hmac_engine import MedicalHMACEngine


def haar_dwt2_ll(img_f64: np.ndarray) -> np.ndarray:
    """1-level 2D Haar Discrete Wavelet Transform returning the LL approximation subband."""
    h, w = img_f64.shape
    h2, w2 = (h // 2) * 2, (w // 2) * 2
    x = img_f64[:h2, :w2]
    # Row low-pass then column low-pass (normalized orthogonal Haar factor 1/2)
    rows_l = (x[:, 0::2] + x[:, 1::2]) * 0.7071067811865475
    ll = (rows_l[0::2, :] + rows_l[1::2, :]) * 0.7071067811865475
    return ll


def extract_dwt_dct_features(gray: np.ndarray, n_bits: int = 256) -> np.ndarray:
    """
    Extracts a robust 256-bit binary invariant feature vector via:
      Image -> 256x256 canonical -> 1-level Haar DWT (LL 128x128)
      -> 16x16 blocks of 8x8 -> 2D DCT -> low-frequency coefficient comparison vs median.
    """
    canon = cv2.resize(gray.astype(np.float64), (256, 256), interpolation=cv2.INTER_AREA)
    ll = haar_dwt2_ll(canon)  # 128 x 128

    # Split 128x128 LL into 16x16 grid of 8x8 blocks (256 blocks)
    blocks = ll.reshape(16, 8, 16, 8).transpose(0, 2, 1, 3).reshape(256, 8, 8)
    # Vectorized 2D DCT across all 256 blocks
    dct_blocks = dctn(blocks, axes=(1, 2), type=2, norm="ortho")

    # Low-frequency stable descriptor per block (DC + weighted low AC)
    lf_energy = (
        dct_blocks[:, 0, 0]
        + 0.25 * dct_blocks[:, 0, 1]
        + 0.25 * dct_blocks[:, 1, 0]
    )
    med = float(np.median(lf_energy))
    bits = (lf_energy >= med).astype(np.uint8)
    return bits[:n_bits]


def compute_nc_ber(w_orig: np.ndarray, w_ext: np.ndarray) -> tuple[float, float]:
    """
    Computes Normalized Correlation (NC) and Bit Error Rate (BER %) between two binary vectors.
    Uses standard binary NC = sum(w * w') / (||w|| * ||w'||).
    """
    a = w_orig.astype(np.float64).ravel()
    b = w_ext.astype(np.float64).ravel()
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    nc = float(np.dot(a, b) / denom) if denom > 1e-12 else 0.0
    ber = float(np.mean(a != b) * 100.0)
    return round(nc, 4), round(ber, 2)


class ZeroWatermarkRegistry:
    """SQLite-backed Secure Master Key Registry for Layer 1 Zero-Watermarking."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS zero_watermarks (
                    record_id TEXT PRIMARY KEY,
                    patient_id TEXT,
                    patient_name TEXT,
                    hospital_name TEXT,
                    study_date TEXT,
                    modality TEXT,
                    canonical_ehr TEXT,
                    ehr_hmac TEXT,
                    master_key_hex TEXT,
                    signature_hex TEXT,
                    feature_hash TEXT,
                    created_at TEXT
                )
                """
            )
            conn.commit()

    @staticmethod
    def _bits_to_hex(bits: np.ndarray) -> str:
        packed = np.packbits(bits.astype(np.uint8))
        return packed.tobytes().hex()

    @staticmethod
    def _hex_to_bits(hex_str: str, n_bits: int = 256) -> np.ndarray:
        raw = bytes.fromhex(hex_str)
        return np.unpackbits(np.frombuffer(raw, dtype=np.uint8))[:n_bits]

    def register(
        self,
        gray: np.ndarray,
        ehr: dict,
        hmac_engine: MedicalHMACEngine,
    ) -> dict:
        """
        Computes Layer 1 Zero-Watermark Master Key = FeatureVector XOR PatientSignature
        and persists it in the secure SQLite database.
        """
        features = extract_dwt_dct_features(gray, n_bits=256)
        signature = hmac_engine.make_zero_watermark_signature(ehr, n_bits=256)
        master_key = np.bitwise_xor(features, signature)

        _, canonical_msg, ehr_hmac = hmac_engine.encode_ehr_payload(ehr)
        master_hex = self._bits_to_hex(master_key)
        sig_hex = self._bits_to_hex(signature)
        feat_hash = hashlib.sha256(features.tobytes()).hexdigest()[:16]

        record_id = f"ZW-{ehr.get('patient_id', 'PT')}-{feat_hash[:8].upper()}"
        created_at = time.strftime("%Y-%m-%d %H:%M:%S")

        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO zero_watermarks
                (record_id, patient_id, patient_name, hospital_name, study_date,
                 modality, canonical_ehr, ehr_hmac, master_key_hex, signature_hex,
                 feature_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    ehr.get("patient_id", ""),
                    ehr.get("patient_name", ""),
                    ehr.get("hospital_name", ""),
                    ehr.get("study_date", ""),
                    ehr.get("modality", ""),
                    canonical_msg,
                    ehr_hmac,
                    master_hex,
                    sig_hex,
                    feat_hash,
                    created_at,
                ),
            )
            conn.commit()

        return {
            "record_id": record_id,
            "feature_bits_count": 256,
            "master_key_preview": master_hex[:24] + "...",
            "master_key_hex": master_hex,
            "signature_hex": sig_hex,
            "ehr_hmac": ehr_hmac,
            "created_at": created_at,
        }

    def verify(
        self,
        suspect_gray: np.ndarray,
        hmac_engine: MedicalHMACEngine,
        record_id: str | None = None,
        nc_threshold: float = 0.85,
    ) -> dict:
        """
        Verifies a suspect (possibly attacked) medical image against the Zero-Watermark Registry.
        If record_id is provided, checks that specific record; otherwise searches all registered
        records and finds the best match!
        """
        features = extract_dwt_dct_features(suspect_gray, n_bits=256)

        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            if record_id:
                rows = conn.execute(
                    "SELECT * FROM zero_watermarks WHERE record_id = ?", (record_id,)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM zero_watermarks ORDER BY created_at DESC"
                ).fetchall()

        if not rows:
            return {
                "matched": False,
                "status": "NO_RECORD",
                "nc": 0.0,
                "ber": 100.0,
                "record_id": record_id or "",
                "message": "لا يوجد سجل مطابق في قاعدة بيانات العلامة الصفرية (Registry Empty)",
            }

        best = None
        for row in rows:
            mk = self._hex_to_bits(row["master_key_hex"], 256)
            stored_sig = self._hex_to_bits(row["signature_hex"], 256)
            recovered_sig = np.bitwise_xor(features, mk)
            nc, ber = compute_nc_ber(stored_sig, recovered_sig)

            # Also verify HMAC of stored EHR under the supplied secret key!
            hmac_ok = hmac_engine.verify_ehr_hmac(row["canonical_ehr"], row["ehr_hmac"])
            # Also check if signature regenerated with supplied key matches stored_sig
            parsed_ehr = hmac_engine.parse_canonical_message(row["canonical_ehr"])
            expected_sig = hmac_engine.make_zero_watermark_signature(parsed_ehr, 256)
            key_nc, key_ber = compute_nc_ber(expected_sig, recovered_sig)

            cand = {
                "record_id": row["record_id"],
                "patient_id": row["patient_id"],
                "patient_name": row["patient_name"],
                "hospital_name": row["hospital_name"],
                "study_date": row["study_date"],
                "modality": row["modality"],
                "ehr_hmac": row["ehr_hmac"],
                "created_at": row["created_at"],
                "nc": key_nc,
                "ber": key_ber,
                "raw_image_nc": nc,
                "hmac_key_valid": hmac_ok,
                "matched": (key_nc >= nc_threshold) and hmac_ok,
            }
            if best is None or cand["nc"] > best["nc"]:
                best = cand

        if best["matched"]:
            best["status"] = "AUTHENTIC"
            best["message"] = (
                f"تم إثبات ملكية الصورة للمريض {best['patient_name']} "
                f"(NC = {best['nc']:.4f} | BER = {best['ber']:.2f}%)"
            )
        elif not best["hmac_key_valid"] and best["raw_image_nc"] >= nc_threshold:
            best["status"] = "KEY_MISMATCH"
            best["message"] = (
                "الصورة تطابق البصمة الهيكلية لكن المفتاح السري HMAC غير صحيح! (Secret Key Mismatch)"
            )
        else:
            best["status"] = "UNVERIFIED"
            best["message"] = (
                f"فشل التحقق من هوية المريض عبر الطبقة الأولى (NC = {best['nc']:.4f} < {nc_threshold})"
            )

        return best

    def list_records(self, limit: int = 50) -> list[dict]:
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT record_id, patient_id, patient_name, hospital_name,
                       study_date, modality, ehr_hmac, feature_hash, created_at
                FROM zero_watermarks ORDER BY created_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

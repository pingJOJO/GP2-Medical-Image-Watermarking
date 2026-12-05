"""
HMAC-SHA256 Medical Authentication & Block Seal Engine
======================================================
Provides:
1. Full EHR canonical record formatting & 128-bit HMAC-SHA256 tag generation/verification.
2. Per-block 4x4 cryptographic HMAC-SHA256 authentication seals bound to:
   (block pixels, block coordinates (r, c), patient EHR digest, secret key K).
   Optionally supports block chaining with previous seal S_{i-1}.
"""

import hmac
import hashlib
import numpy as np


class MedicalHMACEngine:
    def __init__(self, secret_key: str = "HU_CPE_DrSamer_GP2_SecretKey_2026"):
        self.secret_key_str = secret_key or "HU_CPE_DrSamer_GP2_SecretKey_2026"
        self.secret_key = self.secret_key_str.encode("utf-8")

    def build_canonical_message(self, ehr: dict) -> str:
        """Builds a deterministic canonical string from Patient EHR fields."""
        fields = [
            ("ID", str(ehr.get("patient_id", "")).strip()),
            ("NAME", str(ehr.get("patient_name", "")).strip()),
            ("SEX", str(ehr.get("sex", "")).strip()),
            ("AGE", str(ehr.get("age", "")).strip()),
            ("DATE", str(ehr.get("study_date", "")).strip()),
            ("TIME", str(ehr.get("study_time", "")).strip()),
            ("HOSP", str(ehr.get("hospital_name", "")).strip()),
            ("MOD", str(ehr.get("modality", "")).strip()),
            ("DOC", str(ehr.get("ordering_physician", "")).strip()),
        ]
        return "|".join(f"{k}:{v}" for k, v in fields)

    def parse_canonical_message(self, msg: str) -> dict:
        """Parses a canonical EHR string back into a dictionary."""
        key_map = {
            "ID": "patient_id",
            "NAME": "patient_name",
            "SEX": "sex",
            "AGE": "age",
            "DATE": "study_date",
            "TIME": "study_time",
            "HOSP": "hospital_name",
            "MOD": "modality",
            "DOC": "ordering_physician",
        }
        result = {}
        for part in msg.split("|"):
            if ":" in part:
                k, v = part.split(":", 1)
                if k in key_map:
                    result[key_map[k]] = v
        return result

    def generate_ehr_hmac(self, canonical_msg: str, digest_bytes: int = 16) -> str:
        """Generates a truncated hex HMAC-SHA256 tag (default 128-bit = 32 hex chars)."""
        mac = hmac.new(self.secret_key, canonical_msg.encode("utf-8"), hashlib.sha256)
        return mac.hexdigest()[: digest_bytes * 2]

    def verify_ehr_hmac(self, canonical_msg: str, received_tag: str) -> bool:
        """Constant-time cryptographic verification of EHR HMAC tag."""
        if not received_tag:
            return False
        expected = self.generate_ehr_hmac(canonical_msg, digest_bytes=len(received_tag) // 2)
        return hmac.compare_digest(expected.lower(), received_tag.lower())

    def encode_ehr_payload(self, ehr: dict) -> tuple[bytes, str, str]:
        """Returns (utf8_payload_bytes, canonical_msg, hmac_hex_tag)."""
        canonical_msg = self.build_canonical_message(ehr)
        hmac_tag = self.generate_ehr_hmac(canonical_msg, digest_bytes=16)
        payload_str = f"{canonical_msg}##HMAC:{hmac_tag}"
        return payload_str.encode("utf-8"), canonical_msg, hmac_tag

    def decode_ehr_payload(self, payload_bytes: bytes) -> dict:
        """Decodes and cryptographically verifies an extracted EHR payload."""
        try:
            text = payload_bytes.decode("utf-8", errors="replace")
        except Exception:
            text = ""
        if "##HMAC:" not in text:
            return {
                "valid": False,
                "canonical_msg": text,
                "extracted_hmac": "",
                "expected_hmac": "",
                "ehr": {},
                "reason": "تنسيق التوقيع مفقود أو تالف (Missing HMAC delimiter)",
            }
        msg_part, hmac_part = text.split("##HMAC:", 1)
        hmac_part = hmac_part.strip()[:32]
        expected = self.generate_ehr_hmac(msg_part, digest_bytes=16)
        is_valid = hmac.compare_digest(expected.lower(), hmac_part.lower())
        return {
            "valid": is_valid,
            "canonical_msg": msg_part,
            "extracted_hmac": hmac_part,
            "expected_hmac": expected,
            "ehr": self.parse_canonical_message(msg_part),
            "reason": "تطابق تشفيري تام 100% (HMAC-SHA256 Verified)"
            if is_valid
            else "فشل التحقق التشفيري — المفتاح السري خاطئ أو تم تزوير السجل الطبي (HMAC Mismatch)",
        }

    def ehr_binding_digest(self, ehr: dict) -> bytes:
        """Compact 16-byte binding digest combining EHR metadata for block-level seals."""
        msg = self.build_canonical_message(ehr).encode("utf-8")
        return hmac.new(self.secret_key, b"EHR_BIND|" + msg, hashlib.sha256).digest()[:16]

    def compute_block_seal(
        self,
        block_4x4: np.ndarray,
        row_idx: int,
        col_idx: int,
        ehr_digest: bytes,
        auth_bits: int = 6,
        prev_seal: int = 0,
        chained: bool = False,
    ) -> int:
        """
        Computes a k-bit cryptographic HMAC-SHA256 authentication seal for a 4x4 block.
        Bound to: block pixels + (row_idx, col_idx) + EHR digest (+ optional prev_seal).
        Defeats tampering, copy-move, collage, and patient swap attacks.
        """
        raw = block_4x4.astype(np.uint8).tobytes()
        pos = row_idx.to_bytes(2, "big") + col_idx.to_bytes(2, "big")
        chain = prev_seal.to_bytes(1, "big") if chained else b""
        digest = hmac.new(
            self.secret_key,
            raw + pos + chain + ehr_digest,
            hashlib.sha256,
        ).digest()
        val = int.from_bytes(digest[:2], "big")
        return (val >> (16 - auth_bits)) & ((1 << auth_bits) - 1)

    def make_zero_watermark_signature(self, ehr: dict, n_bits: int = 256) -> np.ndarray:
        """
        Deterministically derives an n_bits binary patient signature from EHR + HMAC + K_secret.
        Used in Layer 1 Zero-Watermarking (MasterKey = FeatureVector XOR Signature).
        """
        msg = self.build_canonical_message(ehr).encode("utf-8")
        bits = []
        counter = 0
        while len(bits) < n_bits:
            d = hmac.new(
                self.secret_key,
                b"ZW_SIG|" + counter.to_bytes(2, "big") + msg,
                hashlib.sha256,
            ).digest()
            for byte in d:
                for shift in range(7, -1, -1):
                    bits.append((byte >> shift) & 1)
                    if len(bits) >= n_bits:
                        break
                if len(bits) >= n_bits:
                    break
            counter += 1
        return np.array(bits[:n_bits], dtype=np.uint8)

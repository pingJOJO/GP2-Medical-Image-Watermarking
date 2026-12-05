"""
Unified 3-Layer Medical Watermarking Pipeline & Clinical Audit PDF Generator
============================================================================
Orchestrates:
- Layer 1: Zero-Watermarking (DWT + DCT + HMAC + SQLite Registry)
- Layer 2: Reversible Integrity Protection (Intra-Block Rhombus PEE + Per-Block HMAC)
- Layer 3: Chaotic Self-Recovery & EHR Storage (Arnold Cat Map + 1D Logistic Map in RONI)
- Attack Testbench, Quantitative Evaluation, and Native-Font Clinical Audit PDF Export.
"""

import os
import io
import time
import uuid
import base64
import tempfile
import subprocess
import cv2
import numpy as np

from .hmac_engine import MedicalHMACEngine
from .segmentation import segment_roi_roni, render_roi_overlay
from .zero_watermark import ZeroWatermarkRegistry
from .pee_integrity import (
    embed_layer2_roi,
    verify_and_reverse_layer2_roi,
    render_tamper_heatmap,
)
from .recovery_layer import (
    embed_layer3_roni,
    extract_layer3_roni,
    self_recover_roi,
)
from .attacks import (
    apply_attack,
    compute_image_metrics,
    compute_localization_scores,
)

EDGE_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def gray_to_png_b64(img: np.ndarray) -> str:
    """Encodes grayscale or BGR numpy image to a data URI PNG string."""
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        return ""
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def gray_to_png_bytes(img: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", img)
    return buf.tobytes() if ok else b""


def load_medical_grayscale(raw_bytes: bytes, max_side: int = 768) -> np.ndarray:
    """
    Decodes uploaded image bytes into a crisp 2D uint8 grayscale array aligned to multiples of 4.
    Optionally scales down huge >2K films so interactive PACS processing runs in <200ms while
    preserving full diagnostic clarity.
    """
    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError("تعذر قراءة ملف الصورة! يرجى رفع صورة صالحة بصيغة PNG / JPG / BMP / TIFF.")
    h, w = img.shape
    if max_side and max(h, w) > max_side:
        scale = max_side / float(max(h, w))
        nw = max(64, int(round(w * scale)))
        nh = max(64, int(round(h * scale)))
        img = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    # Snap dimensions strictly to multiples of 4
    h4 = (img.shape[0] // 4) * 4
    w4 = (img.shape[1] // 4) * 4
    return img[:h4, :w4].copy()


def load_exact_grayscale(raw_bytes: bytes) -> np.ndarray:
    """Decodes an uploaded watermarked/suspect PNG WITHOUT resizing (exact bit fidelity!)."""
    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError("تعذر قراءة الصورة المرفوعة للتحقق.")
    return img


def _public_seg(seg: dict) -> dict:
    return {
        k: v
        for k, v in seg.items()
        if k not in ("tissue_mask", "rect_mask", "roi_block_mask")
    }


def _block_mask_to_pixel_mask(roi_block_mask: np.ndarray) -> np.ndarray:
    bh, bw = roi_block_mask.shape
    return cv2.resize(roi_block_mask * 255, (bw * 4, bh * 4), interpolation=cv2.INTER_NEAREST)


class WatermarkingPlatform:
    """In-memory session store + SQLite Layer 1 Zero-Watermark Registry."""

    def __init__(self, db_path: str):
        self.registry = ZeroWatermarkRegistry(db_path)
        self.sessions: dict[str, dict] = {}

    def create_session(
        self,
        gray: np.ndarray,
        filename: str,
        ehr: dict | None = None,
    ) -> dict:
        sid = uuid.uuid4().hex[:12]
        seg = segment_roi_roni(gray)
        overlay = render_roi_overlay(gray, seg)

        default_ehr = {
            "patient_id": "PT_HU_2026001",
            "patient_name": "Omar Al-Hashemi",
            "sex": "M",
            "age": "24 Y",
            "study_date": time.strftime("%Y/%m/%d"),
            "study_time": time.strftime("%H:%M:%S"),
            "hospital_name": "THE HASHEMITE UNIVERSITY HOSPITAL - RADIOLOGY",
            "modality": "Chest Radiograph (PA View)",
            "ordering_physician": "Dr. Samer Khasawneh",
        }
        if ehr:
            default_ehr.update({k: v for k, v in ehr.items() if v is not None})

        sess = {
            "session_id": sid,
            "filename": filename,
            "original_gray": gray,
            "seg": seg,
            "ehr": default_ehr,
            "watermarked_gray": None,
            "attacked_gray": None,
            "attack_gt_mask": None,
            "attack_desc": "",
            "embed_result": None,
            "last_verify": None,
            "last_benchmark": None,
            "secret_key": "HU_CPE_DrSamer_GP2_SecretKey_2026",
            "record_id": None,
        }
        self.sessions[sid] = sess

        return {
            "session_id": sid,
            "filename": filename,
            "width": int(gray.shape[1]),
            "height": int(gray.shape[0]),
            "ehr": default_ehr,
            "segmentation": _public_seg(seg),
            "original_b64": gray_to_png_b64(gray),
            "overlay_b64": gray_to_png_b64(overlay),
        }

    def update_segmentation(
        self,
        session_id: str,
        threshold_offset: int = 0,
        margin_pct: float = 0.0,
        manual_box: list[int] | None = None,
        min_component_pct: float = 2.0,
    ) -> dict:
        sess = self._get(session_id)
        gray = sess["original_gray"]
        mbox = tuple(manual_box) if manual_box and len(manual_box) == 4 else None
        seg = segment_roi_roni(
            gray,
            threshold_offset=threshold_offset,
            margin_pct=margin_pct,
            manual_box=mbox,
            min_component_pct=min_component_pct,
        )
        sess["seg"] = seg
        overlay = render_roi_overlay(gray, seg)
        return {
            "session_id": session_id,
            "segmentation": _public_seg(seg),
            "overlay_b64": gray_to_png_b64(overlay),
        }

    def embed_all_layers(
        self,
        session_id: str,
        ehr: dict,
        secret_key: str,
        auth_bits: int = 6,
        pee_threshold: int = 7,
        arnold_p: int = 3,
        arnold_q: int = 5,
        chained: bool = False,
    ) -> dict:
        t0 = time.perf_counter()
        sess = self._get(session_id)
        gray = sess["original_gray"]
        roi_block_mask = sess["seg"]["roi_block_mask"]
        roi_box = sess["seg"]["box"]

        hmac_engine = MedicalHMACEngine(secret_key)

        # Layer 2: Reversible Block-HMAC + Intra-Block Rhombus PEE on organic 4x4 ROI mask
        l2 = embed_layer2_roi(
            gray=gray,
            roi_block_mask=roi_block_mask,
            ehr=ehr,
            hmac_engine=hmac_engine,
            auth_bits=auth_bits,
            pee_threshold=pee_threshold,
            chained=chained,
        )

        # Layer 3: Arnold 1D + Logistic Chaotic Self-Recovery + EHR+HMAC + Compressed Mask in RONI
        l3 = embed_layer3_roni(
            gray_with_layer2=l2["watermarked_gray"],
            roi_block_mask=roi_block_mask,
            ehr=ehr,
            hmac_engine=hmac_engine,
            recovery_bytes=l2["recovery_bytes"],
            overflow_bytes=l2["overflow_bytes"],
            auth_bits=auth_bits,
            pee_threshold=pee_threshold,
            arnold_p=arnold_p,
            arnold_q=arnold_q,
            chained=chained,
        )
        wm_gray = l3["watermarked_gray"]

        # Layer 1: Zero-Watermarking (DWT + DCT + HMAC) stored in SQLite Registry
        l1 = self.registry.register(wm_gray, ehr, hmac_engine)

        # Imperceptibility metrics (Original vs Full Watermarked & Organic ROI only)
        full_metrics = compute_image_metrics(gray, wm_gray)
        roi_px_mask = _block_mask_to_pixel_mask(roi_block_mask)
        roi_metrics = compute_image_metrics(gray, wm_gray, mask=roi_px_mask)

        # Exaggerated 15x difference map so user can visually inspect imperceptibility
        diff_vis = np.clip(
            np.abs(gray.astype(np.int16) - wm_gray.astype(np.int16)) * 18, 0, 255
        ).astype(np.uint8)
        diff_color = cv2.applyColorMap(diff_vis, cv2.COLORMAP_INFERNO)

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        sess["ehr"] = ehr
        sess["secret_key"] = secret_key
        sess["watermarked_gray"] = wm_gray
        sess["attacked_gray"] = wm_gray.copy()
        sess["attack_gt_mask"] = np.zeros_like(wm_gray)
        sess["attack_desc"] = "صورة موسومة سليمة بدون هجوم"
        sess["record_id"] = l1["record_id"]

        embed_summary = {
            "session_id": session_id,
            "elapsed_ms": elapsed_ms,
            "roi_box": roi_box,
            "layer1": l1,
            "layer2": {
                "total_blocks": l2["total_blocks"],
                "blocks_x": l2["blocks_x"],
                "blocks_y": l2["blocks_y"],
                "auth_bits_per_block": auth_bits,
                "avg_bits_per_block": l2["avg_bits_per_block"],
                "total_auth_bits_embedded": l2["total_auth_bits_embedded"],
                "overflow_count": l2["overflow_count"],
                "overflow_map_bytes": len(l2["overflow_bytes"]),
                "pee_threshold": pee_threshold,
                "chained": chained,
                "roi_psnr": roi_metrics["psnr"],
                "roi_ssim": roi_metrics["ssim"],
                "roi_mse": roi_metrics["mse"],
            },
            "layer3": {
                "lsb_depth_used": l3["lsb_depth_used"],
                "mask_bytes": l3["mask_bytes"],
                "ehr_hmac": l3["ehr_hmac"],
                "canonical_ehr": l3["canonical_ehr"],
                "meta_bytes": l3["meta_bytes"],
                "recovery_blocks_embedded": l3["recovery_blocks_embedded"],
                "total_recovery_blocks": l3["total_recovery_blocks"],
                "roni_psnr": l3["roni_psnr"],
                "arnold_params": l3["arnold_params"],
            },
            "full_metrics": full_metrics,
            "roi_metrics": roi_metrics,
            "original_b64": gray_to_png_b64(gray),
            "watermarked_b64": gray_to_png_b64(wm_gray),
            "diff_map_b64": gray_to_png_b64(diff_color),
            "roi_contour_b64": gray_to_png_b64(render_roi_overlay(wm_gray, sess["seg"])),
        }
        sess["embed_result"] = embed_summary
        return embed_summary

    def run_attack(self, session_id: str, attack_type: str, params: dict) -> dict:
        sess = self._get(session_id)
        if sess["watermarked_gray"] is None:
            raise ValueError("يرجى تضمين العلامة المائية أولاً قبل تطبيق الهجمات!")
        wm_gray = sess["watermarked_gray"]
        roi_block_mask = sess["seg"]["roi_block_mask"]

        attacked, gt_mask, desc = apply_attack(wm_gray, attack_type, params or {}, roi_block_mask)
        sess["attacked_gray"] = attacked
        sess["attack_gt_mask"] = gt_mask
        sess["attack_desc"] = desc

        att_metrics = compute_image_metrics(wm_gray, attacked)
        tampered_px = int(np.sum(gt_mask > 0))
        tampered_pct = round(100.0 * tampered_px / gt_mask.size, 2)

        return {
            "session_id": session_id,
            "attack_type": attack_type,
            "description": desc,
            "metrics_vs_watermarked": att_metrics,
            "modified_pixels": tampered_px,
            "modified_pct": tampered_pct,
            "attacked_b64": gray_to_png_b64(attacked),
        }

    def verify_and_recover(
        self,
        session_id: str | None = None,
        suspect_gray: np.ndarray | None = None,
        secret_key: str | None = None,
        override_ehr: dict | None = None,
        record_id: str | None = None,
    ) -> dict:
        """
        Full 3-Layer Forensic Verification + Exact Reversal + Self-Recovery.
        Works either on the active session's attacked/watermarked image OR on ANY external
        uploaded PNG image!
        """
        t0 = time.perf_counter()
        sess = self.sessions.get(session_id) if session_id else None

        if suspect_gray is None:
            if sess is None:
                raise ValueError("يرجى اختيار جلسة نشطة أو رفع صورة موسومة للتحقق منها.")
            if sess["attacked_gray"] is not None:
                suspect_gray = sess["attacked_gray"]
            elif sess["watermarked_gray"] is not None:
                suspect_gray = sess["watermarked_gray"]
            else:
                raise ValueError("لم يتم تضمين العلامة المائية لهذه الصورة بعد.")

        key_used = secret_key if secret_key else (sess["secret_key"] if sess else "HU_CPE_DrSamer_GP2_SecretKey_2026")
        rec_id = record_id or (sess["record_id"] if sess else None)
        hmac_engine = MedicalHMACEngine(key_used)

        # ── LAYER 1: Zero-Watermarking Verification (Robust Ownership & Authentication) ──
        l1_res = self.registry.verify(suspect_gray, hmac_engine, record_id=rec_id)

        # ── LAYER 3: Extract RONI Header, Compressed Block Mask, EHR+HMAC, Arnold Recovery Data ──
        fallback_mask = sess["seg"]["roi_block_mask"] if sess else None
        l3_res = extract_layer3_roni(
            suspect_gray, hmac_engine, fallback_roi_block_mask=fallback_mask
        )

        ehr_verif = l3_res["ehr_verification"]
        roi_block_mask = l3_res.get("roi_block_mask")

        # Allow testing "EHR Tampering Simulation" (user modifies expected patient name/date)
        ehr_for_l2 = ehr_verif.get("ehr") or {}
        ehr_tamper_test_mismatch = False
        if override_ehr:
            clean_over = {k: str(v).strip() for k, v in override_ehr.items() if v is not None and str(v).strip() != ""}
            if clean_over:
                merged = dict(ehr_for_l2)
                merged.update(clean_over)
                if ehr_verif.get("valid"):
                    over_msg = hmac_engine.build_canonical_message(merged)
                    if not hmac_engine.verify_ehr_hmac(over_msg, ehr_verif.get("extracted_hmac", "")):
                        ehr_tamper_test_mismatch = True
                        ehr_verif["valid"] = False
                        ehr_verif["reason"] = (
                            "تم كشف تزوير السجل الطبي: البيانات المدخلة لا تطابق رمز HMAC-SHA256 المضمن في الصورة!"
                        )
                ehr_for_l2 = merged

        # ── LAYER 2: Inverse PEE Exact Reversibility + Block-HMAC Tamper Localization ──
        l2_res = None
        recovered_gray = suspect_gray.copy()
        heatmap_bgr = cv2.cvtColor(suspect_gray, cv2.COLOR_GRAY2BGR)
        reversibility_metrics = None
        recovery_metrics = None
        localization_scores = None

        if roi_block_mask is not None and l3_res.get("header_found"):
            auth_bits = l3_res.get("auth_bits", 6)
            pee_T = l3_res.get("pee_threshold", 7)
            chained = l3_res.get("chained", False)
            ovf = l3_res.get("overflow_bytes", b"")

            if not ehr_for_l2 and sess:
                ehr_for_l2 = sess["ehr"]

            l2_res = verify_and_reverse_layer2_roi(
                suspect_gray=suspect_gray,
                roi_block_mask=roi_block_mask,
                ehr=ehr_for_l2,
                hmac_engine=hmac_engine,
                overflow_bytes=ovf,
                auth_bits=auth_bits,
                pee_threshold=pee_T,
                chained=chained,
            )

            heatmap_bgr = render_tamper_heatmap(suspect_gray, roi_block_mask, l2_res["tamper_grid"])

            if l2_res["is_authentic"]:
                recovered_gray = l2_res["reversed_gray"]
            else:
                recovered_gray = self_recover_roi(
                    l2_res["reversed_gray"],
                    roi_block_mask,
                    l2_res["tamper_grid"],
                    l3_res.get("recovery_bytes"),
                )

            if sess is not None and sess["original_gray"].shape == suspect_gray.shape:
                orig = sess["original_gray"]
                roi_px_mask = _block_mask_to_pixel_mask(roi_block_mask)
                reversibility_metrics = compute_image_metrics(
                    orig, l2_res["reversed_gray"], mask=roi_px_mask
                )
                recovery_metrics = compute_image_metrics(
                    orig, recovered_gray, mask=roi_px_mask
                )
                gt_mask = sess.get("attack_gt_mask")
                if gt_mask is not None and gt_mask.shape == suspect_gray.shape:
                    if int(np.sum((gt_mask > 0) & (roi_px_mask > 0))) > 0:
                        localization_scores = compute_localization_scores(
                            gt_mask, l2_res["tamper_grid"], roi_block_mask
                        )

        # Overall Clinical Verdict
        l1_ok = bool(l1_res.get("matched"))
        ehr_ok = bool(ehr_verif.get("valid"))
        l2_ok = bool(l2_res and l2_res["is_authentic"])

        if l1_ok and ehr_ok and l2_ok:
            overall_status = "GENUINE"
            overall_title = "الصورة أصلية وموثّقة 100% — تم استرجاع الـ ROI الأصلي بلا أي تشويه (PSNR = ∞ dB)"
        elif ehr_tamper_test_mismatch:
            overall_status = "EHR_FORGERY"
            overall_title = "إنذار تزوير سجل طبي: البيانات المدخلة لا تطابق رمز HMAC-SHA256 المضمن في الصورة"
        elif l1_ok and (not l2_ok) and l3_res.get("meta_valid"):
            overall_status = "TAMPERED_RECOVERED"
            overall_title = "تم كشف تلاعب داخل منطقة التشخيص (ROI) وتحديده بالأحمر وتنفيذ الاسترجاع الذاتي بنجاح"
        elif l1_ok and (not l3_res.get("header_found")):
            overall_status = "SIGNAL_ATTACKED_OWNERSHIP_VERIFIED"
            overall_title = "تعرضت الصورة لضغط أو تشويش أتلف الطبقة الهشة — لكن الطبقة الأولى أثبتت ملكية المريض بنجاح"
        elif not l1_ok and l1_res.get("status") == "KEY_MISMATCH":
            overall_status = "KEY_FORGERY"
            overall_title = "فشل التحقق التشفيري: المفتاح السري HMAC خاطئ أو غير مصرح به"
        else:
            overall_status = "TAMPERED_OR_UNVERIFIED"
            overall_title = "إنذار أمني: فشل التحقق من سلامة الصورة أو المفتاح السري غير مطابق"

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        out = {
            "elapsed_ms": elapsed_ms,
            "overall_status": overall_status,
            "overall_title": overall_title,
            "attack_desc": sess["attack_desc"] if sess else "صورة مرفوعة للفحص المستقل",
            "layer1": l1_res,
            "layer2": {
                "ran": l2_res is not None,
                "is_authentic": l2_res["is_authentic"] if l2_res else False,
                "tampered_blocks": l2_res["tampered_blocks"] if l2_res else 0,
                "total_roi_blocks": l2_res["total_roi_blocks"] if l2_res else 0,
                "tamper_pct": l2_res["tamper_pct"] if l2_res else 0.0,
                "reversibility_metrics": reversibility_metrics,
                "localization_scores": localization_scores,
            },
            "layer3": {
                "header_found": l3_res.get("header_found", False),
                "meta_valid": l3_res.get("meta_valid", False),
                "lsb_depth": l3_res.get("lsb_depth"),
                "arnold_p": l3_res.get("arnold_p"),
                "arnold_q": l3_res.get("arnold_q"),
                "ehr_verification": ehr_verif,
                "self_recovery_available": l3_res.get("recovery_bytes") is not None,
                "recovery_metrics": recovery_metrics,
            },
            "suspect_b64": gray_to_png_b64(suspect_gray),
            "heatmap_b64": gray_to_png_b64(heatmap_bgr),
            "recovered_b64": gray_to_png_b64(recovered_gray),
        }

        if sess is not None:
            sess["last_verify"] = out
        return out

    def run_full_benchmark(self, session_id: str) -> dict:
        """Runs the complete clinical attack benchmark suite (Table in GP2 plan) automatically."""
        sess = self._get(session_id)
        if sess["watermarked_gray"] is None:
            raise ValueError("يرجى تضمين العلامة المائية أولاً قبل تشغيل الاختبار الشامل!")

        wm = sess["watermarked_gray"]
        orig = sess["original_gray"]
        roi_block_mask = sess["seg"]["roi_block_mask"]
        roi_px_mask = _block_mask_to_pixel_mask(roi_block_mask)
        hmac_engine = MedicalHMACEngine(sess["secret_key"])
        rec_id = sess["record_id"]

        scenarios = [
            ("none", {}, "بدون هجوم (صورة موسومة سليمة)", "imperceptibility"),
            ("lesion_erase", {}, "تزوير طبي: محو ورم داخل ROI", "forgery"),
            ("lesion_add", {}, "تزوير طبي: إضافة عقدة/ورم مصطنع", "forgery"),
            ("copy_move", {}, "هجوم النسخ واللصق Copy-Move", "forgery"),
            ("jpeg", {"quality": 90}, "ضغط JPEG (QF = 90)", "signal"),
            ("jpeg", {"quality": 70}, "ضغط JPEG (QF = 70)", "signal"),
            ("jpeg", {"quality": 50}, "ضغط JPEG (QF = 50)", "signal"),
            ("jpeg", {"quality": 30}, "ضغط JPEG شديد (QF = 30)", "signal"),
            ("gaussian_noise", {"variance": 0.002}, "تشويش غاوسي (σ² = 0.002)", "signal"),
            ("gaussian_noise", {"variance": 0.01}, "تشويش غاوسي قوي (σ² = 0.01)", "signal"),
            ("salt_pepper", {"density": 0.02}, "ملح وفلفل Salt & Pepper (2%)", "signal"),
            ("median_filter", {"ksize": 3}, "فلتر وسيطي Median (3×3)", "signal"),
            ("crop", {"percent": 15}, "اقتطاع الحافة Cropping (15%)", "signal"),
        ]

        rows = []
        for atype, aparams, label, cat in scenarios:
            if atype == "none":
                att = wm.copy()
                gt = np.zeros_like(wm)
            else:
                att, gt, _ = apply_attack(wm, atype, aparams, roi_block_mask)

            l1 = self.registry.verify(att, hmac_engine, record_id=rec_id)
            img_m = compute_image_metrics(orig, att)

            row = {
                "attack_type": atype,
                "label": label,
                "category": cat,
                "attacked_psnr": img_m["psnr_display"],
                "attacked_ssim": img_m["ssim"],
                "l1_nc": l1["nc"],
                "l1_ber": l1["ber"],
                "l1_passed": l1["matched"],
                "tamper_detected_blocks": None,
                "f1_score": None,
                "recovery_psnr": None,
                "status_text": "",
            }

            if cat in ("imperceptibility", "forgery"):
                l3 = extract_layer3_roni(att, hmac_engine, fallback_roi_block_mask=roi_block_mask)
                if l3.get("header_found") and l3.get("meta_valid"):
                    l2 = verify_and_reverse_layer2_roi(
                        att,
                        l3["roi_block_mask"],
                        l3["ehr_verification"]["ehr"],
                        hmac_engine,
                        l3["overflow_bytes"],
                        auth_bits=l3["auth_bits"],
                        pee_threshold=l3["pee_threshold"],
                        chained=l3["chained"],
                    )
                    row["tamper_detected_blocks"] = l2["tampered_blocks"]
                    if cat == "imperceptibility":
                        rev_m = compute_image_metrics(orig, l2["reversed_gray"], mask=roi_px_mask)
                        row["recovery_psnr"] = rev_m["psnr_display"]
                        row["status_text"] = (
                            "استرجاع أصلي 100% (PSNR = ∞)"
                            if rev_m["psnr_infinite"]
                            else f"PSNR = {rev_m['psnr_display']}"
                        )
                    else:
                        loc = compute_localization_scores(gt, l2["tamper_grid"], l3["roi_block_mask"])
                        rec = self_recover_roi(
                            l2["reversed_gray"], l3["roi_block_mask"], l2["tamper_grid"], l3["recovery_bytes"]
                        )
                        rec_m = compute_image_metrics(orig, rec, mask=roi_px_mask)
                        row["f1_score"] = loc["f1_score"]
                        row["recovery_psnr"] = rec_m["psnr_display"]
                        row["status_text"] = (
                            f"كشف F1={loc['f1_score']:.1f}% | ترميم {rec_m['psnr_display']}"
                        )
            else:
                row["status_text"] = (
                    f"صمود الطبقة 1 (NC={l1['nc']:.4f})"
                    if l1["matched"]
                    else f"انخفاض التطابق (NC={l1['nc']:.4f})"
                )

            rows.append(row)

        result = {
            "session_id": session_id,
            "total_tests": len(rows),
            "l1_pass_count": sum(1 for r in rows if r["l1_passed"]),
            "rows": rows,
        }
        sess["last_benchmark"] = result
        return result

    def generate_clinical_audit_pdf(self, session_id: str) -> bytes:
        """
        Generates a clean, native-font (ZERO Type3 font!) Clinical Audit PDF Report via Edge headless.
        Includes Original, Watermarked, Tamper Heatmap, Recovered scans, EHR HMAC, and Metrics.
        """
        sess = self._get(session_id)
        if sess["embed_result"] is None:
            raise ValueError("يرجى تضمين العلامة المائية أولاً قبل تصدير التقرير.")

        emb = sess["embed_result"]
        ver = sess.get("last_verify") or self.verify_and_recover(session_id=session_id)
        ehr = sess["ehr"]
        bench = sess.get("last_benchmark")

        bench_html = ""
        if bench and bench.get("rows"):
            trs = []
            for r in bench["rows"]:
                trs.append(
                    f"<tr>"
                    f"<td>{r['label']}</td>"
                    f"<td>{r['attacked_psnr']}</td>"
                    f"<td><strong>{r['l1_nc']:.4f}</strong></td>"
                    f"<td>{r['l1_ber']:.2f}%</td>"
                    f"<td>{r['f1_score'] if r['f1_score'] is not None else '—'}</td>"
                    f"<td>{r['recovery_psnr'] or '—'}</td>"
                    f"<td>{r['status_text']}</td>"
                    f"</tr>"
                )
            bench_html = f"""
            <h3 class="sec-title">نتائج اختبار الهجمات القياسية (Automated Attack Benchmark)</h3>
            <table>
              <thead>
                <tr>
                  <th>سيناريو الهجوم</th><th>PSNR بعد الهجوم</th><th>Layer 1 NC</th>
                  <th>BER</th><th>F1 الكشف</th><th>PSNR الاسترجاع</th><th>النتيجة</th>
                </tr>
              </thead>
              <tbody>{''.join(trs)}</tbody>
            </table>
            """

        rev_m = ver["layer2"].get("reversibility_metrics") or {}
        rec_m = ver["layer3"].get("recovery_metrics") or {}
        loc_m = ver["layer2"].get("localization_scores") or {}

        html = f"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
<meta charset="UTF-8">
<title>تقرير الفحص الجنائي الطبي - GP2</title>
<style>
  @page {{ size: A4 portrait; margin: 10mm 11mm; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
    color: #0f172a; background: #fff; font-size: 8.8pt; line-height: 1.45;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
  }}
  .header {{
    background: linear-gradient(135deg, #091e3a 0%, #0369a1 100%);
    color: #fff; padding: 14px 18px; border-radius: 8px; margin-bottom: 10px;
  }}
  .header h1 {{ font-size: 13.5pt; font-weight: 900; }}
  .header p {{ font-size: 8.5pt; color: #bae6fd; margin-top: 3px; }}
  .meta-bar {{
    display: flex; justify-content: space-between; font-size: 7.5pt; color: #cbd5e1;
    border-top: 1px solid rgba(255,255,255,0.25); padding-top: 5px; margin-top: 6px;
  }}
  .sec-title {{
    font-size: 9.8pt; font-weight: 800; color: #0f172a;
    border-bottom: 2px solid #0284c7; padding-bottom: 2px; margin: 10px 0 6px;
  }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 6px 0; }}
  .img-card {{
    border: 1px solid #cbd5e1; border-radius: 6px; padding: 5px; text-align: center; background: #f8fafc;
  }}
  .img-card img {{ width: 100%; height: 135px; object-fit: contain; background: #000; border-radius: 4px; }}
  .img-card .cap {{ font-size: 7.5pt; font-weight: 700; color: #334155; margin-top: 4px; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 7px; margin: 6px 0; }}
  .kpi {{
    border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px; text-align: center; background: #f8fafc;
  }}
  .kpi .val {{ font-size: 10.5pt; font-weight: 900; color: #0369a1; font-family: 'Consolas', monospace; }}
  .kpi .lbl {{ font-size: 7.2pt; color: #64748b; margin-top: 2px; }}
  .verdict {{
    padding: 8px 12px; border-radius: 6px; margin: 7px 0; font-weight: 800; font-size: 9pt;
    background: #f0fdf4; border: 1px solid #86efac; border-right: 4px solid #16a34a; color: #14532d;
  }}
  .verdict.warn {{ background: #fef2f2; border-color: #fecaca; border-right-color: #dc2626; color: #991b1b; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 7.5pt; margin: 5px 0; }}
  th {{ background: #0f172a; color: #fff; padding: 5px 6px; text-align: right; border: 1px solid #334155; }}
  td {{ padding: 4px 6px; border: 1px solid #cbd5e1; }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  .mono {{ font-family: 'Consolas', monospace; font-size: 7.5pt; direction: ltr; unicode-bidi: embed; }}
  .footer {{
    margin-top: 10px; padding-top: 5px; border-top: 1px solid #e2e8f0;
    font-size: 7.2pt; color: #64748b; text-align: center;
  }}
</style>
</head>
<body>
  <div class="header">
    <h1>تقرير التدقيق السريري والأمني للصور الطبية (Clinical Watermarking Audit Report)</h1>
    <p>نظام العلامات المائية ثلاثي الطبقات: Zero-Watermarking (DWT+DCT) | Reversible PEE + Block-HMAC | Arnold Chaotic Self-Recovery</p>
    <div class="meta-bar">
      <span>الجامعة الهاشمية — كلية الهندسة — قسم هندسة الحاسوب</span>
      <span>إشراف: د. سامر خصاونة | مشروع التخرج GP2</span>
      <span>تاريخ التقرير: {time.strftime("%Y-%m-%d %H:%M")}</span>
    </div>
  </div>

  <div class="verdict {'warn' if ver['overall_status'] != 'GENUINE' else ''}">
    الحالة النهائية للفحص: {ver['overall_title']}
  </div>

  <h3 class="sec-title">بيانات السجل الطبي الموثّق (Authenticated Patient EHR &amp; HMAC-SHA256)</h3>
  <table>
    <tr>
      <th>اسم المريض</th><td>{ehr.get('patient_name', '')}</td>
      <th>الرقم الطبي (ID)</th><td class="mono">{ehr.get('patient_id', '')}</td>
      <th>الجنس / العمر</th><td>{ehr.get('sex', '')} / {ehr.get('age', '')}</td>
    </tr>
    <tr>
      <th>المستشفى / المركز</th><td>{ehr.get('hospital_name', '')}</td>
      <th>تاريخ الفحص</th><td class="mono">{ehr.get('study_date', '')} {ehr.get('study_time', '')}</td>
      <th>نوع التصوير</th><td>{ehr.get('modality', '')}</td>
    </tr>
    <tr>
      <th>رمز توثيق HMAC-SHA256</th><td colspan="3" class="mono">{emb['layer3']['ehr_hmac']}</td>
      <th>معرّف الطبقة الأولى</th><td class="mono">{emb['layer1']['record_id']}</td>
    </tr>
  </table>

  <h3 class="sec-title">المقارنة البصرية الجنائية (Visual Clinical Inspection)</h3>
  <div class="grid-4">
    <div class="img-card"><img src="{emb['original_b64']}"><div class="cap">1. الصورة الأصلية (Original)</div></div>
    <div class="img-card"><img src="{emb['watermarked_b64']}"><div class="cap">2. الموسومة (Watermarked)</div></div>
    <div class="img-card"><img src="{ver['heatmap_b64']}"><div class="cap">3. خريطة كشف التزوير (Heatmap)</div></div>
    <div class="img-card"><img src="{ver['recovered_b64']}"><div class="cap">4. المسترجعة ذاتياً (Recovered)</div></div>
  </div>

  <h3 class="sec-title">المقاييس الرياضية والأمنية (Quantitative Performance Metrics)</h3>
  <div class="kpi-grid">
    <div class="kpi"><div class="val">{emb['full_metrics']['psnr_display']}</div><div class="lbl">جودة الصورة الموسومة (PSNR)</div></div>
    <div class="kpi"><div class="val">{emb['full_metrics']['ssim']:.4f}</div><div class="lbl">التشابه الهيكلي (SSIM)</div></div>
    <div class="kpi"><div class="val">{ver['layer1'].get('nc', 0):.4f}</div><div class="lbl">تطابق الطبقة الأولى (NC)</div></div>
    <div class="kpi"><div class="val">{(rec_m.get('psnr_display') or rev_m.get('psnr_display') or '—')}</div><div class="lbl">جودة الـ ROI بعد الاسترجاع</div></div>
  </div>
  <table>
    <tr>
      <th>السيناريو المختبر</th><td>{ver['attack_desc']}</td>
      <th>الكتل المتلاعب بها في ROI</th><td>{ver['layer2']['tampered_blocks']} / {ver['layer2']['total_roi_blocks']} ({ver['layer2']['tamper_pct']}%)</td>
      <th>دقة التوطين (F1)</th><td>{f"{loc_m['f1_score']}%" if loc_m else 'N/A (لا يوجد تزوير)'}</td>
    </tr>
    <tr>
      <th>معاملات Arnold Cat Map</th><td class="mono">p={emb['layer3']['arnold_params']['p']}, q={emb['layer3']['arnold_params']['q']}, iter=5</td>
      <th>عتبة PEE والـ Overflow</th><td class="mono">T={emb['layer2']['pee_threshold']} | OVF={emb['layer2']['overflow_count']} px</td>
      <th>عمق تضمين RONI</th><td class="mono">{emb['layer3']['lsb_depth_used']}-bit LSB</td>
    </tr>
  </table>

  {bench_html}

  <div class="footer">
    الجامعة الهاشمية — كلية الهندسة — قسم هندسة الحاسوب | نظام حماية الصور الطبية GP2 © 2026
  </div>
</body>
</html>"""

        with tempfile.TemporaryDirectory() as tmp:
            html_file = os.path.join(tmp, "audit_report.html")
            pdf_file = os.path.join(tmp, "audit_report.pdf")
            with open(html_file, "w", encoding="utf-8") as f:
                f.write(html)
            subprocess.run(
                [
                    EDGE_PATH,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-sandbox",
                    "--run-all-compositor-stages-before-draw",
                    f"--print-to-pdf={pdf_file}",
                    "--print-to-pdf-no-header",
                    html_file,
                ],
                capture_output=True,
                timeout=60,
            )
            if not os.path.exists(pdf_file):
                raise RuntimeError("تعذر توليد ملف التقرير PDF.")
            with open(pdf_file, "rb") as f:
                return f.read()

    def _get(self, session_id: str) -> dict:
        if session_id not in self.sessions:
            raise KeyError("الجلسة غير موجودة أو انتهت صلاحيتها. يرجى تحميل صورة من جديد.")
        return self.sessions[session_id]

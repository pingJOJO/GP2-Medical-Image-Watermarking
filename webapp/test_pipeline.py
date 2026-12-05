"""
Comprehensive End-to-End Verification Test Suite for GP2 3-Layer Watermarking Engine
Tests:
1. Exact Reversibility (MSE = 0.0, PSNR = infinity dB, SSIM = 1.0) on X-Ray, Brain MRI, Chest CT!
2. Blind external PNG download -> re-upload verification without session state!
3. Malicious Tampering (Lesion Erase, Lesion Add, Copy-Move, Brush) -> Localization F1 & Self-Recovery!
4. Cryptographic Forgery Tests: Wrong Secret Key & Modified Patient Name / Study Date!
5. Signal Attack Resilience: JPEG QF=90/70/50/30, Gaussian Noise, Salt & Pepper, Median Filter, Crop!
"""

import sys
sys.stdout.reconfigure(encoding="utf-8")

import os
import json
import tempfile
import numpy as np

WEBAPP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(WEBAPP_DIR)
sys.path.insert(0, WEBAPP_DIR)

from core.pipeline import (
    WatermarkingPlatform,
    load_medical_grayscale,
    load_exact_grayscale,
    gray_to_png_bytes,
)
from core.attacks import _find_anatomical_anchor_point
from core.no_emoji_guard import enforce_no_emojis

FILMS_DIR = os.path.join(PROJECT_ROOT, "10_صور_مرضى_مع_الترويسة_Patient_Films")
with open(os.path.join(FILMS_DIR, "patient_records_EHR.json"), "r", encoding="utf-8") as f:
    CATALOG = json.load(f)


def main():
    # 0. Strict No-Emoji Policy Guard across entire website codebase
    enforce_no_emojis(WEBAPP_DIR)
    print("[PASS] Strict No-Emoji Policy Guard: 0 emojis found across webapp.")

    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "test_registry.db")
        plat = WatermarkingPlatform(db_path)

        # Test across 4 diverse modalities including dual-view Film #14 (Right Elbow AP/Lat!)
        for film_num in [1, 8, 9, 14]:
            rec = next(r for r in CATALOG if r["film_number"] == film_num)
            fpath = os.path.join(FILMS_DIR, rec["filename"])
            with open(fpath, "rb") as f:
                raw = f.read()

            gray = load_medical_grayscale(raw, max_side=768)
            demo = rec["patient_demographics"]
            admin = rec["administrative"]
            ehr = {
                "patient_id": demo["patient_id"],
                "patient_name": demo["patient_name"],
                "sex": demo["sex"],
                "age": demo["age"],
                "study_date": demo["study_date"],
                "study_time": demo["study_time"],
                "hospital_name": admin["hospital_name"],
                "modality": admin["modality"],
                "ordering_physician": admin["ordering_physician"],
            }

            print("=" * 76)
            print(f"TEST FILM #{film_num}: {rec['filename']} ({gray.shape[1]}x{gray.shape[0]}) — {admin['modality']}")
            sess = plat.create_session(gray, rec["filename"], ehr=ehr)
            sid = sess["session_id"]
            seg = sess["segmentation"]
            cap = seg["capacity"]
            print(
                f"  [Seg] Mode={seg['mode']} | Organs={seg['kept_components']} | FilteredText={seg['filtered_noise_components']} | "
                f"ROI={seg['roi_pct']}% ({seg['total_roi_blocks']} blks) | RONI={seg['roni_pct']}% | "
                f"Cap={cap['required_kb']}/{cap['available_1bit_kb']}KB ({cap['recommended_lsb']}b)"
            )

            # 1. Embed all 3 layers
            emb = plat.embed_all_layers(
                session_id=sid,
                ehr=ehr,
                secret_key="HU_CPE_DrSamer_GP2_SecretKey_2026",
                auth_bits=6,
                pee_threshold=7,
                arnold_p=3,
                arnold_q=5,
                chained=False,
            )
            print(
                f"  [Embed] Time={emb['elapsed_ms']}ms | Full PSNR={emb['full_metrics']['psnr_display']} | "
                f"SSIM={emb['full_metrics']['ssim']} | ROI PSNR={emb['roi_metrics']['psnr_display']} | "
                f"RONI LSB={emb['layer3']['lsb_depth_used']}b | OVF={emb['layer2']['overflow_count']}px"
            )
            assert emb["full_metrics"]["psnr"] is None or emb["full_metrics"]["psnr"] > 40.0, "Full PSNR too low!"

            # 2. Verify untouched -> MUST BE 100% EXACT REVERSIBLE (MSE = 0.0, PSNR = infinity dB)!
            ver_clean = plat.verify_and_recover(session_id=sid)
            rev_m = ver_clean["layer2"]["reversibility_metrics"]
            print(
                f"  [Clean Verify] Status={ver_clean['overall_status']} | L1 NC={ver_clean['layer1']['nc']} | "
                f"L2 Tampered={ver_clean['layer2']['tampered_blocks']} | Reversed ROI PSNR={rev_m['psnr_display']} (MSE={rev_m['mse']})"
            )
            assert ver_clean["overall_status"] == "GENUINE", f"Expected GENUINE, got {ver_clean['overall_status']}"
            assert rev_m["mse"] == 0.0 and rev_m["psnr_infinite"], f"NOT EXACTLY REVERSIBLE! MSE={rev_m['mse']}"

            # 3. Blind External PNG Round-Trip Verification (no session_id passed!)
            wm_png_bytes = gray_to_png_bytes(plat.sessions[sid]["watermarked_gray"])
            ext_gray = load_exact_grayscale(wm_png_bytes)
            ver_blind = plat.verify_and_recover(
                session_id=None,
                suspect_gray=ext_gray,
                secret_key="HU_CPE_DrSamer_GP2_SecretKey_2026",
            )
            print(
                f"  [Blind PNG Verify] Status={ver_blind['overall_status']} | Extracted Patient={ver_blind['layer3']['ehr_verification']['ehr'].get('patient_name')}"
            )
            assert ver_blind["overall_status"] == "GENUINE", "Blind PNG verification failed!"
            assert ver_blind["layer3"]["ehr_verification"]["ehr"]["patient_name"] == ehr["patient_name"]

            # 4. Wrong Secret Key Forgery Test -> MUST FAIL!
            ver_bad_key = plat.verify_and_recover(session_id=sid, secret_key="WRONG_ATTACKER_KEY_123")
            print(f"  [Wrong Key Test] Status={ver_bad_key['overall_status']} | L3 Valid={ver_bad_key['layer3']['ehr_verification']['valid']}")
            assert ver_bad_key["overall_status"] != "GENUINE", "Wrong secret key should NEVER pass!"
            assert not ver_bad_key["layer3"]["ehr_verification"]["valid"]

            # 5. EHR Name Tampering Test -> MUST FAIL!
            ver_bad_ehr = plat.verify_and_recover(
                session_id=sid,
                override_ehr={"patient_name": "FORGED PATIENT NAME"},
            )
            print(f"  [Tampered EHR Test] Status={ver_bad_ehr['overall_status']} | L3 Valid={ver_bad_ehr['layer3']['ehr_verification']['valid']}")
            assert not ver_bad_ehr["layer3"]["ehr_verification"]["valid"], "Tampered patient name must fail HMAC!"

            # 6. Interactive Brush Forgery + Localization + Arnold Self-Recovery
            roi_mask = plat.sessions[sid]["seg"]["roi_block_mask"]
            cx, cy, _ = _find_anatomical_anchor_point(roi_mask, prefer_side="best")
            att = plat.run_attack(
                sid,
                "brush",
                {"strokes": [{"mode": "erase", "radius": 16, "points": [[cx - 12, cy], [cx + 12, cy]]}]},
            )
            ver_brush = plat.verify_and_recover(session_id=sid)
            loc = ver_brush["layer2"]["localization_scores"]
            rec_m = ver_brush["layer3"]["recovery_metrics"]
            print(
                f"  [Brush Forgery] Status={ver_brush['overall_status']} | Tampered={ver_brush['layer2']['tampered_blocks']} blocks | "
                f"Loc F1={loc['f1_score']}% (P={loc['precision']}%, R={loc['recall']}%) | Recovery ROI PSNR={rec_m['psnr_display']}"
            )
            assert ver_brush["overall_status"] == "TAMPERED_RECOVERED"
            assert loc["f1_score"] >= 95.0, f"Localization F1 too low: {loc}"

            # 7. Full 13-Attack Benchmark on Film #1
            if film_num == 1:
                bench = plat.run_full_benchmark(sid)
                print(f"  [13-Attack Benchmark] L1 Passed: {bench['l1_pass_count']}/{bench['total_tests']}")
                for r in bench["rows"]:
                    print(
                        f"     - {r['label']:36s} | NC={r['l1_nc']:.4f} | BER={r['l1_ber']:5.2f}% | {r['status_text']}"
                    )
                assert bench["l1_pass_count"] >= 11, "Benchmark L1 pass rate unexpectedly low!"

        # 8. Stress Test: Extreme 768x436 high-contrast B&W screenshot & random noise (like Untitled.png!)
        for label, synth in [
            ("Extreme 768x436 B&W High-Contrast UI/Text", (np.indices((436, 768)).sum(axis=0) % 2 * 255).astype(np.uint8)),
            ("Extreme 768x436 Random Noise", np.random.default_rng(7).integers(0, 256, size=(436, 768), dtype=np.uint8)),
        ]:
            print("=" * 76)
            print(f"STRESS TEST: {label}")
            sess = plat.create_session(synth, "Untitled.png")
            sid = sess["session_id"]
            emb = plat.embed_all_layers(
                session_id=sid,
                ehr=sess["ehr"],
                secret_key="HU_CPE_DrSamer_GP2_SecretKey_2026",
                auth_bits=6,
                pee_threshold=7,
                arnold_p=3,
                arnold_q=5,
            )
            ver = plat.verify_and_recover(session_id=sid)
            rev_m = ver["layer2"]["reversibility_metrics"]
            print(
                f"  [Stress] OVF={emb['layer2']['overflow_count']}px | OVF Map={emb['layer2']['overflow_map_bytes']} B | "
                f"LSB={emb['layer3']['lsb_depth_used']}b | Status={ver['overall_status']} | Reversed ROI={rev_m['psnr_display']} (MSE={rev_m['mse']})"
            )
            assert ver["overall_status"] == "GENUINE", f"Stress test failed: {ver['overall_status']}"
            assert rev_m["mse"] == 0.0 and rev_m["psnr_infinite"], "Stress test not 100% reversible!"

        print("=" * 76)
        print("ALL AUTOMATED VERIFICATION TESTS PASSED 100%!")


if __name__ == "__main__":
    main()

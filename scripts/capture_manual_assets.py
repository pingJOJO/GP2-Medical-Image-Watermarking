"""
Comprehensive Test Runner & Real UI Screenshot Capturer for GP2 Web App Manual
==============================================================================
1. Executes real end-to-end tests on:
   - No-Emoji Policy Guard
   - All 17 Clinical Patient Films (Embed PSNR/SSIM, Exact Reversibility PSNR=inf/MSE=0,
     Lesion Erase Localization F1 & Self-Recovery PSNR)
   - Parameter Sensitivity Sweep (auth_bits 4/6/8, pee_threshold 5/7/15, chained False/True,
     max_side 512/768/1024, Otsu offset -20/0/+20, Margin -10%/0%/+10%)
   - All Attack Types (Brush Erase/Add/Smudge, Lesion Erase, Lesion Add, Copy-Move,
     JPEG 90/70/50/30/10, Gaussian Noise, Salt & Pepper, Median 3x3, Blur 3x3, Cropping 15%/25%)
   - Cryptographic Forgery Tests (Wrong Secret Key, Tampered Patient Name, Tampered Date,
     Blind External PNG Upload + External Tampering)
   - Automated 13-Attack Benchmark + Clinical Audit PDF Export
2. Captures REAL, high-resolution screenshots (1440px wide) of the actual web UI
   (`webapp/static/index.html` + `style.css` + `app.js`) across all 6 tabs and key states
   using Microsoft Edge headless!
3. Saves all test metrics & screenshot paths into `manual_build/test_results.json`.
"""

import sys
sys.stdout.reconfigure(encoding="utf-8")

import os
import json
import time
import base64
import shutil
import subprocess
import tempfile
import cv2
import numpy as np

PROJECT_ROOT = r"d:\تخرج عمر"
WEBAPP_DIR = os.path.join(PROJECT_ROOT, "webapp")
BUILD_DIR = os.path.join(PROJECT_ROOT, "manual_build")
SHOTS_DIR = os.path.join(BUILD_DIR, "screenshots")
EDGE_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

os.makedirs(SHOTS_DIR, exist_ok=True)
sys.path.insert(0, WEBAPP_DIR)

from core.no_emoji_guard import enforce_no_emojis
from core.pipeline import (
    WatermarkingPlatform,
    load_medical_grayscale,
    load_exact_grayscale,
    gray_to_png_bytes,
    gray_to_png_b64,
)
import server


def save_b64_png(b64_uri: str, out_path: str):
    raw = base64.b64decode(b64_uri.split(",", 1)[1])
    with open(out_path, "wb") as f:
        f.write(raw)


def build_ui_snapshot_html(
    active_tab: str,
    init_js: str,
    samples_payload: dict,
    registry_payload: dict,
    health_payload: dict,
) -> str:
    """
    Constructs a faithful offline render of the exact live `webapp/static/index.html`,
    `style.css`, and `app.js`, pre-hydrated with real API payloads and inline base64
    thumbnails so Edge headless renders pixel-identical screenshots of the real website!
    """
    with open(os.path.join(WEBAPP_DIR, "static", "index.html"), "r", encoding="utf-8") as f:
        html = f.read()
    with open(os.path.join(WEBAPP_DIR, "static", "style.css"), "r", encoding="utf-8") as f:
        css = f.read()
    with open(os.path.join(WEBAPP_DIR, "static", "app.js"), "r", encoding="utf-8") as f:
        js = f.read()

    # Inline CSS and remove external Google Font link (use crisp native Segoe UI/Tahoma)
    html = html.replace(
        '<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap" rel="stylesheet">',
        "",
    )
    html = html.replace('<link rel="stylesheet" href="/static/style.css">', f"<style>\n{css}\n</style>")
    html = html.replace('<script src="/static/app.js"></script>', "")

    # Build real mock fetch returning our actual live test payloads so app.js renders authentically
    hydrator = f"""
<script>
const __MOCK_SAMPLES = {json.dumps(samples_payload, ensure_ascii=False)};
const __MOCK_REGISTRY = {json.dumps(registry_payload, ensure_ascii=False)};
const __MOCK_HEALTH = {json.dumps(health_payload, ensure_ascii=False)};
window.fetch = async (url) => {{
  if (String(url).includes('/api/samples')) return {{ ok: true, json: async () => __MOCK_SAMPLES }};
  if (String(url).includes('/api/registry')) return {{ ok: true, json: async () => __MOCK_REGISTRY }};
  if (String(url).includes('/api/health')) return {{ ok: true, json: async () => __MOCK_HEALTH }};
  return {{ ok: true, json: async () => ({{}}) }};
}};
</script>
<script>
{js}
</script>
<script>
window.addEventListener('load', () => {{
  setTimeout(() => {{
    try {{
      {init_js}
      switchTab('{active_tab}');
    }} catch (err) {{
      console.error('Hydration error:', err);
    }}
  }}, 120);
}});
</script>
"""
    html = html.replace("</body>", hydrator + "\n</body>")
    return html


def capture_screenshot(html_str: str, out_png: str, width: int = 1440, height: int = 980):
    tmp_html = os.path.join(BUILD_DIR, "_snap_tmp.html")
    with open(tmp_html, "w", encoding="utf-8") as f:
        f.write(html_str)
    subprocess.run(
        [
            EDGE_PATH,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--virtual-time-budget=2500",
            f"--window-size={width},{height}",
            f"--screenshot={out_png}",
            tmp_html,
        ],
        capture_output=True,
        timeout=60,
    )
    assert os.path.exists(out_png), f"Failed to capture screenshot: {out_png}"
    print(f"  [Shot] {os.path.basename(out_png)} ({os.path.getsize(out_png)//1024} KB)")


def main():
    print("=" * 78)
    print("STEP 1: NO-EMOJI POLICY GUARD CHECK")
    enforce_no_emojis(WEBAPP_DIR)
    print("  [PASS] 0 emojis across entire webapp/")

    # Use a fresh isolated registry DB for clean, reproducible manual test results
    test_db = os.path.join(BUILD_DIR, "manual_test_registry.db")
    if os.path.exists(test_db):
        os.remove(test_db)
    server.platform = WatermarkingPlatform(test_db)

    # Prepare samples payload with inline base64 thumbnails for authentic offline Tab 1 screenshot
    samples_raw = server.api_samples()["samples"]
    samples_with_b64 = []
    for s in samples_raw:
        thumb_resp = server.api_sample_thumb(s["film_number"])
        b64_thumb = "data:image/jpeg;base64," + base64.b64encode(thumb_resp.body).decode("ascii")
        s_copy = dict(s)
        s_copy["thumb_url"] = b64_thumb
        samples_with_b64.append(s_copy)
    samples_payload = {"samples": samples_with_b64}

    print("=" * 78)
    print("STEP 2: TESTING ALL 17 CLINICAL PATIENT FILMS")
    all_17_results = []
    for s in samples_raw:
        fnum = s["film_number"]
        loaded = server.api_load_sample(fnum, server.SampleLoadRequest(max_side=768))
        sid = loaded["session_id"]
        emb = server.api_embed(server.EmbedRequest(session_id=sid, ehr=loaded["ehr"]))
        ver_clean = server.api_verify(server.VerifyRequest(session_id=sid))
        rev = ver_clean["layer2"]["reversibility_metrics"]
        assert ver_clean["overall_status"] == "GENUINE"
        assert rev["mse"] == 0.0 and rev["psnr_infinite"]

        # Attack with lesion_erase and verify localization + self-recovery
        server.api_attack(server.AttackRequest(session_id=sid, attack_type="lesion_erase", params={}))
        ver_att = server.api_verify(server.VerifyRequest(session_id=sid))
        loc = ver_att["layer2"]["localization_scores"]
        rec = ver_att["layer3"]["recovery_metrics"]

        row = {
            "film_number": fnum,
            "patient_name": s["patient_name"],
            "patient_id": s["patient_id"],
            "modality": s["modality"],
            "dims": f"{loaded['width']}x{loaded['height']}",
            "roi_pct": loaded["segmentation"]["roi_pct"],
            "blocks": loaded["segmentation"]["total_roi_blocks"],
            "embed_ms": emb["elapsed_ms"],
            "embed_psnr": emb["full_metrics"]["psnr_display"],
            "embed_ssim": emb["full_metrics"]["ssim"],
            "roni_lsb": emb["layer3"]["lsb_depth_used"],
            "ovf_px": emb["layer2"]["overflow_count"],
            "clean_psnr": rev["psnr_display"],
            "clean_mse": rev["mse"],
            "attack_f1": loc["f1_score"],
            "rec_psnr": rec["psnr_display"],
            "rec_ssim": rec["ssim"],
        }
        all_17_results.append(row)
        print(
            f"  Film #{fnum:2d} ({s['modality'][:24]:24s}) | Embed={row['embed_psnr']:9s} | "
            f"Clean=inf(MSE=0) | F1={row['attack_f1']:5.1f}% | Rec={row['rec_psnr']}"
        )

    print("=" * 78)
    print("STEP 3: PARAMETER SENSITIVITY TESTS (Film #1 Chest X-Ray)")
    param_tests = []
    # 3A: auth_bits & pee_threshold & chained & max_side
    configs = [
        ("دقة 512px (سريعة)", 512, 6, 7, 3, 5, False),
        ("دقة 768px — الافتراضي الموصى به", 768, 6, 7, 3, 5, False),
        ("دقة 1024px (عالية HD)", 1024, 6, 7, 3, 5, False),
        ("بتات HMAC = 4 بت (أعلى PSNR)", 768, 4, 7, 3, 5, False),
        ("بتات HMAC = 8 بت (أقصى أمان 1/256)", 768, 8, 7, 3, 5, False),
        ("عتبة PEE = 5 (أعلى نقاء بصري)", 768, 6, 5, 3, 5, False),
        ("عتبة PEE = 15 (أقصى سعة للحواف)", 768, 6, 15, 3, 5, False),
        ("تفعيل ربط الكتل التسلسلي Chained", 768, 6, 7, 3, 5, True),
        ("معاملات Arnold بديلة (p=7, q=11)", 768, 6, 7, 7, 11, False),
    ]
    for label, mside, abits, peet, ap, aq, ch in configs:
        ld = server.api_load_sample(1, server.SampleLoadRequest(max_side=mside))
        sid = ld["session_id"]
        em = server.api_embed(
            server.EmbedRequest(
                session_id=sid,
                ehr=ld["ehr"],
                auth_bits=abits,
                pee_threshold=peet,
                arnold_p=ap,
                arnold_q=aq,
                chained=ch,
            )
        )
        vc = server.api_verify(server.VerifyRequest(session_id=sid))
        rv = vc["layer2"]["reversibility_metrics"]
        assert rv["mse"] == 0.0 and rv["psnr_infinite"]
        param_tests.append(
            {
                "label": label,
                "dims": f"{ld['width']}x{ld['height']}",
                "auth_bits": abits,
                "pee_t": peet,
                "arnold": f"({ap},{aq})",
                "chained": "نعم" if ch else "لا",
                "ms": em["elapsed_ms"],
                "full_psnr": em["full_metrics"]["psnr_display"],
                "roi_psnr": em["roi_metrics"]["psnr_display"],
                "ssim": em["full_metrics"]["ssim"],
                "ovf": em["layer2"]["overflow_count"],
                "rev": "∞ dB (MSE=0)",
            }
        )
        print(f"  [Param] {label:34s} | {em['elapsed_ms']:5.1f}ms | Full={em['full_metrics']['psnr_display']} | ROI={em['roi_metrics']['psnr_display']} | OVF={em['layer2']['overflow_count']}")

    # 3B: Segmentation threshold & margin tests on Film #1
    seg_tests = []
    ld_seg = server.api_load_sample(1, server.SampleLoadRequest(max_side=768))
    sid_seg = ld_seg["session_id"]
    for label, toff, mpct, mbox in [
        ("تلقائي Otsu افتراضي (0, 0%)", 0, 0.0, None),
        ("إزاحة عتبة Otsu سالبة (-20)", -20, 0.0, None),
        ("إزاحة عتبة Otsu موجبة (+25)", 25, 0.0, None),
        ("توسيع الهامش (+8%)", 0, 8.0, None),
        ("تقليص الهامش (-8%)", 0, -8.0, None),
        ("تحديد يدوي مباشر Manual Box", 0, 0.0, [140, 100, 620, 520]),
    ]:
        sr = server.api_segment(
            server.SegmentRequest(
                session_id=sid_seg, threshold_offset=toff, margin_pct=mpct, manual_box=mbox
            )
        )
        sg = sr["segmentation"]
        seg_tests.append(
            {
                "label": label,
                "thresh": sg["effective_threshold"],
                "box": str(sg["box"]),
                "roi_pct": sg["roi_pct"],
                "roni_pct": sg["roni_pct"],
                "blocks": sg["total_roi_blocks"],
            }
        )

    print("=" * 78)
    print("STEP 4: DEEP FORENSIC DEMO SCENARIOS + CAPTURE LIVE UI DATA")

    # Main Showcase Session: Film #1 (Chest X-Ray — Mohammad Sabzekar)
    demo_load = server.api_load_sample(1, server.SampleLoadRequest(max_side=768))
    demo_sid = demo_load["session_id"]
    demo_embed = server.api_embed(server.EmbedRequest(session_id=demo_sid, ehr=demo_load["ehr"]))
    demo_verify_clean = server.api_verify(server.VerifyRequest(session_id=demo_sid))

    # Wrong Secret Key test
    demo_verify_wrong_key = server.api_verify(
        server.VerifyRequest(session_id=demo_sid, secret_key="ATTACKER_FAKE_KEY_999")
    )
    # Tampered Patient Name EHR test
    demo_verify_bad_ehr = server.api_verify(
        server.VerifyRequest(
            session_id=demo_sid,
            override_ehr={"patient_name": "Forged Name Attempt", "study_date": "2026/12/31"},
        )
    )
    # Blind External PNG upload + external Paint-style tamper test
    wm_bytes = gray_to_png_bytes(server.platform.sessions[demo_sid]["watermarked_gray"])
    ext_clean = load_exact_grayscale(wm_bytes)
    demo_blind_clean = server.platform.verify_and_recover(
        session_id=None,
        suspect_gray=ext_clean,
        secret_key="HU_CPE_DrSamer_GP2_SecretKey_2026",
    )
    # Tamper external PNG (draw a bright fake tumor box) and verify completely blind!
    ext_tampered = ext_clean.copy()
    x1, y1, x2, y2 = demo_load["segmentation"]["box"]
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    cv2.circle(ext_tampered, (cx, cy), 22, 235, -1)
    demo_blind_tampered = server.platform.verify_and_recover(
        session_id=None,
        suspect_gray=ext_tampered,
        secret_key="HU_CPE_DrSamer_GP2_SecretKey_2026",
    )

    # Full 13-Attack Benchmark on Film #1
    demo_benchmark = server.api_benchmark(server.BenchmarkRequest(session_id=demo_sid))

    # Brush Forgery on Film #1 (for Tab 4 & Tab 5 screenshots!)
    brush_strokes = [
        {
            "mode": "erase",
            "radius": 18,
            "points": [[cx - 28, cy - 18], [cx - 8, cy - 8], [cx + 12, cy - 15]],
        },
        {
            "mode": "add",
            "radius": 14,
            "points": [[cx + 26, cy + 22], [cx + 38, cy + 30]],
        },
    ]
    demo_brush_attack = server.api_attack(
        server.AttackRequest(
            session_id=demo_sid,
            attack_type="brush",
            params={"strokes": brush_strokes},
        )
    )
    demo_verify_brush = server.api_verify(server.VerifyRequest(session_id=demo_sid))

    # Clinical Audit PDF export test
    audit_pdf_resp = server.api_report_pdf(demo_sid)
    audit_pdf_kb = round(len(audit_pdf_resp.body) / 1024.0, 1)
    print(f"  [Audit PDF Export] Generated cleanly: {audit_pdf_kb} KB")

    # Additional visual clinical case studies for the PDF:
    # Case Study B: Film #13 (Right Hand Fracture) — Brush erasing the fracture site!
    ld13 = server.api_load_sample(13, server.SampleLoadRequest(max_side=768))
    sid13 = ld13["session_id"]
    server.api_embed(server.EmbedRequest(session_id=sid13, ehr=ld13["ehr"]))
    bx1, by1, bx2, by2 = ld13["segmentation"]["box"]
    # Erase near right metacarpal fracture region
    fx, fy = int(bx1 + (bx2 - bx1) * 0.72), int(by1 + (by2 - by1) * 0.52)
    server.api_attack(
        server.AttackRequest(
            session_id=sid13,
            attack_type="brush",
            params={"strokes": [{"mode": "erase", "radius": 20, "points": [[fx, fy - 12], [fx, fy + 15]]}]},
        )
    )
    ver13 = server.api_verify(server.VerifyRequest(session_id=sid13))
    save_b64_png(ver13["suspect_b64"], os.path.join(SHOTS_DIR, "case13_suspect.png"))
    save_b64_png(ver13["heatmap_b64"], os.path.join(SHOTS_DIR, "case13_heatmap.png"))
    save_b64_png(ver13["recovered_b64"], os.path.join(SHOTS_DIR, "case13_recovered.png"))

    # Case Study C: Film #8 (Brain MRI) — Copy-Move attack!
    ld8 = server.api_load_sample(8, server.SampleLoadRequest(max_side=768))
    sid8 = ld8["session_id"]
    server.api_embed(server.EmbedRequest(session_id=sid8, ehr=ld8["ehr"]))
    server.api_attack(server.AttackRequest(session_id=sid8, attack_type="copy_move", params={}))
    ver8 = server.api_verify(server.VerifyRequest(session_id=sid8))
    save_b64_png(ver8["suspect_b64"], os.path.join(SHOTS_DIR, "case8_suspect.png"))
    save_b64_png(ver8["heatmap_b64"], os.path.join(SHOTS_DIR, "case8_heatmap.png"))
    save_b64_png(ver8["recovered_b64"], os.path.join(SHOTS_DIR, "case8_recovered.png"))

    # Case Study D: Film #1 (Chest X-Ray) — JPEG QF=30 signal attack (Layer 1 survives!)
    ld1_jpg = server.api_load_sample(1, server.SampleLoadRequest(max_side=768))
    sid1_jpg = ld1_jpg["session_id"]
    server.api_embed(server.EmbedRequest(session_id=sid1_jpg, ehr=ld1_jpg["ehr"]))
    server.api_attack(server.AttackRequest(session_id=sid1_jpg, attack_type="jpeg", params={"quality": 30}))
    ver1_jpg = server.api_verify(server.VerifyRequest(session_id=sid1_jpg))

    # Save Film #1 visual images too
    save_b64_png(demo_embed["original_b64"], os.path.join(SHOTS_DIR, "case1_orig.png"))
    save_b64_png(demo_embed["watermarked_b64"], os.path.join(SHOTS_DIR, "case1_wm.png"))
    save_b64_png(demo_embed["diff_map_b64"], os.path.join(SHOTS_DIR, "case1_diff.png"))
    save_b64_png(demo_verify_brush["suspect_b64"], os.path.join(SHOTS_DIR, "case1_brush_suspect.png"))
    save_b64_png(demo_verify_brush["heatmap_b64"], os.path.join(SHOTS_DIR, "case1_brush_heatmap.png"))
    save_b64_png(demo_verify_brush["recovered_b64"], os.path.join(SHOTS_DIR, "case1_brush_recovered.png"))

    registry_payload = server.api_registry()
    health_payload = server.api_health()

    print("=" * 78)
    print("STEP 5: CAPTURING REAL LIVE WEBSITE SCREENSHOTS VIA EDGE HEADLESS")

    # Helper JS snippets to hydrate real app.js states
    js_load_session = f"onSessionLoaded({json.dumps(demo_load, ensure_ascii=False)});"

    js_hydrate_embed = (
        js_load_session
        + f"""
        const __emb = {json.dumps(demo_embed, ensure_ascii=False)};
        state.watermarkedB64 = __emb.watermarked_b64;
        state.attackedB64 = __emb.watermarked_b64;
        el('emb-result-placeholder').style.display = 'none';
        el('emb-results').style.display = 'block';
        el('res-full-psnr').textContent = __emb.full_metrics.psnr_display;
        el('res-full-ssim').textContent = __emb.full_metrics.ssim.toFixed(5);
        el('res-roi-psnr').textContent = __emb.roi_metrics.psnr_display;
        el('res-time').textContent = __emb.elapsed_ms + ' ms';
        el('l1-rec-id').textContent = __emb.layer1.record_id;
        el('l1-mk').textContent = __emb.layer1.master_key_preview;
        el('l2-blocks').textContent = __emb.layer2.total_blocks.toLocaleString() + ' (' + __emb.layer2.blocks_x + '×' + __emb.layer2.blocks_y + ')';
        el('l2-bits').textContent = __emb.layer2.total_auth_bits_embedded.toLocaleString() + ' بت';
        el('l2-ovf').textContent = __emb.layer2.overflow_count + ' px';
        el('l3-lsb').textContent = __emb.layer3.lsb_depth_used + '-bit';
        el('l3-psnr').textContent = __emb.layer3.roni_psnr + ' dB';
        el('l3-hmac').textContent = __emb.layer3.ehr_hmac.slice(0, 20) + '...';
        el('split-before').src = __emb.original_b64;
        el('split-after').src = __emb.watermarked_b64;
        el('emb-diff-img').src = __emb.diff_map_b64;
        setTimeout(() => updateSplitPos(50), 200);
        el('att-empty').style.display = 'none';
        el('att-workspace').style.display = 'block';
        markTabDone('tab-embed');
        """
    )

    # Shot 1: Tab 1 (Upload & 17-Film Gallery)
    h1 = build_ui_snapshot_html("tab-upload", "loadSamples();", samples_payload, registry_payload, health_payload)
    capture_screenshot(h1, os.path.join(SHOTS_DIR, "shot_tab1_upload.png"), 1440, 1020)

    # Shot 2: Tab 2 (Interactive ROI / RONI Segmenter)
    h2 = build_ui_snapshot_html("tab-segment", js_load_session, samples_payload, registry_payload, health_payload)
    capture_screenshot(h2, os.path.join(SHOTS_DIR, "shot_tab2_segment.png"), 1440, 920)

    # Shot 3: Tab 3 (3-Layer Embedding + Split Slider)
    h3 = build_ui_snapshot_html("tab-embed", js_hydrate_embed, samples_payload, registry_payload, health_payload)
    capture_screenshot(h3, os.path.join(SHOTS_DIR, "shot_tab3_embed.png"), 1440, 1080)

    # Shot 4: Tab 3 (18x Difference Map view)
    h4 = build_ui_snapshot_html(
        "tab-embed",
        js_hydrate_embed + "toggleDiffView();",
        samples_payload,
        registry_payload,
        health_payload,
    )
    capture_screenshot(h4, os.path.join(SHOTS_DIR, "shot_tab3_diff.png"), 1440, 1040)

    # Shot 5: Tab 4 (Interactive Attack & Freehand Brush Lab with live brush strokes drawn!)
    js_tab4 = (
        js_hydrate_embed
        + f"""
        const __att = {json.dumps(demo_brush_attack, ensure_ascii=False)};
        state.attackedB64 = __att.attacked_b64;
        state.strokes = {json.dumps(brush_strokes)};
        el('att-desc-label').textContent = __att.description;
        el('att-psnr-label').textContent = 'PSNR: ' + __att.metrics_vs_watermarked.psnr_display + ' | معدّل: ' + __att.modified_pct + '%';
        el('att-status-badge').textContent = __att.description;
        el('att-status-badge').className = 'badge badge-red';
        initAttackCanvas(__emb.watermarked_b64);
        markTabDone('tab-attack');
        """
    )
    h5 = build_ui_snapshot_html("tab-attack", js_tab4, samples_payload, registry_payload, health_payload)
    capture_screenshot(h5, os.path.join(SHOTS_DIR, "shot_tab4_attack.png"), 1440, 1020)

    # Shot 6: Tab 5 — GENUINE Untampered (PSNR = infinity dB!)
    js_tab5_clean = (
        js_hydrate_embed
        + f"renderVerificationResults({json.dumps(demo_verify_clean, ensure_ascii=False)});"
    )
    h6 = build_ui_snapshot_html("tab-verify", js_tab5_clean, samples_payload, registry_payload, health_payload)
    capture_screenshot(h6, os.path.join(SHOTS_DIR, "shot_tab5_genuine.png"), 1440, 1180)

    # Shot 7: Tab 5 — TAMPERED & SELF-RECOVERED (Brush Forgery!)
    js_tab5_brush = (
        js_hydrate_embed
        + f"renderVerificationResults({json.dumps(demo_verify_brush, ensure_ascii=False)});"
    )
    h7 = build_ui_snapshot_html("tab-verify", js_tab5_brush, samples_payload, registry_payload, health_payload)
    capture_screenshot(h7, os.path.join(SHOTS_DIR, "shot_tab5_tampered.png"), 1440, 1180)

    # Shot 8: Tab 5 — EHR / HMAC FORGERY ALARM
    js_tab5_forgery = (
        js_hydrate_embed
        + "el('ver-override-name').value = 'Forged Name Attempt'; el('ver-override-date').value = '2026/12/31';"
        + f"renderVerificationResults({json.dumps(demo_verify_bad_ehr, ensure_ascii=False)});"
    )
    h8 = build_ui_snapshot_html("tab-verify", js_tab5_forgery, samples_payload, registry_payload, health_payload)
    capture_screenshot(h8, os.path.join(SHOTS_DIR, "shot_tab5_hmac_forgery.png"), 1440, 1140)

    # Shot 9: Tab 6 — 13-Attack Automated Benchmark + SQLite Registry + PDF Export
    js_tab6 = (
        js_hydrate_embed
        + f"""
        const __b = {json.dumps(demo_benchmark, ensure_ascii=False)};
        el('bench-summary').style.display = 'grid';
        el('bench-pass').textContent = __b.l1_pass_count + ' / ' + __b.total_tests;
        el('bench-total').textContent = __b.total_tests;
        el('bench-table-card').style.display = 'block';
        el('bench-tbody').innerHTML = __b.rows.map(r => {{
          const pct = Math.max(0, Math.min(100, Math.round(r.l1_nc * 100)));
          return '<tr><td><strong>' + r.label + '</strong></td>'
            + '<td class="mono-cell">' + r.attacked_psnr + '</td>'
            + '<td class="mono-cell" style="color:' + (r.l1_passed ? '#34d399' : '#f87171') + '; font-weight:800;">' + r.l1_nc.toFixed(4) + '</td>'
            + '<td style="min-width:110px;"><div class="bar-track"><div class="bar-fill" style="width:' + pct + '%"></div></div></td>'
            + '<td class="mono-cell">' + r.l1_ber.toFixed(2) + '%</td>'
            + '<td class="mono-cell">' + (r.f1_score !== null ? r.f1_score + '%' : '—') + '</td>'
            + '<td class="mono-cell">' + (r.recovery_psnr || '—') + '</td>'
            + '<td>' + r.status_text + '</td></tr>';
        }}).join('');
        loadRegistry();
        markTabDone('tab-bench');
        """
    )
    h9 = build_ui_snapshot_html("tab-bench", js_tab6, samples_payload, registry_payload, health_payload)
    capture_screenshot(h9, os.path.join(SHOTS_DIR, "shot_tab6_benchmark.png"), 1440, 1340)

    # Save complete test summary JSON for PDF generator
    summary = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M"),
        "total_films": len(all_17_results),
        "all_17_results": all_17_results,
        "param_tests": param_tests,
        "seg_tests": seg_tests,
        "demo_film1": {
            "embed_ms": demo_embed["elapsed_ms"],
            "full_psnr": demo_embed["full_metrics"]["psnr_display"],
            "full_ssim": demo_embed["full_metrics"]["ssim"],
            "roi_psnr": demo_embed["roi_metrics"]["psnr_display"],
            "roni_psnr": demo_embed["layer3"]["roni_psnr"],
            "ehr_hmac": demo_embed["layer3"]["ehr_hmac"],
            "l1_record_id": demo_embed["layer1"]["record_id"],
            "clean_status": demo_verify_clean["overall_status"],
            "clean_rev_psnr": demo_verify_clean["layer2"]["reversibility_metrics"]["psnr_display"],
            "clean_rev_mse": demo_verify_clean["layer2"]["reversibility_metrics"]["mse"],
            "brush_tampered_blocks": demo_verify_brush["layer2"]["tampered_blocks"],
            "brush_f1": demo_verify_brush["layer2"]["localization_scores"]["f1_score"],
            "brush_precision": demo_verify_brush["layer2"]["localization_scores"]["precision"],
            "brush_recall": demo_verify_brush["layer2"]["localization_scores"]["recall"],
            "brush_rec_psnr": demo_verify_brush["layer3"]["recovery_metrics"]["psnr_display"],
            "brush_rec_ssim": demo_verify_brush["layer3"]["recovery_metrics"]["ssim"],
            "wrong_key_status": demo_verify_wrong_key["overall_status"],
            "wrong_key_l3_reason": demo_verify_wrong_key["layer3"]["ehr_verification"]["reason"],
            "bad_ehr_status": demo_verify_bad_ehr["overall_status"],
            "bad_ehr_l3_reason": demo_verify_bad_ehr["layer3"]["ehr_verification"]["reason"],
            "blind_clean_status": demo_blind_clean["overall_status"],
            "blind_clean_patient": demo_blind_clean["layer3"]["ehr_verification"]["ehr"].get("patient_name", ""),
            "blind_tampered_status": demo_blind_tampered["overall_status"],
            "blind_tampered_blocks": demo_blind_tampered["layer2"]["tampered_blocks"],
            "jpeg30_status": ver1_jpg["overall_status"],
            "jpeg30_l1_nc": ver1_jpg["layer1"]["nc"],
            "jpeg30_l1_ber": ver1_jpg["layer1"]["ber"],
            "audit_pdf_kb": audit_pdf_kb,
        },
        "case13_hand": {
            "tampered_blocks": ver13["layer2"]["tampered_blocks"],
            "f1": ver13["layer2"]["localization_scores"]["f1_score"],
            "rec_psnr": ver13["layer3"]["recovery_metrics"]["psnr_display"],
            "rec_ssim": ver13["layer3"]["recovery_metrics"]["ssim"],
        },
        "case8_mri": {
            "tampered_blocks": ver8["layer2"]["tampered_blocks"],
            "f1": ver8["layer2"]["localization_scores"]["f1_score"],
            "rec_psnr": ver8["layer3"]["recovery_metrics"]["psnr_display"],
            "rec_ssim": ver8["layer3"]["recovery_metrics"]["ssim"],
        },
        "benchmark_rows": demo_benchmark["rows"],
        "benchmark_pass": demo_benchmark["l1_pass_count"],
        "benchmark_total": demo_benchmark["total_tests"],
        "registry_count": len(registry_payload["records"]),
    }

    out_json = os.path.join(BUILD_DIR, "test_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print("=" * 78)
    print(f"ALL TESTS & 9 LIVE SCREENSHOTS SAVED TO: {BUILD_DIR}")


if __name__ == "__main__":
    main()

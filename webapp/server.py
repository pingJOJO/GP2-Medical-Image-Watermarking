"""
GP2 Secure Medical Image Watermarking — Interactive PACS Web Application Server
===============================================================================
The Hashemite University — Faculty of Engineering — Computer Engineering Dept.
Supervisor: Dr. Samer Khasawneh
"""

import sys
sys.stdout.reconfigure(encoding="utf-8")

import os
import json
import cv2
import numpy as np
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Ensure webapp directory is importable regardless of working directory
WEBAPP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(WEBAPP_DIR)
if WEBAPP_DIR not in sys.path:
    sys.path.insert(0, WEBAPP_DIR)

from core.pipeline import (
    WatermarkingPlatform,
    load_medical_grayscale,
    load_exact_grayscale,
    gray_to_png_bytes,
)
from core.no_emoji_guard import enforce_no_emojis

# Enforce strict project rule on startup: zero emojis allowed in website source files
enforce_no_emojis(WEBAPP_DIR)

PATIENT_FILMS_DIR = os.path.join(PROJECT_ROOT, "10_صور_مرضى_مع_الترويسة_Patient_Films")
PATIENT_EHR_JSON = os.path.join(PATIENT_FILMS_DIR, "patient_records_EHR.json")
REGISTRY_DB_PATH = os.path.join(WEBAPP_DIR, "data", "zero_watermark_registry.db")
STATIC_DIR = os.path.join(WEBAPP_DIR, "static")

app = FastAPI(
    title="GP2 Secure Medical Image Watermarking PACS Platform",
    description="3-Layer Medical Image Watermarking: Zero-Watermarking (DWT+DCT), Reversible Integrity (PEE+HMAC), Chaotic Self-Recovery (Arnold+Logistic).",
    version="2.0.0",
)

os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

platform = WatermarkingPlatform(REGISTRY_DB_PATH)


def _load_patient_catalog() -> list[dict]:
    if not os.path.exists(PATIENT_EHR_JSON):
        return []
    with open(PATIENT_EHR_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def _flatten_sample_ehr(record: dict) -> dict:
    demo = record.get("patient_demographics", {})
    admin = record.get("administrative", {})
    return {
        "patient_id": demo.get("patient_id", ""),
        "patient_name": demo.get("patient_name", ""),
        "sex": demo.get("sex", ""),
        "age": demo.get("age", ""),
        "study_date": demo.get("study_date", ""),
        "study_time": demo.get("study_time", ""),
        "hospital_name": admin.get("hospital_name", ""),
        "modality": admin.get("modality", ""),
        "ordering_physician": admin.get("ordering_physician", ""),
    }


# ── Pydantic Request Models ──────────────────────────────────────────────────

class SegmentRequest(BaseModel):
    session_id: str
    threshold_offset: int = 0
    margin_pct: float = 0.0
    manual_box: Optional[list[int]] = None
    min_component_pct: float = 2.0


class EmbedRequest(BaseModel):
    session_id: str
    ehr: dict
    secret_key: str = "HU_CPE_DrSamer_GP2_SecretKey_2026"
    auth_bits: int = 6
    pee_threshold: int = 7
    arnold_p: int = 3
    arnold_q: int = 5
    chained: bool = False


class AttackRequest(BaseModel):
    session_id: str
    attack_type: str
    params: dict = {}


class VerifyRequest(BaseModel):
    session_id: str
    secret_key: Optional[str] = None
    override_ehr: Optional[dict] = None
    record_id: Optional[str] = None


class BenchmarkRequest(BaseModel):
    session_id: str


class SampleLoadRequest(BaseModel):
    max_side: int = 768


# ── Routes ───────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def serve_home():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if not os.path.exists(index_path):
        return HTMLResponse("<h1>Web UI is initializing...</h1>", status_code=200)
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.get("/api/health")
def api_health():
    records = platform.registry.list_records(limit=100)
    return {
        "status": "online",
        "active_sessions": len(platform.sessions),
        "registered_zero_watermarks": len(records),
        "samples_available": len(_load_patient_catalog()),
    }


@app.get("/api/samples")
def api_samples():
    catalog = _load_patient_catalog()
    out = []
    for rec in catalog:
        num = rec["film_number"]
        demo = rec.get("patient_demographics", {})
        admin = rec.get("administrative", {})
        out.append(
            {
                "film_number": num,
                "filename": rec["filename"],
                "dimensions": rec.get("dimensions", ""),
                "patient_id": demo.get("patient_id", ""),
                "patient_name": demo.get("patient_name", ""),
                "sex": demo.get("sex", ""),
                "age": demo.get("age", ""),
                "study_date": demo.get("study_date", ""),
                "hospital_name": admin.get("hospital_name", ""),
                "modality": admin.get("modality", ""),
                "thumb_url": f"/api/samples/{num}/thumb",
            }
        )
    return {"samples": out}


@app.get("/api/samples/{film_number}/thumb")
def api_sample_thumb(film_number: int):
    catalog = _load_patient_catalog()
    match = next((r for r in catalog if r["film_number"] == film_number), None)
    if not match:
        raise HTTPException(status_code=404, detail="Sample not found")
    fpath = os.path.join(PATIENT_FILMS_DIR, match["filename"])
    if not os.path.exists(fpath):
        raise HTTPException(status_code=404, detail="Image file missing")
    with open(fpath, "rb") as f:
        raw = f.read()
    arr = np.frombuffer(raw, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise HTTPException(status_code=500, detail="Decode error")
    h, w = img.shape
    scale = 260.0 / max(h, w)
    thumb = cv2.resize(img, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", thumb, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
    return Response(content=buf.tobytes(), media_type="image/jpeg")


@app.post("/api/samples/{film_number}/load")
def api_load_sample(film_number: int, req: SampleLoadRequest = SampleLoadRequest()):
    catalog = _load_patient_catalog()
    match = next((r for r in catalog if r["film_number"] == film_number), None)
    if not match:
        raise HTTPException(status_code=404, detail="عينة المريض غير موجودة")
    fpath = os.path.join(PATIENT_FILMS_DIR, match["filename"])
    if not os.path.exists(fpath):
        raise HTTPException(status_code=404, detail="ملف الصورة غير موجود")
    with open(fpath, "rb") as f:
        raw = f.read()
    gray = load_medical_grayscale(raw, max_side=req.max_side)
    ehr = _flatten_sample_ehr(match)
    return platform.create_session(gray, match["filename"], ehr=ehr)


@app.post("/api/upload")
async def api_upload(
    file: UploadFile = File(...),
    max_side: int = Form(768),
):
    try:
        raw = await file.read()
        gray = load_medical_grayscale(raw, max_side=max_side)
        return platform.create_session(gray, file.filename or "uploaded_scan.png")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/segment")
def api_segment(req: SegmentRequest):
    try:
        return platform.update_segmentation(
            session_id=req.session_id,
            threshold_offset=req.threshold_offset,
            margin_pct=req.margin_pct,
            manual_box=req.manual_box,
            min_component_pct=max(0.0, min(15.0, req.min_component_pct)),
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/embed")
def api_embed(req: EmbedRequest):
    try:
        return platform.embed_all_layers(
            session_id=req.session_id,
            ehr=req.ehr,
            secret_key=req.secret_key,
            auth_bits=max(3, min(8, req.auth_bits)),
            pee_threshold=max(3, min(31, req.pee_threshold)),
            arnold_p=max(1, min(15, req.arnold_p)),
            arnold_q=max(1, min(15, req.arnold_q)),
            chained=req.chained,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/attack")
def api_attack(req: AttackRequest):
    try:
        return platform.run_attack(req.session_id, req.attack_type, req.params)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/verify")
def api_verify(req: VerifyRequest):
    try:
        return platform.verify_and_recover(
            session_id=req.session_id,
            secret_key=req.secret_key,
            override_ehr=req.override_ehr,
            record_id=req.record_id,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/verify_upload")
async def api_verify_upload(
    file: UploadFile = File(...),
    secret_key: str = Form("HU_CPE_DrSamer_GP2_SecretKey_2026"),
    session_id: Optional[str] = Form(None),
    override_patient_name: Optional[str] = Form(None),
    override_study_date: Optional[str] = Form(None),
):
    """Allows uploading ANY external PNG/JPG image directly to verify all 3 layers blindly!"""
    try:
        raw = await file.read()
        suspect_gray = load_exact_grayscale(raw)
        override_ehr = {}
        if override_patient_name and override_patient_name.strip():
            override_ehr["patient_name"] = override_patient_name.strip()
        if override_study_date and override_study_date.strip():
            override_ehr["study_date"] = override_study_date.strip()
        return platform.verify_and_recover(
            session_id=session_id if session_id else None,
            suspect_gray=suspect_gray,
            secret_key=secret_key,
            override_ehr=override_ehr if override_ehr else None,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/benchmark")
def api_benchmark(req: BenchmarkRequest):
    try:
        return platform.run_full_benchmark(req.session_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/registry")
def api_registry():
    return {"records": platform.registry.list_records(limit=100)}


@app.get("/api/download/{session_id}/{kind}")
def api_download(session_id: str, kind: str):
    if session_id not in platform.sessions:
        raise HTTPException(status_code=404, detail="الجلسة غير موجودة")
    sess = platform.sessions[session_id]
    img = None
    fname = f"GP2_{kind}_{session_id}.png"
    if kind == "original":
        img = sess["original_gray"]
    elif kind == "watermarked":
        img = sess["watermarked_gray"]
    elif kind == "attacked":
        img = sess["attacked_gray"]
    elif kind == "recovered" and sess.get("last_verify"):
        # Decode from base64 stored in last_verify
        import base64
        b64 = sess["last_verify"]["recovered_b64"].split(",", 1)[1]
        return Response(
            content=base64.b64decode(b64),
            media_type="image/png",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )
    elif kind == "heatmap" and sess.get("last_verify"):
        import base64
        b64 = sess["last_verify"]["heatmap_b64"].split(",", 1)[1]
        return Response(
            content=base64.b64decode(b64),
            media_type="image/png",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )

    if img is None:
        raise HTTPException(status_code=400, detail=f"صورة {kind} غير متوفرة بعد")

    return Response(
        content=gray_to_png_bytes(img),
        media_type="image/png",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@app.get("/api/report/{session_id}")
def api_report_pdf(session_id: str):
    try:
        pdf_bytes = platform.generate_clinical_audit_pdf(session_id)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="GP2_Clinical_Audit_{session_id}.pdf"'
            },
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    print("=" * 72)
    print("GP2 Secure Medical Image Watermarking — PACS Interactive Web Platform")
    print("الجامعة الهاشمية — كلية الهندسة — قسم هندسة الحاسوب")
    print("إشراف: د. سامر خصاونة | No-Emoji Policy: ENFORCED")
    print("URL: http://127.0.0.1:8000")
    print("=" * 72)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")

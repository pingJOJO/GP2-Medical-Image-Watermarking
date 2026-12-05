/* GP2 Secure Medical Image Watermarking — Interactive PACS Frontend Controller */

const state = {
  sessionId: null,
  filename: "",
  imgWidth: 0,
  imgHeight: 0,
  roiBox: null,
  originalB64: null,
  overlayB64: null,
  watermarkedB64: null,
  attackedB64: null,
  diffMode: false,
  // Brush state
  brushMode: "erase",
  brushRadius: 16,
  strokes: [],
  isDrawing: false,
  currentStroke: null,
  attackBaseImg: null,
  // Manual ROI drag state
  roiImg: null,
  roiDragging: false,
  roiStart: null,
  roiCur: null,
};

const el = (id) => document.getElementById(id);

function showLoader(msg = "جاري المعالجة...") {
  el("loader-text").textContent = msg;
  el("loader").classList.add("show");
}
function hideLoader() {
  el("loader").classList.remove("show");
}

let toastTimer = null;
function showToast(msg, type = "info") {
  const t = el("toast");
  t.textContent = msg;
  t.className = "toast show " + type;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 4200);
}

function switchTab(tabId) {
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
  el(tabId).classList.add("active");
  const btn = document.querySelector(`.tab-btn[data-tab="${tabId}"]`);
  if (btn) btn.classList.add("active");

  if (tabId === "tab-attack" && state.watermarkedB64) {
    initAttackCanvas(state.attackedB64 || state.watermarkedB64);
  }
  if (tabId === "tab-bench") {
    loadRegistry();
  }
}

function markTabDone(tabId) {
  const btn = document.querySelector(`.tab-btn[data-tab="${tabId}"]`);
  if (btn) btn.classList.add("done");
}

/* ── Initialization ────────────────────────────────────────────────────── */
window.addEventListener("DOMContentLoaded", () => {
  initDropzone();
  initSliders();
  initSplitSlider();
  initAttackCanvasEvents();
  initRoiManualDrag();
  loadHealth();
  loadSamples();
  loadRegistry();
});

async function loadHealth() {
  try {
    const r = await fetch("/api/health");
    const d = await r.json();
    el("hdr-registry-count").textContent = d.registered_zero_watermarks;
  } catch (_) {}
}

async function loadSamples() {
  try {
    const r = await fetch("/api/samples");
    const d = await r.json();
    const grid = el("samples-grid");
    if (!d.samples || !d.samples.length) {
      grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1;">لم يتم العثور على عينات جاهزة. يمكنك رفع أي صورة من جهازك أعلاه.</div>`;
      return;
    }
    const badge = el("samples-count-badge");
    if (badge) badge.textContent = `${d.samples.length} فيلماً طبياً سريرياً جاهزاً للتجربة`;
    grid.innerHTML = d.samples
      .map(
        (s) => `
      <div class="sample-card" id="sample-${s.film_number}" onclick="selectSample(${s.film_number})">
        <img class="sample-thumb" src="${s.thumb_url}" alt="${s.patient_name}" loading="lazy">
        <div class="sample-info">
          <div class="sample-name">#${s.film_number} ${s.patient_name}</div>
          <div class="sample-meta">${s.modality}</div>
          <div class="sample-meta" style="color:#64748b;">${s.hospital_name.slice(0, 28)}</div>
          <span class="sample-tag">${s.patient_id}</span>
        </div>
      </div>`
      )
      .join("");
  } catch (e) {
    showToast("تعذر تحميل معرض العينات: " + e.message, "error");
  }
}

/* ── Tab 1: Upload & Sample Selection ──────────────────────────────────── */
function initDropzone() {
  const dz = el("dropzone");
  const inp = el("file-input");

  dz.addEventListener("click", () => inp.click());
  dz.addEventListener("dragover", (e) => {
    e.preventDefault();
    dz.classList.add("dragover");
  });
  dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
  dz.addEventListener("drop", (e) => {
    e.preventDefault();
    dz.classList.remove("dragover");
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      uploadUserFile(e.dataTransfer.files[0]);
    }
  });
  inp.addEventListener("change", () => {
    if (inp.files && inp.files[0]) uploadUserFile(inp.files[0]);
    inp.value = "";
  });
}

async function uploadUserFile(file) {
  showLoader("جاري رفع الصورة وتحليل العزل التلقائي (Otsu ROI/RONI)...");
  try {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("max_side", el("upload-max-side").value);
    const res = await fetch("/api/upload", { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "فشل رفع الصورة");
    onSessionLoaded(data);
    showToast(`تم رفع الصورة "${data.filename}" بنجاح (${data.width}×${data.height})`, "success");
    switchTab("tab-segment");
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    hideLoader();
  }
}

async function selectSample(filmNumber) {
  document.querySelectorAll(".sample-card").forEach((c) => c.classList.remove("selected"));
  const card = el(`sample-${filmNumber}`);
  if (card) card.classList.add("selected");

  showLoader(`جاري تحميل فيلم المريض #${filmNumber} مع السجل الطبي EHR...`);
  try {
    const res = await fetch(`/api/samples/${filmNumber}/load`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ max_side: +el("upload-max-side").value }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "فشل تحميل العينة");
    onSessionLoaded(data);
    showToast(`تم تحميل فيلم المريض ${data.ehr.patient_name} بنجاح!`, "success");
    switchTab("tab-segment");
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    hideLoader();
  }
}

function onSessionLoaded(data) {
  state.sessionId = data.session_id;
  state.filename = data.filename;
  state.imgWidth = data.width;
  state.imgHeight = data.height;
  state.originalB64 = data.original_b64;
  state.overlayB64 = data.overlay_b64;
  state.watermarkedB64 = null;
  state.attackedB64 = null;
  state.strokes = [];

  el("hdr-filename").textContent = `${data.filename} (${data.width}×${data.height})`;
  markTabDone("tab-upload");

  // Populate Tab 2 (Segmentation)
  el("seg-empty").style.display = "none";
  el("seg-workspace").style.display = "block";
  el("seg-orig-img").src = data.original_b64;
  el("seg-dims").textContent = `${data.width} × ${data.height} px`;
  el("sl-thresh").value = 0;
  el("val-thresh").textContent = "0";
  el("sl-margin").value = 0;
  el("val-margin").textContent = "0%";
  el("sl-mincomp").value = 2;
  el("val-mincomp").textContent = "2.0%";
  renderSegmentationStats(data.segmentation, data.overlay_b64);

  // Populate Tab 3 (EHR Form)
  el("emb-empty").style.display = "none";
  el("emb-workspace").style.display = "block";
  el("emb-result-placeholder").style.display = "block";
  el("emb-results").style.display = "none";
  const ehr = data.ehr || {};
  el("ehr-name").value = ehr.patient_name || "";
  el("ehr-id").value = ehr.patient_id || "";
  el("ehr-sex").value = ehr.sex || "";
  el("ehr-age").value = ehr.age || "";
  el("ehr-date").value = ehr.study_date || "";
  el("ehr-time").value = ehr.study_time || "";
  el("ehr-hospital").value = ehr.hospital_name || "";
  el("ehr-modality").value = ehr.modality || "";
  el("ehr-physician").value = ehr.ordering_physician || "";

  // Reset downstream tabs
  el("att-empty").style.display = "block";
  el("att-workspace").style.display = "none";
  el("ver-results").style.display = "none";
  el("bench-table-card").style.display = "none";
  el("bench-summary").style.display = "none";
}

/* ── Tab 2: ROI / RONI Segmentation ────────────────────────────────────── */
function initSliders() {
  el("sl-thresh").addEventListener("input", (e) => (el("val-thresh").textContent = e.target.value));
  el("sl-margin").addEventListener("input", (e) => (el("val-margin").textContent = e.target.value + "%"));
  el("sl-mincomp").addEventListener("input", (e) => (el("val-mincomp").textContent = (+e.target.value).toFixed(1) + "%"));
  el("sl-jpeg").addEventListener("input", (e) => (el("val-jpeg").textContent = e.target.value));
  el("sl-gnoise").addEventListener("input", (e) => (el("val-gnoise").textContent = e.target.value));
  el("sl-sp").addEventListener("input", (e) => (el("val-sp").textContent = e.target.value));
  el("sl-crop").addEventListener("input", (e) => (el("val-crop").textContent = e.target.value + "%"));
  el("sl-brush").addEventListener("input", (e) => {
    state.brushRadius = +e.target.value;
    el("val-brush").textContent = e.target.value + "px";
  });
}

function renderSegmentationStats(seg, overlayB64) {
  state.roiBox = seg.box;
  state.overlayB64 = overlayB64;
  el("seg-roi-pct").textContent = seg.roi_pct + "%";
  el("seg-roni-pct").textContent = seg.roni_pct + "%";
  el("seg-blocks").textContent = seg.total_roi_blocks.toLocaleString();
  const filt = seg.filtered_noise_components ?? 0;
  el("seg-otsu").textContent = `${seg.effective_threshold} | مستبعد: ${filt}`;
  const isMask = seg.mode !== "manual_box";
  el("seg-mode-badge").textContent = isMask ? "Block-Mask 4×4" : "Manual Box";
  el("seg-box-label").textContent = isMask
    ? `قناع كتل 4×4: ${seg.kept_components} عضو | قناع مضغوط ${seg.mask_compressed_bytes} B`
    : `مستطيل يدوي: [${seg.box[0]}, ${seg.box[1]}] → [${seg.box[2]}, ${seg.box[3]}]`;

  // Update Live RONI Capacity Check Gauge
  const cap = seg.capacity;
  if (cap) {
    el("seg-cap-req").textContent = `${cap.required_kb} KB`;
    el("seg-cap-avail").textContent = `${cap.available_1bit_kb} KB`;
    el("seg-cap-msg").textContent = cap.status_ar;
    const pct = Math.min(100, Math.max(4, cap.utilization_1bit_pct));
    el("seg-cap-bar").style.width = pct + "%";
    if (cap.status === "OPTIMAL") {
      el("seg-cap-badge").textContent = `1-bit LSB (${cap.utilization_1bit_pct}%)`;
      el("seg-cap-badge").className = "badge badge-green";
      el("seg-cap-bar").style.background = "linear-gradient(90deg, #0284c7, #10b981)";
      el("seg-cap-msg").style.color = "#6ee7b7";
    } else if (cap.status === "AUTO_2BIT" || cap.status === "AUTO_3BIT") {
      el("seg-cap-badge").textContent = `تلقائي ${cap.recommended_lsb}-bit LSB`;
      el("seg-cap-badge").className = "badge badge-amber";
      el("seg-cap-bar").style.background = "linear-gradient(90deg, #d97706, #f59e0b)";
      el("seg-cap-msg").style.color = "#fde68a";
    } else {
      el("seg-cap-badge").textContent = `سعة ضيقة (${cap.recommended_lsb}-bit)`;
      el("seg-cap-badge").className = "badge badge-red";
      el("seg-cap-bar").style.background = "linear-gradient(90deg, #dc2626, #ef4444)";
      el("seg-cap-msg").style.color = "#fca5a5";
    }
  }

  drawRoiCanvas(overlayB64);
  markTabDone("tab-segment");
}

function drawRoiCanvas(b64, tempRect = null) {
  const canvas = el("roi-draw-canvas");
  const ctx = canvas.getContext("2d");
  const img = new Image();
  img.onload = () => {
    state.roiImg = img;
    canvas.width = img.width;
    canvas.height = img.height;
    ctx.drawImage(img, 0, 0);
    if (tempRect) {
      ctx.strokeStyle = "#f59e0b";
      ctx.lineWidth = 3;
      ctx.setLineDash([8, 5]);
      ctx.strokeRect(tempRect.x, tempRect.y, tempRect.w, tempRect.h);
      ctx.setLineDash([]);
    }
  };
  img.src = b64;
}

function initRoiManualDrag() {
  const canvas = el("roi-draw-canvas");
  const getCoords = (e) => {
    const rect = canvas.getBoundingClientRect();
    return {
      x: Math.round(((e.clientX - rect.left) * canvas.width) / rect.width),
      y: Math.round(((e.clientY - rect.top) * canvas.height) / rect.height),
    };
  };

  canvas.addEventListener("mousedown", (e) => {
    if (!state.sessionId) return;
    state.roiDragging = true;
    state.roiStart = getCoords(e);
    state.roiCur = state.roiStart;
  });

  canvas.addEventListener("mousemove", (e) => {
    if (!state.roiDragging || !state.roiImg) return;
    state.roiCur = getCoords(e);
    const ctx = canvas.getContext("2d");
    ctx.drawImage(state.roiImg, 0, 0);
    const rx = Math.min(state.roiStart.x, state.roiCur.x);
    const ry = Math.min(state.roiStart.y, state.roiCur.y);
    const rw = Math.abs(state.roiCur.x - state.roiStart.x);
    const rh = Math.abs(state.roiCur.y - state.roiStart.y);
    ctx.strokeStyle = "#f59e0b";
    ctx.lineWidth = 3;
    ctx.setLineDash([8, 5]);
    ctx.strokeRect(rx, ry, rw, rh);
    ctx.setLineDash([]);
  });

  window.addEventListener("mouseup", async () => {
    if (!state.roiDragging) return;
    state.roiDragging = false;
    const x1 = Math.min(state.roiStart.x, state.roiCur.x);
    const y1 = Math.min(state.roiStart.y, state.roiCur.y);
    const x2 = Math.max(state.roiStart.x, state.roiCur.x);
    const y2 = Math.max(state.roiStart.y, state.roiCur.y);
    if (x2 - x1 >= 32 && y2 - y1 >= 32) {
      await applySegmentation([x1, y1, x2, y2]);
    } else if (state.overlayB64) {
      drawRoiCanvas(state.overlayB64);
    }
  });
}

async function applySegmentation(manualBox = null) {
  if (!state.sessionId) return;
  showLoader("جاري تحديث عزل ROI / RONI...");
  try {
    const res = await fetch("/api/segment", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        threshold_offset: +el("sl-thresh").value,
        margin_pct: +el("sl-margin").value,
        manual_box: manualBox,
        min_component_pct: +el("sl-mincomp").value,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "خطأ في التجزئة");
    renderSegmentationStats(data.segmentation, data.overlay_b64);
    showToast("تم تحديث حدود ROI / RONI بنجاح", "success");
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    hideLoader();
  }
}

function resetSegmentation() {
  el("sl-thresh").value = 0;
  el("val-thresh").textContent = "0";
  el("sl-margin").value = 0;
  el("val-margin").textContent = "0%";
  el("sl-mincomp").value = 2;
  el("val-mincomp").textContent = "2.0%";
  applySegmentation(null);
}

/* ── Tab 3: 3-Layer Embedding ──────────────────────────────────────────── */
async function runEmbedding() {
  if (!state.sessionId) return;
  const ehr = {
    patient_name: el("ehr-name").value.trim(),
    patient_id: el("ehr-id").value.trim(),
    sex: el("ehr-sex").value.trim(),
    age: el("ehr-age").value.trim(),
    study_date: el("ehr-date").value.trim(),
    study_time: el("ehr-time").value.trim(),
    hospital_name: el("ehr-hospital").value.trim(),
    modality: el("ehr-modality").value.trim(),
    ordering_physician: el("ehr-physician").value.trim(),
  };
  const secretKey = el("cfg-secret-key").value.trim() || "HU_CPE_DrSamer_GP2_SecretKey_2026";
  el("ver-secret-key").value = secretKey;

  showLoader("جاري تنفيذ التضمين ثلاثي الطبقات (DWT+DCT | PEE+HMAC | Arnold+Logistic)...");
  try {
    const res = await fetch("/api/embed", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        ehr,
        secret_key: secretKey,
        auth_bits: +el("cfg-auth-bits").value,
        pee_threshold: +el("cfg-pee-t").value,
        arnold_p: +el("cfg-arnold-p").value,
        arnold_q: +el("cfg-arnold-q").value,
        chained: el("cfg-chained").checked,
      }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || "فشل التضمين");

    state.watermarkedB64 = d.watermarked_b64;
    state.attackedB64 = d.watermarked_b64;
    state.strokes = [];

    el("emb-result-placeholder").style.display = "none";
    el("emb-results").style.display = "block";

    el("res-full-psnr").textContent = d.full_metrics.psnr_display;
    el("res-full-ssim").textContent = d.full_metrics.ssim.toFixed(5);
    el("res-roi-psnr").textContent = d.roi_metrics.psnr_display;
    el("res-time").textContent = `${d.elapsed_ms} ms`;

    el("l1-rec-id").textContent = d.layer1.record_id;
    el("l1-mk").textContent = d.layer1.master_key_preview;
    el("l2-blocks").textContent = `${d.layer2.total_blocks.toLocaleString()} (${d.layer2.blocks_x}×${d.layer2.blocks_y})`;
    el("l2-bits").textContent = `${d.layer2.total_auth_bits_embedded.toLocaleString()} بت`;
    el("l2-ovf").textContent = `${d.layer2.overflow_count} px`;
    el("l3-lsb").textContent = `${d.layer3.lsb_depth_used}-bit`;
    el("l3-psnr").textContent = `${d.layer3.roni_psnr} dB`;
    el("l3-hmac").textContent = d.layer3.ehr_hmac.slice(0, 20) + "...";

    el("split-before").src = d.original_b64;
    el("split-after").src = d.watermarked_b64;
    el("emb-diff-img").src = d.diff_map_b64;
    el("btn-dl-watermarked").href = `/api/download/${state.sessionId}/watermarked`;

    state.diffMode = false;
    el("split-container").style.display = "block";
    el("diff-container").style.display = "none";
    el("btn-toggle-diff").textContent = "عرض خريطة الفروقات ×18";

    // Sync split image width once loaded
    el("split-after").onload = () => updateSplitPos(50);

    // Unlock Attack Lab
    el("att-empty").style.display = "none";
    el("att-workspace").style.display = "block";
    el("att-status-badge").textContent = "صورة موسومة سليمة";
    el("att-status-badge").className = "badge badge-green";

    markTabDone("tab-embed");
    loadHealth();
    showToast(`تم تضمين الطبقات الثلاث بنجاح في ${d.elapsed_ms}ms! PSNR = ${d.full_metrics.psnr_display}`, "success");
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    hideLoader();
  }
}

function toggleDiffView() {
  state.diffMode = !state.diffMode;
  el("split-container").style.display = state.diffMode ? "none" : "block";
  el("diff-container").style.display = state.diffMode ? "block" : "none";
  el("btn-toggle-diff").textContent = state.diffMode ? "العودة للمقارنة المنزلقة" : "عرض خريطة الفروقات ×18";
}

function initSplitSlider() {
  const wrap = el("split-wrap");
  const handle = el("split-handle");
  let dragging = false;

  const move = (clientX) => {
    const rect = wrap.getBoundingClientRect();
    const pct = Math.max(0, Math.min(100, ((clientX - rect.left) / rect.width) * 100));
    updateSplitPos(pct);
  };

  handle.addEventListener("mousedown", (e) => {
    dragging = true;
    e.preventDefault();
  });
  wrap.addEventListener("mousedown", (e) => {
    dragging = true;
    move(e.clientX);
  });
  window.addEventListener("mousemove", (e) => {
    if (dragging) move(e.clientX);
  });
  window.addEventListener("mouseup", () => (dragging = false));
}

function updateSplitPos(pct) {
  const afterImg = el("split-after");
  const beforeImg = el("split-before");
  if (afterImg.clientWidth > 0) {
    beforeImg.style.width = afterImg.clientWidth + "px";
    beforeImg.style.height = afterImg.clientHeight + "px";
  }
  el("split-overlay").style.width = pct + "%";
  el("split-handle").style.left = pct + "%";
}

/* ── Tab 4: Interactive Attack & Freehand Brush Lab ────────────────────── */
function setBrushMode(mode) {
  state.brushMode = mode;
  document.querySelectorAll(".mode-chip").forEach((c) => {
    c.classList.toggle("active", c.dataset.mode === mode);
  });
}

function initAttackCanvas(b64) {
  const canvas = el("attack-canvas");
  const ctx = canvas.getContext("2d");
  const img = new Image();
  img.onload = () => {
    state.attackBaseImg = img;
    canvas.width = img.width;
    canvas.height = img.height;
    redrawAttackCanvas();
  };
  img.src = b64;
}

function redrawAttackCanvas() {
  const canvas = el("attack-canvas");
  const ctx = canvas.getContext("2d");
  if (!state.attackBaseImg) return;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(state.attackBaseImg, 0, 0);

  // Subtle dashed ROI guide so user knows where the anatomical ROI boundary is
  if (state.roiBox) {
    const [x1, y1, x2, y2] = state.roiBox;
    ctx.save();
    ctx.strokeStyle = "rgba(56, 189, 248, 0.55)";
    ctx.lineWidth = 1.5;
    ctx.setLineDash([6, 4]);
    ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
    ctx.restore();
  }

  // Draw pending freehand strokes preview
  for (const st of state.strokes) {
    if (!st.points.length) continue;
    ctx.save();
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.lineWidth = st.radius * 2;
    if (st.mode === "erase") {
      ctx.strokeStyle = "rgba(15, 15, 15, 0.92)";
      ctx.fillStyle = "rgba(15, 15, 15, 0.92)";
    } else if (st.mode === "add") {
      ctx.strokeStyle = "rgba(240, 240, 240, 0.92)";
      ctx.fillStyle = "rgba(240, 240, 240, 0.92)";
    } else {
      ctx.strokeStyle = "rgba(160, 180, 210, 0.55)";
      ctx.fillStyle = "rgba(160, 180, 210, 0.55)";
    }
    ctx.beginPath();
    ctx.moveTo(st.points[0][0], st.points[0][1]);
    for (let i = 1; i < st.points.length; i++) {
      ctx.lineTo(st.points[i][0], st.points[i][1]);
    }
    ctx.stroke();
    if (st.points.length === 1) {
      ctx.beginPath();
      ctx.arc(st.points[0][0], st.points[0][1], st.radius, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
}

function initAttackCanvasEvents() {
  const canvas = el("attack-canvas");
  const getPt = (e) => {
    const rect = canvas.getBoundingClientRect();
    return [
      Math.round(((e.clientX - rect.left) * canvas.width) / rect.width),
      Math.round(((e.clientY - rect.top) * canvas.height) / rect.height),
    ];
  };

  canvas.addEventListener("mousedown", (e) => {
    if (!state.watermarkedB64) return;
    state.isDrawing = true;
    state.currentStroke = {
      mode: state.brushMode,
      radius: state.brushRadius,
      points: [getPt(e)],
    };
    state.strokes.push(state.currentStroke);
    redrawAttackCanvas();
  });

  canvas.addEventListener("mousemove", (e) => {
    if (!state.isDrawing || !state.currentStroke) return;
    state.currentStroke.points.push(getPt(e));
    redrawAttackCanvas();
  });

  window.addEventListener("mouseup", () => {
    state.isDrawing = false;
    state.currentStroke = null;
  });
}

function undoStroke() {
  state.strokes.pop();
  redrawAttackCanvas();
}

function clearBrush() {
  state.strokes = [];
  redrawAttackCanvas();
}

async function resetAttack() {
  if (!state.sessionId) return;
  state.strokes = [];
  await triggerPresetAttack("none", {});
  el("att-status-badge").textContent = "صورة موسومة سليمة";
  el("att-status-badge").className = "badge badge-green";
}

async function triggerPresetAttack(attackType, params) {
  if (!state.sessionId) return;
  showLoader("جاري تطبيق محاكاة الهجوم...");
  try {
    const res = await fetch("/api/attack", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        attack_type: attackType,
        params,
      }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || "فشل تطبيق الهجوم");

    state.attackedB64 = d.attacked_b64;
    state.strokes = [];
    initAttackCanvas(d.attacked_b64);
    el("att-desc-label").textContent = d.description;
    el("att-psnr-label").textContent = `PSNR: ${d.metrics_vs_watermarked.psnr_display} | معدّل: ${d.modified_pct}%`;
    el("att-status-badge").textContent = attackType === "none" ? "صورة موسومة سليمة" : d.description;
    el("att-status-badge").className = attackType === "none" ? "badge badge-green" : "badge badge-red";
    markTabDone("tab-attack");
    showToast(d.description, attackType === "none" ? "success" : "info");
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    hideLoader();
  }
}

async function applyBrushAndVerify(goToVerify) {
  if (state.strokes.length > 0) {
    await triggerPresetAttack("brush", { strokes: state.strokes });
  }
  if (goToVerify) {
    switchTab("tab-verify");
    await runVerification();
  }
}

/* ── Tab 5: Forensic Verification & Self-Recovery ──────────────────────── */
async function runVerification() {
  if (!state.sessionId) {
    showToast("يرجى تحميل صورة وتضمينها أولاً، أو استخدم زر رفع صورة خارجية!", "error");
    return;
  }
  await executeVerifyRequest({
    session_id: state.sessionId,
    secret_key: el("ver-secret-key").value.trim() || null,
  });
}

async function runVerificationWithOverrides() {
  if (!state.sessionId) {
    showToast("يرجى تحميل صورة وتضمينها أولاً!", "error");
    return;
  }
  const overrideEhr = {};
  if (el("ver-override-name").value.trim()) overrideEhr.patient_name = el("ver-override-name").value.trim();
  if (el("ver-override-date").value.trim()) overrideEhr.study_date = el("ver-override-date").value.trim();

  await executeVerifyRequest({
    session_id: state.sessionId,
    secret_key: el("ver-secret-key").value.trim() || null,
    override_ehr: Object.keys(overrideEhr).length ? overrideEhr : null,
  });
}

async function executeVerifyRequest(payload) {
  showLoader("جاري تشغيل الفحص الجنائي ثلاثي الطبقات والاسترجاع الذاتي...");
  try {
    const res = await fetch("/api/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || "فشل الفحص");
    renderVerificationResults(d);
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    hideLoader();
  }
}

async function runExternalUploadVerify() {
  const inp = el("verify-file-input");
  if (!inp.files || !inp.files[0]) {
    showToast("يرجى اختيار ملف صورة خارجي أولاً!", "error");
    return;
  }
  showLoader("جاري فحص الصورة الخارجية بشكل أعمى عبر الطبقات الثلاث...");
  try {
    const fd = new FormData();
    fd.append("file", inp.files[0]);
    fd.append("secret_key", el("ver-secret-key").value.trim() || "HU_CPE_DrSamer_GP2_SecretKey_2026");
    if (state.sessionId) fd.append("session_id", state.sessionId);
    if (el("ver-override-name").value.trim()) fd.append("override_patient_name", el("ver-override-name").value.trim());
    if (el("ver-override-date").value.trim()) fd.append("override_study_date", el("ver-override-date").value.trim());

    const res = await fetch("/api/verify_upload", { method: "POST", body: fd });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || "فشل فحص الصورة الخارجية");
    renderVerificationResults(d);
    showToast("تم فحص الصورة الخارجية بنجاح!", "success");
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    hideLoader();
  }
}

function renderVerificationResults(d) {
  el("ver-results").style.display = "block";
  markTabDone("tab-verify");

  // Overall Verdict Banner
  const banner = el("ver-banner");
  banner.className = "verdict-banner";
  if (d.overall_status === "GENUINE") banner.classList.add("verdict-genuine");
  else if (d.overall_status === "SIGNAL_ATTACKED_OWNERSHIP_VERIFIED") banner.classList.add("verdict-warn");
  else banner.classList.add("verdict-tampered");

  el("ver-banner-text").textContent = d.overall_title;
  el("ver-elapsed").textContent = `${d.elapsed_ms} ms`;

  // Images
  el("ver-img-suspect").src = d.suspect_b64;
  el("ver-img-heatmap").src = d.heatmap_b64;
  el("ver-img-recovered").src = d.recovered_b64;
  if (state.sessionId) {
    el("btn-dl-heatmap").href = `/api/download/${state.sessionId}/heatmap`;
    el("btn-dl-recovered").href = `/api/download/${state.sessionId}/recovered`;
  }

  // Layer 1
  const l1 = d.layer1;
  el("ver-l1-nc").textContent = (l1.nc ?? 0).toFixed(4);
  el("ver-l1-ber").textContent = `${(l1.ber ?? 0).toFixed(2)}%`;
  el("ver-l1-badge").textContent = l1.matched ? "PASSED" : l1.status;
  el("ver-l1-badge").className = "badge " + (l1.matched ? "badge-green" : "badge-red");
  el("ver-l1-details").innerHTML = `
    <div><strong>النتيجة:</strong> ${l1.message || ""}</div>
    ${l1.record_id ? `<div><strong>معرّف السجل:</strong> <span class="mono-cell">${l1.record_id}</span></div>` : ""}
    ${l1.patient_name ? `<div><strong>المالك المسجّل:</strong> ${l1.patient_name} (${l1.patient_id})</div>` : ""}
    ${l1.hospital_name ? `<div><strong>المستشفى:</strong> ${l1.hospital_name}</div>` : ""}
  `;

  // Layer 2
  const l2 = d.layer2;
  el("ver-l2-blocks").textContent = l2.ran ? `${l2.tampered_blocks} / ${l2.total_roi_blocks}` : "غير متاح";
  const revM = l2.reversibility_metrics;
  el("ver-l2-rev-psnr").textContent = revM ? revM.psnr_display : (l2.is_authentic ? "∞ dB (100%)" : "—");
  el("ver-l2-badge").textContent = !l2.ran ? "UNREADABLE" : l2.is_authentic ? "100% GENUINE" : `TAMPERED (${l2.tamper_pct}%)`;
  el("ver-l2-badge").className = "badge " + (l2.is_authentic ? "badge-green" : "badge-red");

  const loc = l2.localization_scores;
  el("ver-l2-details").innerHTML = `
    <div><strong>نسبة التلاعب في ROI:</strong> ${l2.tamper_pct}%</div>
    ${revM ? `<div><strong>خطأ الاسترجاع العكسي (MSE):</strong> <span class="mono-cell">${revM.mse}</span> | <strong>SSIM:</strong> <span class="mono-cell">${revM.ssim}</span></div>` : ""}
    ${loc ? `<div style="margin-top:6px; padding:6px 8px; background:rgba(56,189,248,0.1); border-radius:6px; color:#e2e8f0;">
      <strong>دقة تحديد مكان التزوير (Localization):</strong><br>
      Precision: <strong>${loc.precision}%</strong> | Recall: <strong>${loc.recall}%</strong> | F1-Score: <strong style="color:#34d399;">${loc.f1_score}%</strong>
    </div>` : ""}
  `;

  // Layer 3
  const l3 = d.layer3;
  const ehrV = l3.ehr_verification || {};
  const recM = l3.recovery_metrics;
  el("ver-l3-rec-psnr").textContent = recM ? recM.psnr_display : (l3.self_recovery_available ? "متاح" : "—");
  el("ver-l3-rec-ssim").textContent = recM ? recM.ssim.toFixed(4) : "—";
  el("ver-l3-badge").textContent = ehrV.valid ? "HMAC VERIFIED" : "HMAC FAILED";
  el("ver-l3-badge").className = "badge " + (ehrV.valid ? "badge-green" : "badge-red");

  const e = ehrV.ehr || {};
  el("ver-l3-ehr-box").innerHTML = `
    <div style="margin-bottom:6px; color:${ehrV.valid ? "#6ee7b7" : "#fca5a5"}; font-weight:700;">${ehrV.reason || ""}</div>
    ${e.patient_name ? `
      <div><strong>المريض:</strong> ${e.patient_name} (<span class="mono-cell">${e.patient_id || ""}</span>)</div>
      <div><strong>التاريخ:</strong> <span class="mono-cell">${e.study_date || ""} ${e.study_time || ""}</span></div>
      <div><strong>المستشفى:</strong> ${e.hospital_name || ""}</div>
      <div><strong>HMAC المستخرج:</strong> <span class="mono-cell">${(ehrV.extracted_hmac || "").slice(0, 24)}...</span></div>
    ` : ""}
  `;
}

/* ── Tab 6: Automated Benchmark, Registry & PDF Export ─────────────────── */
async function runBenchmarkSuite() {
  if (!state.sessionId || !state.watermarkedB64) {
    showToast("يرجى تحميل صورة وتضمين العلامة المائية أولاً (التبويب 3)!", "error");
    return;
  }
  showLoader("جاري تشغيل 13 اختبار هجوم معياري وحساب المقاييس...");
  try {
    const res = await fetch("/api/benchmark", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: state.sessionId }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || "فشل الاختبار الشامل");

    el("bench-summary").style.display = "grid";
    el("bench-pass").textContent = `${d.l1_pass_count} / ${d.total_tests}`;
    el("bench-total").textContent = d.total_tests;
    el("bench-table-card").style.display = "block";

    el("bench-tbody").innerHTML = d.rows
      .map((r) => {
        const pct = Math.max(0, Math.min(100, Math.round(r.l1_nc * 100)));
        return `
        <tr>
          <td><strong>${r.label}</strong></td>
          <td class="mono-cell">${r.attacked_psnr}</td>
          <td class="mono-cell" style="color:${r.l1_passed ? "#34d399" : "#f87171"}; font-weight:800;">${r.l1_nc.toFixed(4)}</td>
          <td style="min-width:110px;"><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div></td>
          <td class="mono-cell">${r.l1_ber.toFixed(2)}%</td>
          <td class="mono-cell">${r.f1_score !== null ? r.f1_score + "%" : "—"}</td>
          <td class="mono-cell">${r.recovery_psnr || "—"}</td>
          <td>${r.status_text}</td>
        </tr>`;
      })
      .join("");

    markTabDone("tab-bench");
    showToast(`اكتمل الاختبار الشامل: نجاح الطبقة الأولى في ${d.l1_pass_count}/${d.total_tests} هجوم!`, "success");
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    hideLoader();
  }
}

async function loadRegistry() {
  try {
    const r = await fetch("/api/registry");
    const d = await r.json();
    el("hdr-registry-count").textContent = d.records.length;
    const tb = el("registry-tbody");
    if (!d.records.length) {
      tb.innerHTML = `<tr><td colspan="7" style="text-align:center; color:var(--text-muted);">لا توجد سجلات بعد — قم بتضمين علامة مائية لتسجيل أول مفتاح صفري.</td></tr>`;
      return;
    }
    tb.innerHTML = d.records
      .map(
        (rec) => `
      <tr>
        <td class="mono-cell" style="color:var(--cyan);">${rec.record_id}</td>
        <td><strong>${rec.patient_name}</strong></td>
        <td class="mono-cell">${rec.patient_id}</td>
        <td>${rec.hospital_name}</td>
        <td class="mono-cell">${rec.study_date}</td>
        <td class="mono-cell" style="color:var(--purple);">${rec.ehr_hmac.slice(0, 18)}...</td>
        <td class="mono-cell">${rec.created_at}</td>
      </tr>`
      )
      .join("");
  } catch (_) {}
}

function downloadAuditPDF() {
  if (!state.sessionId || !state.watermarkedB64) {
    showToast("يرجى تضمين العلامة المائية أولاً قبل تصدير التقرير!", "error");
    return;
  }
  showToast("جاري توليد ملف PDF السريري...", "info");
  window.open(`/api/report/${state.sessionId}`, "_blank");
}

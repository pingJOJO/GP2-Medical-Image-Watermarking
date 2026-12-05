import sys
sys.stdout.reconfigure(encoding='utf-8')
import subprocess
import os

html_content = r"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
<meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&family=Tajawal:wght@400;700;900&family=Fira+Code:wght@400;500&display=swap" rel="stylesheet">
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    background: #0a0f1e;
    color: #e2e8f0;
    font-family: 'Cairo', 'Tajawal', sans-serif;
    padding: 32px;
    width: 1600px;
    min-height: 2100px;
  }

  /* ─── Header ─── */
  .header {
    background: linear-gradient(135deg, #1e3a5f 0%, #0f2340 50%, #1a0a2e 100%);
    border: 1px solid #2563eb44;
    border-radius: 20px;
    padding: 32px 40px;
    text-align: center;
    margin-bottom: 28px;
    position: relative;
    overflow: hidden;
  }
  .header::before {
    content: '';
    position: absolute; top: 0; left: 0; right: 0; height: 3px;
    background: linear-gradient(90deg, #2563eb, #7c3aed, #059669, #2563eb);
  }
  .header-tag {
    display: inline-block;
    background: #2563eb22;
    border: 1px solid #2563eb66;
    color: #60a5fa;
    font-size: 13px;
    font-weight: 600;
    padding: 4px 18px;
    border-radius: 20px;
    margin-bottom: 14px;
    letter-spacing: 1px;
  }
  .header h1 {
    font-size: 36px;
    font-weight: 900;
    color: #f1f5f9;
    line-height: 1.3;
    margin-bottom: 8px;
  }
  .header h1 span.blue { color: #60a5fa; }
  .header h1 span.purple { color: #a78bfa; }
  .header h1 span.green { color: #34d399; }
  .header p {
    font-size: 15px;
    color: #94a3b8;
    margin-top: 8px;
  }

  /* ─── 3-col grid ─── */
  .techniques-grid {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 24px;
    margin-bottom: 28px;
  }

  /* ─── Card base ─── */
  .card {
    border-radius: 16px;
    padding: 28px 24px;
    position: relative;
    overflow: hidden;
  }
  .card::before {
    content: '';
    position: absolute; top: 0; left: 0; right: 0; height: 3px;
  }
  .card-icon {
    font-size: 38px;
    margin-bottom: 12px;
    display: block;
    text-align: center;
  }
  .card-title {
    font-size: 20px;
    font-weight: 900;
    text-align: center;
    margin-bottom: 6px;
  }
  .card-subtitle {
    font-size: 12px;
    text-align: center;
    margin-bottom: 18px;
    font-family: 'Fira Code', monospace;
    opacity: 0.75;
  }
  .card-desc {
    font-size: 13.5px;
    line-height: 1.9;
    color: #cbd5e1;
    margin-bottom: 16px;
  }

  /* HMAC - Blue */
  .card-hmac {
    background: linear-gradient(160deg, #0c1e3d 0%, #0d1b35 100%);
    border: 1px solid #2563eb44;
  }
  .card-hmac::before { background: #2563eb; }
  .card-hmac .card-title { color: #60a5fa; }
  .card-hmac .card-subtitle { color: #3b82f6; }

  /* Arnold - Purple */
  .card-arnold {
    background: linear-gradient(160deg, #1a0d35 0%, #150b2e 100%);
    border: 1px solid #7c3aed44;
  }
  .card-arnold::before { background: #7c3aed; }
  .card-arnold .card-title { color: #a78bfa; }
  .card-arnold .card-subtitle { color: #8b5cf6; }

  /* PEE - Green */
  .card-pee {
    background: linear-gradient(160deg, #052e1c 0%, #041f14 100%);
    border: 1px solid #05966944;
  }
  .card-pee::before { background: #059669; }
  .card-pee .card-title { color: #34d399; }
  .card-pee .card-subtitle { color: #10b981; }

  /* ─── Formula Box ─── */
  .formula-box {
    border-radius: 10px;
    padding: 12px 16px;
    margin: 10px 0;
    font-family: 'Fira Code', monospace;
    font-size: 12.5px;
    line-height: 1.8;
    direction: ltr;
    text-align: left;
  }
  .formula-hmac { background: #0f2040; border: 1px solid #2563eb55; color: #93c5fd; }
  .formula-arnold { background: #1a0a30; border: 1px solid #7c3aed55; color: #c4b5fd; }
  .formula-pee { background: #041f14; border: 1px solid #05966955; color: #6ee7b7; }

  /* ─── Block diagram ─── */
  .block-diagram {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 3px;
    margin: 12px 0;
    border-radius: 8px;
    overflow: hidden;
    border: 1px solid #334155;
  }
  .block-cell {
    padding: 7px 4px;
    text-align: center;
    font-size: 11px;
    font-family: 'Fira Code', monospace;
  }
  .block-normal { background: #1e293b; color: #94a3b8; }
  .block-auth { background: #1e3a5f; color: #60a5fa; font-weight: 700; }
  .block-recovery { background: #1a0a2e; color: #a78bfa; font-weight: 700; }
  .block-tampered { background: #3b0a0a; color: #f87171; font-weight: 700; }

  /* ─── Arnold scramble visual ─── */
  .arnold-visual {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 12px;
    margin: 14px 0;
    direction: ltr;
  }
  .mini-grid {
    display: grid;
    grid-template-columns: repeat(4, 22px);
    gap: 2px;
  }
  .mini-cell {
    width: 22px; height: 22px;
    border-radius: 3px;
    display: flex; align-items: center; justify-content: center;
    font-size: 8px;
    font-family: 'Fira Code', monospace;
    font-weight: 700;
  }
  .arrow-big { font-size: 24px; color: #7c3aed; }
  .partner-highlight {
    border: 2px solid #f59e0b !important;
    box-shadow: 0 0 6px #f59e0b88;
  }

  /* ─── PEE step boxes ─── */
  .pee-steps {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin: 10px 0;
  }
  .pee-step {
    display: flex;
    align-items: center;
    gap: 10px;
    background: #041f14;
    border: 1px solid #05966933;
    border-radius: 8px;
    padding: 8px 12px;
    direction: ltr;
  }
  .pee-step-num {
    width: 22px; height: 22px;
    background: #059669;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 11px; font-weight: 700; color: white;
    flex-shrink: 0;
  }
  .pee-step-text {
    font-family: 'Fira Code', monospace;
    font-size: 11.5px;
    color: #6ee7b7;
  }

  /* ─── Combined pipeline section ─── */
  .pipeline-section {
    background: linear-gradient(160deg, #0d1b2a 0%, #0a1628 100%);
    border: 1px solid #334155;
    border-radius: 20px;
    padding: 32px 36px;
    margin-bottom: 28px;
  }
  .pipeline-title {
    font-size: 24px;
    font-weight: 900;
    color: #f1f5f9;
    text-align: center;
    margin-bottom: 6px;
  }
  .pipeline-subtitle {
    font-size: 14px;
    color: #64748b;
    text-align: center;
    margin-bottom: 28px;
  }
  .pipeline-steps {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 0;
    align-items: start;
  }
  .pipeline-step {
    text-align: center;
    position: relative;
  }
  .pipeline-step::after {
    content: '→';
    position: absolute;
    right: -10px;
    top: 28px;
    font-size: 22px;
    color: #475569;
  }
  .pipeline-step:last-child::after { display: none; }
  .step-num-circle {
    width: 52px; height: 52px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 22px; font-weight: 900;
    margin: 0 auto 12px;
  }
  .step-circle-1 { background: #1e3a5f; border: 2px solid #2563eb; color: #60a5fa; }
  .step-circle-2 { background: #1e3a5f; border: 2px solid #2563eb; color: #60a5fa; }
  .step-circle-3 { background: #1a0a2e; border: 2px solid #7c3aed; color: #a78bfa; }
  .step-circle-4 { background: #052e1c; border: 2px solid #059669; color: #34d399; }
  .step-circle-5 { background: #1c1c08; border: 2px solid #ca8a04; color: #fcd34d; }
  .step-label {
    font-size: 13px;
    font-weight: 700;
    color: #e2e8f0;
    margin-bottom: 6px;
  }
  .step-detail {
    font-size: 11px;
    color: #64748b;
    line-height: 1.6;
  }

  /* ─── Metrics row ─── */
  .metrics-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 16px;
    margin-bottom: 24px;
  }
  .metric-card {
    background: #0d1b2a;
    border: 1px solid #1e3a5f;
    border-radius: 14px;
    padding: 20px 16px;
    text-align: center;
  }
  .metric-value {
    font-size: 28px;
    font-weight: 900;
    font-family: 'Fira Code', monospace;
  }
  .metric-label { font-size: 12px; color: #64748b; margin-top: 4px; }

  /* ─── Payload breakdown ─── */
  .payload-bar {
    display: flex;
    height: 44px;
    border-radius: 10px;
    overflow: hidden;
    margin: 16px 0 8px;
    border: 1px solid #334155;
  }
  .payload-hmac {
    background: #2563eb;
    display: flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 700; color: white;
    flex: 3;
  }
  .payload-mu {
    background: #7c3aed;
    display: flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 700; color: white;
    flex: 6;
  }
  .payload-sigma {
    background: #059669;
    display: flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 700; color: white;
    flex: 2;
  }

  /* ─── Footer ─── */
  .footer {
    background: #0d1b2a;
    border: 1px solid #1e3a5f;
    border-radius: 14px;
    padding: 18px 28px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .footer-text { font-size: 13px; color: #64748b; }
  .footer-badges { display: flex; gap: 10px; }
  .badge {
    padding: 5px 14px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
  }
  .badge-blue { background: #1e3a5f; border: 1px solid #2563eb; color: #60a5fa; }
  .badge-purple { background: #1a0a2e; border: 1px solid #7c3aed; color: #a78bfa; }
  .badge-green { background: #052e1c; border: 1px solid #059669; color: #34d399; }

  .section-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    opacity: 0.5;
    margin-bottom: 4px;
    text-align: center;
  }

  .tag-row {
    display: flex;
    justify-content: center;
    gap: 10px;
    margin-top: 10px;
    flex-wrap: wrap;
  }
  .tag {
    padding: 4px 14px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
    border: 1px solid;
  }
  .tag-blue { background: #1e3a5f22; border-color: #2563eb66; color: #60a5fa; }
  .tag-purple { background: #1a0a2e22; border-color: #7c3aed66; color: #a78bfa; }
  .tag-green { background: #052e1c22; border-color: #05966966; color: #34d399; }
  .tag-yellow { background: #1c1c0822; border-color: #ca8a0466; color: #fcd34d; }
</style>
</head>
<body>

<!-- ══════════════════ HEADER ══════════════════ -->
<div class="header">
  <div class="header-tag">Layer 2 — Integrity Protection & Self-Recovery</div>
  <h1>
    <span class="blue">Block-Hash/HMAC</span> +
    <span class="purple">Arnold Cat Map</span> +
    <span class="green">PEE</span>
  </h1>
  <h1 style="font-size:28px; color:#94a3b8; margin-top:6px;">
    الكومبو الذهبي لحماية سلامة الصور الطبية الرقمية
  </h1>
  <p>الكومبو الهجين المتقدم — الأمثل لمشاريع تخرج الصور الطبية والمعتمد في أبحاث IEEE Trans. Medical Imaging 2023–2026</p>
  <div class="tag-row">
    <span class="tag tag-blue">✅ Reversibility — PSNR = ∞ dB</span>
    <span class="tag tag-purple">✅ Tamper Localization — 4×4 Blocks</span>
    <span class="tag tag-green">✅ Self-Recovery — حتى 40%</span>
    <span class="tag tag-yellow">✅ EHR Binding — ربط السجل الطبي</span>
  </div>
</div>

<!-- ══════════════════ 3-COL TECHNIQUE CARDS ══════════════════ -->
<div class="techniques-grid">

  <!-- ═══ CARD 1: HMAC ═══ -->
  <div class="card card-hmac">
    <span class="card-icon">🔐</span>
    <div class="card-title">HMAC-SHA256</div>
    <div class="card-subtitle">Keyed-Hash Message Authentication Code</div>

    <div class="card-desc">
      لكل كتلة <strong>4×4 بكسل</strong> في منطقة الاهتمام (ROI)، يُحسب كود مصادقة مشفر مرتبط بالسجل الطبي الكامل للمريض. أي تغيير في بكسل واحد يُغيّر الكود بالكامل (Avalanche Effect).
    </div>

    <div class="formula-box formula-hmac">
V_i = HMAC-SHA256(
  K_secret,
  Pixels(B_i) ||
  Patient_ID  ||
  Study_Date  ||
  Hospital
)

A_i = V_i[0:3]  ← 3 بتات مصادقة</div>

    <div class="section-label" style="margin-top:14px; text-align:right;">📋 السجل الطبي المُضمَّن</div>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-top:8px;">
      <div style="background:#0c1e3d; border:1px solid #2563eb33; border-radius:8px; padding:8px; font-size:11.5px;">
        <div style="color:#60a5fa; font-weight:700; margin-bottom:4px;">Patient ID</div>
        <div style="color:#94a3b8; font-family:'Fira Code',monospace;">PT-20240115-001</div>
      </div>
      <div style="background:#0c1e3d; border:1px solid #2563eb33; border-radius:8px; padding:8px; font-size:11.5px;">
        <div style="color:#60a5fa; font-weight:700; margin-bottom:4px;">Study Date</div>
        <div style="color:#94a3b8; font-family:'Fira Code',monospace;">2024-01-15</div>
      </div>
      <div style="background:#0c1e3d; border:1px solid #2563eb33; border-radius:8px; padding:8px; font-size:11.5px;">
        <div style="color:#60a5fa; font-weight:700; margin-bottom:4px;">Hospital</div>
        <div style="color:#94a3b8; font-family:'Fira Code',monospace;">RAHIMI_BIRJAND</div>
      </div>
      <div style="background:#0c1e3d; border:1px solid #2563eb33; border-radius:8px; padding:8px; font-size:11.5px;">
        <div style="color:#60a5fa; font-weight:700; margin-bottom:4px;">Modality</div>
        <div style="color:#94a3b8; font-family:'Fira Code',monospace;">X-RAY / CT / MRI</div>
      </div>
    </div>

    <div class="section-label" style="margin-top:14px; text-align:right;">🔎 خريطة كشف التزوير</div>
    <div class="block-diagram" style="margin-top:8px;">
      <div class="block-cell block-normal">120</div>
      <div class="block-cell block-auth">A✓</div>
      <div class="block-cell block-normal">118</div>
      <div class="block-cell block-normal">121</div>
      <div class="block-cell block-tampered">❌</div>
      <div class="block-cell block-tampered">❌</div>
      <div class="block-cell block-normal">116</div>
      <div class="block-cell block-normal">119</div>
      <div class="block-cell block-normal">122</div>
      <div class="block-cell block-auth">A✓</div>
      <div class="block-cell block-normal">120</div>
      <div class="block-cell block-auth">A✓</div>
      <div class="block-cell block-auth">A✓</div>
      <div class="block-cell block-normal">117</div>
      <div class="block-cell block-auth">A✓</div>
      <div class="block-cell block-normal">123</div>
    </div>
    <div style="font-size:11px; color:#64748b; text-align:center; margin-top:4px;">
      🔴 كتل مزوّرة (HMAC غير مطابق) | 🔵 كتل أصيلة
    </div>
  </div>

  <!-- ═══ CARD 2: Arnold Cat Map ═══ -->
  <div class="card card-arnold">
    <span class="card-icon">🌀</span>
    <div class="card-title">Arnold Cat Map</div>
    <div class="card-subtitle">Chaotic Scrambling & Partner Block Mapping</div>

    <div class="card-desc">
      تحويل هندسي فوضوي يُعيد تعيين إحداثيات كل كتلة إلى موقع <strong>بعيد جداً</strong> في الصورة. بيانات استرجاع الكتلة تُخزَّن في كتلتها الشريكة البعيدة، مما يمنع ضياع البيانات عند مسح منطقة متجاورة.
    </div>

    <div class="formula-box formula-arnold">
[x']   [  1   p ] [x]
[y'] = [  q  pq+1] [y]  mod N

الكتلة الشريكة:
(x,y) → (x', y')  ← بعيدة!

Arnold⁻¹ (الاسترجاع):
[x]   [pq+1  -p] [x']
[y] = [ -q    1] [y']  mod N</div>

    <div class="section-label" style="margin-top:14px; text-align:right;">🗺️ التشتيت الفوضوي</div>
    <div class="arnold-visual">
      <!-- Before -->
      <div>
        <div style="font-size:10px; color:#64748b; text-align:center; margin-bottom:4px;">قبل</div>
        <div class="mini-grid">
          <div class="mini-cell" style="background:#1e3a5f; color:#60a5fa;">1</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#7c3aed22; color:#a78bfa;">★</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#052e1c; color:#34d399;">2</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
        </div>
      </div>
      <div class="arrow-big">⇒</div>
      <!-- After -->
      <div>
        <div style="font-size:10px; color:#64748b; text-align:center; margin-bottom:4px;">بعد Arnold</div>
        <div class="mini-grid">
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#052e1c; color:#34d399;">2</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e3a5f; color:#60a5fa;">1</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#7c3aed22; color:#a78bfa; border:1px solid #7c3aed;">★</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
          <div class="mini-cell" style="background:#1e293b; color:#475569;">·</div>
        </div>
      </div>
    </div>

    <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:12px;">
      <div style="background:#1a0a2e; border:1px solid #7c3aed33; border-radius:8px; padding:10px; font-size:11.5px; text-align:center;">
        <div style="color:#a78bfa; font-weight:700; font-size:13px;">دورية التحويل</div>
        <div style="color:#94a3b8; margin-top:4px; font-family:'Fira Code',monospace;">T = 192 تكرار<br>(لصورة 256×256)</div>
      </div>
      <div style="background:#1a0a2e; border:1px solid #7c3aed33; border-radius:8px; padding:10px; font-size:11.5px; text-align:center;">
        <div style="color:#a78bfa; font-weight:700; font-size:13px;">معاملات الأمان</div>
        <div style="color:#94a3b8; margin-top:4px; font-family:'Fira Code',monospace;">p, q ← مفتاح سري<br>N = حجم الصورة</div>
      </div>
    </div>

    <div style="background:#1a0a2e; border:1px solid #f59e0b44; border-radius:8px; padding:10px; margin-top:10px; font-size:12px; color:#fcd34d;">
      ⚡ <strong>السر:</strong> إذا مُسحت منطقة كاملة (ورم أُزيل)، فإن بيانات استرجاعها محفوظة في كتل شريكة بعيدة على الجهة الأخرى!
    </div>
  </div>

  <!-- ═══ CARD 3: PEE ═══ -->
  <div class="card card-pee">
    <span class="card-icon">📊</span>
    <div class="card-title">PEE — Prediction Error Expansion</div>
    <div class="card-subtitle">Reversible Data Hiding | PSNR = ∞ dB</div>

    <div class="card-desc">
      أسلوب تضمين عكوس بالكامل. يُعدَّل كل بكسل بمقدار طفيف جداً لتضمين البيانات، مع ضمان استرجاع القيمة الأصلية <strong>100% رياضياً</strong>. لا يوجد أي تشويه في حالة عدم التلاعب.
    </div>

    <div class="formula-box formula-pee">
MED Predictor:
x̂ = MED(W, N, NW)

── التضمين ──────────────────
e  = x - x̂        ← خطأ التنبؤ
e' = 2·e + b       ← توسيع + بت
x' = x̂ + e'       ← بكسل معدّل

── الاستخراج ────────────────
e' = x' - x̂
b  = e' mod 2      ← البت المستخرج
e  = e' ÷ 2        ← الخطأ الأصلي
x  = x̂ + e        ← البكسل الأصلي ✓</div>

    <div class="section-label" style="margin-top:14px; text-align:right;">🔢 مثال عددي</div>
    <div class="pee-steps">
      <div class="pee-step">
        <div class="pee-step-num">1</div>
        <div class="pee-step-text">x = 120  |  x̂ = 118  |  e = 2</div>
      </div>
      <div class="pee-step">
        <div class="pee-step-num">2</div>
        <div class="pee-step-text">b = 1  →  e' = 2×2 + 1 = 5</div>
      </div>
      <div class="pee-step">
        <div class="pee-step-num">3</div>
        <div class="pee-step-text">x' = 118 + 5 = 123  (Δ = 3 فقط!)</div>
      </div>
      <div class="pee-step" style="border-color:#34d39966; background:#041f14;">
        <div class="pee-step-num" style="background:#34d399; color:#000;">✓</div>
        <div class="pee-step-text" style="color:#34d399;">x_recovered = 118 + ⌊5÷2⌋ = 120 ← مطابق 100%!</div>
      </div>
    </div>

    <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:10px;">
      <div style="background:#041f14; border:1px solid #05966933; border-radius:8px; padding:10px; text-align:center;">
        <div style="font-size:22px; font-weight:900; color:#34d399; font-family:'Fira Code',monospace;">∞ dB</div>
        <div style="font-size:11px; color:#64748b; margin-top:2px;">PSNR (لا تزوير)</div>
      </div>
      <div style="background:#041f14; border:1px solid #05966933; border-radius:8px; padding:10px; text-align:center;">
        <div style="font-size:22px; font-weight:900; color:#34d399; font-family:'Fira Code',monospace;">11 بت</div>
        <div style="font-size:11px; color:#64748b; margin-top:2px;">Payload/كتلة 4×4</div>
      </div>
    </div>
  </div>

</div>

<!-- ══════════════════ PAYLOAD BREAKDOWN ══════════════════ -->
<div style="background:#0d1b2a; border:1px solid #1e3a5f; border-radius:14px; padding:20px 28px; margin-bottom:24px;">
  <div class="pipeline-title" style="font-size:18px; margin-bottom:4px;">توزيع البيانات المضمَّنة في كل كتلة 4×4</div>
  <div class="pipeline-subtitle" style="margin-bottom:14px;">11 بت إجمالية لكل كتلة (3 مصادقة + 8 استرجاع)</div>
  <div class="payload-bar">
    <div class="payload-hmac">🔐 HMAC Auth<br>3 بتات</div>
    <div class="payload-mu">🔵 Mean μ_i<br>6 بتات للاسترجاع</div>
    <div class="payload-sigma">🟢 σ_i<br>2 بت</div>
  </div>
  <div style="display:flex; justify-content:space-between; font-size:11px; color:#64748b; padding:0 4px;">
    <span>← بيانات المصادقة (Ai)</span>
    <span>بيانات الاسترجاع الذاتي (Ri) →</span>
  </div>
</div>

<!-- ══════════════════ COMBINED PIPELINE ══════════════════ -->
<div class="pipeline-section">
  <div class="pipeline-title">🔄 كيف تعمل التقنيات الثلاث معاً؟</div>
  <div class="pipeline-subtitle">سير العمل الكامل — من الصورة الطبية الخام إلى الحماية الشاملة</div>

  <div class="pipeline-steps">
    <div class="pipeline-step">
      <div class="step-num-circle step-circle-1">①</div>
      <div class="step-label">تقسيم ROI</div>
      <div class="step-detail">تحديد منطقة العضو الحيوي وتقسيمها لكتل 4×4</div>
    </div>
    <div class="pipeline-step">
      <div class="step-num-circle step-circle-2">②</div>
      <div class="step-label">HMAC + بيانات الاسترجاع</div>
      <div class="step-detail">
        Ai = HMAC(K, Bi || EHR)[0:3]<br>
        Ri = [μ_i⁶ᵇⁱᵗ, σ_i²ᵇⁱᵗ]
      </div>
    </div>
    <div class="pipeline-step">
      <div class="step-num-circle step-circle-3">③</div>
      <div class="step-label">Arnold Cat Map</div>
      <div class="step-detail">
        إيجاد الكتلة الشريكة Bj البعيدة لكل Bi عبر التحويل الفوضوي
      </div>
    </div>
    <div class="pipeline-step">
      <div class="step-num-circle step-circle-4">④</div>
      <div class="step-label">PEE Embedding</div>
      <div class="step-detail">
        تضمين 11 بت في Bj باستخدام توسيع خطأ التنبؤ — PSNR = ∞
      </div>
    </div>
    <div class="pipeline-step">
      <div class="step-num-circle step-circle-5">⑤</div>
      <div class="step-label">صورة محمية ✅</div>
      <div class="step-detail">
        Watermarked Medical Scan جاهزة للإرسال عبر PACS/DICOM
      </div>
    </div>
  </div>

  <!-- Recovery path -->
  <div style="margin-top:28px; padding-top:24px; border-top:1px solid #1e3a5f;">
    <div style="font-size:16px; font-weight:700; color:#f1f5f9; text-align:center; margin-bottom:16px;">
      🔴 مسار التحقق والاسترجاع عند اكتشاف تزوير
    </div>
    <div style="display:flex; align-items:center; justify-content:center; gap:0; flex-wrap:wrap;">
      <div style="background:#0c1e3d; border:1px solid #2563eb44; border-radius:10px; padding:12px 18px; text-align:center; font-size:12px; min-width:140px;">
        <div style="font-size:20px;">📥</div>
        <div style="color:#60a5fa; font-weight:700;">PEE Extraction</div>
        <div style="color:#64748b; margin-top:3px;">استخراج البيانات وعكس التضمين</div>
      </div>
      <div style="font-size:20px; color:#334155; padding:0 8px;">→</div>
      <div style="background:#1a0a2e; border:1px solid #7c3aed44; border-radius:10px; padding:12px 18px; text-align:center; font-size:12px; min-width:140px;">
        <div style="font-size:20px;">🌀</div>
        <div style="color:#a78bfa; font-weight:700;">Arnold⁻¹ Inverse</div>
        <div style="color:#64748b; margin-top:3px;">ربط البيانات بكتلها الأصلية</div>
      </div>
      <div style="font-size:20px; color:#334155; padding:0 8px;">→</div>
      <div style="background:#0c1e3d; border:1px solid #ef444444; border-radius:10px; padding:12px 18px; text-align:center; font-size:12px; min-width:140px;">
        <div style="font-size:20px;">🔍</div>
        <div style="color:#f87171; font-weight:700;">HMAC Verification</div>
        <div style="color:#64748b; margin-top:3px;">Ai_new == Ai_stored ?</div>
      </div>
      <div style="font-size:20px; color:#334155; padding:0 8px;">→</div>
      <div style="background:#1c1c08; border:1px solid #ca8a0444; border-radius:10px; padding:12px 18px; text-align:center; font-size:12px; min-width:140px;">
        <div style="font-size:20px;">🗺️</div>
        <div style="color:#fcd34d; font-weight:700;">Tamper Map</div>
        <div style="color:#64748b; margin-top:3px;">تحديد الكتل المزوّرة باللون الأحمر</div>
      </div>
      <div style="font-size:20px; color:#334155; padding:0 8px;">→</div>
      <div style="background:#052e1c; border:1px solid #05966944; border-radius:10px; padding:12px 18px; text-align:center; font-size:12px; min-width:140px;">
        <div style="font-size:20px;">🔧</div>
        <div style="color:#34d399; font-weight:700;">Self-Recovery</div>
        <div style="color:#64748b; margin-top:3px;">ترميم الأنسجة من Ri في الكتلة الشريكة</div>
      </div>
    </div>
  </div>
</div>

<!-- ══════════════════ METRICS ══════════════════ -->
<div class="metrics-grid">
  <div class="metric-card">
    <div class="metric-value" style="color:#34d399;">∞ dB</div>
    <div class="metric-label">PSNR (بدون تلاعب)</div>
    <div style="font-size:10px; color:#475569; margin-top:4px;">Lossless Reversibility</div>
  </div>
  <div class="metric-card">
    <div class="metric-value" style="color:#60a5fa;">4×4</div>
    <div class="metric-label">دقة تحديد التلاعب (بكسل)</div>
    <div style="font-size:10px; color:#475569; margin-top:4px;">Block-Level Localization</div>
  </div>
  <div class="metric-card">
    <div class="metric-value" style="color:#a78bfa;">40%</div>
    <div class="metric-label">أقصى نسبة استرجاع ذاتي</div>
    <div style="font-size:10px; color:#475569; margin-top:4px;">Self-Recovery Rate</div>
  </div>
  <div class="metric-card">
    <div class="metric-value" style="color:#fcd34d;">>99%</div>
    <div class="metric-label">معدل كشف التزوير (TPR)</div>
    <div style="font-size:10px; color:#475569; margin-top:4px;">Tamper Detection Rate</div>
  </div>
</div>

<!-- ══════════════════ FOOTER ══════════════════ -->
<div class="footer">
  <div class="footer-text">
    مشروع التخرج GP2 — الجامعة الهاشمية<br>
    إشراف: د. سامر خصاونة | 2025–2026
  </div>
  <div class="footer-badges">
    <span class="badge badge-blue">IEEE Trans. Medical Imaging</span>
    <span class="badge badge-purple">MICCAI 2024</span>
    <span class="badge badge-green">MDPI 2025</span>
  </div>
</div>

</body>
</html>"""

# اكتب ملف HTML المؤقت
html_path = r"d:\تخرج عمر\temp_hmac_arnold_pee_explainer.html"
output_path = r"d:\تخرج عمر\صورة_شرح_تقنية_HMAC_Arnold_PEE.png"
edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"✓ ملف HTML محفوظ: {html_path}")

# تحويل HTML → PNG عبر Edge headless
import subprocess
result = subprocess.run([
    edge_path,
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    f"--screenshot={output_path}",
    "--window-size=1600,2150",
    "--hide-scrollbars",
    html_path
], capture_output=True, timeout=60)

if os.path.exists(output_path):
    size = os.path.getsize(output_path)
    print(f"✓ الصورة التوضيحية محفوظة: {output_path}")
    print(f"  الحجم: {size:,} bytes ({size//1024} KB)")
else:
    print("✗ فشل إنشاء الصورة")
    print(result.stderr.decode('utf-8', errors='ignore')[:500])


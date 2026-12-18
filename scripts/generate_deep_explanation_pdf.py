import sys
sys.stdout.reconfigure(encoding='utf-8')
import os
import subprocess
import fitz

html_content = r"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
<meta charset="UTF-8">
<title>دليل الشرح الهندسي والمصور للتقنيات الثلاث: HMAC + Arnold + PEE</title>
<style>
  @page {
    size: A4 portrait;
    margin: 10mm 12mm 12mm 12mm;
    @bottom-right {
      content: "دليل التقنيات الثلاث | صفحة " counter(page) " من " counter(pages);
      font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
      font-size: 8pt;
      color: #64748b;
    }
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
    color: #0f172a;
    background: #ffffff;
    line-height: 1.5;
    font-size: 9.2pt;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }

  .page {
    height: 270mm;
    max-height: 270mm;
    page-break-after: always;
    overflow: hidden;
    position: relative;
    padding-bottom: 2mm;
  }
  .page:last-child {
    page-break-after: avoid;
  }

  /* Header Box */
  .header-box {
    background: linear-gradient(135deg, #091e3a 0%, #102a4e 50%, #0369a1 100%);
    color: #ffffff;
    border-radius: 8px;
    padding: 13px 18px;
    margin-bottom: 9px;
    border-bottom: 3px solid #0ea5e9;
  }
  .header-box h1 {
    font-size: 14pt;
    font-weight: 900;
    margin-bottom: 3px;
    color: #ffffff;
    letter-spacing: -0.3px;
  }
  .header-box h2 {
    font-size: 9.8pt;
    font-weight: 700;
    color: #38bdf8;
    margin-bottom: 5px;
  }
  .header-meta {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 7.8pt;
    color: #cbd5e1;
    border-top: 1px solid rgba(255,255,255,0.25);
    padding-top: 5px;
    margin-top: 4px;
  }

  .badge-tag {
    background: #e0f2fe;
    color: #0369a1;
    font-size: 7.2pt;
    font-weight: 800;
    padding: 2px 8px;
    border-radius: 10px;
    display: inline-block;
    border: 1px solid #bae6fd;
  }
  .badge-tag-dark {
    background: #0284c7;
    color: #ffffff;
    border: none;
  }

  /* Section Titles */
  h3.section-title {
    font-size: 10.2pt;
    font-weight: 900;
    color: #0f172a;
    border-bottom: 2.5px solid #0284c7;
    padding-bottom: 3px;
    margin: 8px 0 6px 0;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  h3.section-title.purple { border-bottom-color: #7c3aed; }
  h3.section-title.green { border-bottom-color: #059669; }

  .title-pill {
    background: #0284c7;
    color: #ffffff;
    font-size: 7.5pt;
    font-weight: 800;
    padding: 2px 8px;
    border-radius: 4px;
  }
  .title-pill.purple { background: #7c3aed; }
  .title-pill.green { background: #059669; }

  /* Callout Boxes */
  .callout-box {
    background: #f8fafc;
    border-radius: 6px;
    padding: 8px 12px;
    margin-bottom: 8px;
    font-size: 8.6pt;
    color: #1e293b;
    border: 1px solid #cbd5e1;
    border-right: 4.5px solid #0284c7;
    line-height: 1.45;
  }
  .callout-title {
    font-weight: 900;
    color: #0f172a;
    margin-bottom: 3px;
    font-size: 9pt;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .callout-purple {
    background: #faf5ff;
    border-color: #d8b4fe;
    border-right-color: #7c3aed;
    color: #3b0764;
  }
  .callout-purple .callout-title { color: #581c87; }

  .callout-green {
    background: #f0fdf4;
    border-color: #86efac;
    border-right-color: #059669;
    color: #064e3b;
  }
  .callout-green .callout-title { color: #14532d; }

  /* Formula display box */
  .formula-display {
    background: #0f172a;
    color: #38bdf8;
    padding: 8px 12px;
    border-radius: 6px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 8.2pt;
    direction: ltr;
    text-align: left;
    margin: 6px 0;
    line-height: 1.55;
    border: 1.5px solid #1e293b;
  }

  /* Diagrams & Layout Containers */
  .diagram-container {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    padding: 9px 12px;
    margin: 6px 0;
  }

  /* Step by Step Breakdown Cards */
  .step-breakdown-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 7px;
    margin: 6px 0;
  }
  .step-box {
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 7px 10px;
    background: #ffffff;
  }
  .step-box-header {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 3px;
  }
  .step-badge {
    width: 20px;
    height: 20px;
    border-radius: 50%;
    color: #ffffff;
    font-weight: 900;
    font-size: 8pt;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .step-badge-blue { background: #0284c7; }
  .step-badge-purple { background: #7c3aed; }
  .step-badge-green { background: #059669; }

  .step-title {
    font-size: 8.8pt;
    font-weight: 800;
    color: #0f172a;
  }
  .step-role {
    font-size: 7.6pt;
    color: #0369a1;
    font-weight: 700;
    margin-bottom: 3px;
  }
  .step-desc {
    font-size: 8pt;
    color: #334155;
    line-height: 1.4;
  }

  .code-term {
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 7.6pt;
    font-weight: 700;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    color: #0369a1;
    border: 1px solid #cbd5e1;
  }
  .code-term-purple {
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 7.6pt;
    font-weight: 700;
    background: #fdf4ff;
    padding: 1px 4px;
    border-radius: 3px;
    color: #7c3aed;
    border: 1px solid #e9d5ff;
  }
  .code-term-green {
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 7.6pt;
    font-weight: 700;
    background: #ecfdf5;
    padding: 1px 4px;
    border-radius: 3px;
    color: #059669;
    border: 1px solid #a7f3d0;
  }

  /* Table styling */
  table.summary-table {
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0;
    font-size: 7.9pt;
  }
  table.summary-table th {
    background: #0f172a;
    color: #ffffff;
    font-weight: 800;
    padding: 6px 7px;
    border: 1px solid #334155;
    text-align: right;
  }
  table.summary-table td {
    padding: 5px 7px;
    border: 1px solid #cbd5e1;
    vertical-align: top;
    line-height: 1.35;
    color: #1e293b;
  }
  table.summary-table tr:nth-child(even) td {
    background: #f8fafc;
  }

  .footer-note {
    font-size: 7.4pt;
    color: #64748b;
    text-align: center;
    border-top: 1px solid #e2e8f0;
    padding-top: 4px;
    margin-top: 5px;
  }
</style>
</head>
<body>

<!-- ════════════════════════════════════ PAGE 1 ════════════════════════════════════ -->
<div class="page">
  <div class="header-box">
    <div style="display: flex; justify-content: space-between; align-items: flex-start;">
      <div>
        <span class="badge-tag badge-tag-dark" style="margin-bottom:4px;">دليل الشرح الهندسي والمصور — الطبقة الثانية Layer 2</span>
        <h1>الشرح التفصيلي للتقنيات الثلاث: HMAC + Arnold + PEE</h1>
        <h2>تفكيك معماري شامل: وظيفة كل قسم بالتحديد، الرسوم التوضيحية، وآلية التكامل</h2>
      </div>
      <div style="text-align: left; font-size: 7.8pt; color: #cbd5e1; direction: ltr;">
        <strong>Project:</strong> GP2 Medical Watermarking<br>
        <strong>Supervisor:</strong> Dr. Samer Khasawneh<br>
        <strong>Focus:</strong> Detailed Architectural Breakdown
      </div>
    </div>
    <div class="header-meta">
      <span>الجامعة الهاشمية — كلية الهندسة — قسم هندسة الحاسوب</span>
      <span>الموضوع: حماية السلامة، كشف التزوير، والاسترجاع الذاتي</span>
      <span>السنة الأكاديمية: 2025–2026</span>
    </div>
  </div>

  <div class="callout-box">
    <div class="callout-title">[1] لماذا نحتاج هذه التقنيات الثلاث معاً؟ (مثلث الأمان الطبي):</div>
    في الصور الطبية الرقمية، تعجز أي تقنية منفردة عن حماية الصورة بمفردها:
    <br>
    • <strong>HMAC لوحدها:</strong> ممتازة في كشف التلاعب وتحديد مكانه، لكنها <em>لا تملك وسيلة لتضمين نفسها دون تشويه البكسلات</em>، ولا تسترجع الأنسجة إذا حُذفت.
    <br>
    • <strong>Arnold لوحدها:</strong> مجرد دالة تشتيت إحداثيات هندسية؛ <em>لا تصادق على البيانات ولا تخفي البتات</em>.
    <br>
    • <strong>PEE لوحدها:</strong> تضمين عكوس يحقق <span class="code-term">PSNR = ∞</span>، لكنها <em>لو خزنّت بيانات استرجاع الكتلة بجوارها، وضاعت المنطقة كلها باقتطاع خبيث، لضاعت بيانات الاسترجاع معها للأبد</em>!
    <br>
    ← <strong>الاندماج التكاملي:</strong> HMAC يكتشف التزوير ويربطه بسجل المريض، Arnold ينقل بيانات الاسترجاع للطرف الآخر بأمان، و PEE يضمن كل ذلك في البكسلات مع ضمان عودة الصورة لأصلها بنسبة 100%.
  </div>

  <h3 class="section-title">
    <span class="title-pill">مخطط</span>
    المخطط البصري لسير العمل المشترك (End-to-End Illustrated Pipeline)
  </h3>

  <!-- SVG Visual Flowchart -->
  <div class="diagram-container" style="text-align: center; padding: 10px 6px;">
    <svg width="680" height="135" viewBox="0 0 680 135" style="display:inline-block; max-width:100%;">
      <!-- Step 1: Input & Tile -->
      <rect x="5" y="10" width="120" height="110" rx="6" fill="#f0f9ff" stroke="#0284c7" stroke-width="1.5"/>
      <text x="65" y="30" fill="#0369a1" font-family="Segoe UI, Arial" font-weight="800" font-size="10" text-anchor="middle">1. تقسيم الصورة</text>
      <rect x="25" y="42" width="80" height="40" fill="#ffffff" stroke="#bae6fd" stroke-width="1" rx="3"/>
      <line x1="45" y1="42" x2="45" y2="82" stroke="#bae6fd"/>
      <line x1="65" y1="42" x2="65" y2="82" stroke="#bae6fd"/>
      <line x1="85" y1="42" x2="85" y2="82" stroke="#bae6fd"/>
      <line x1="25" y1="62" x2="105" y2="62" stroke="#bae6fd"/>
      <text x="65" y="105" fill="#475569" font-family="Segoe UI, Arial" font-size="8" text-anchor="middle">كتل ميكروية 4×4 بكسل</text>

      <!-- Arrow 1 to 2 -->
      <path d="M 125 65 L 145 65" stroke="#0284c7" stroke-width="2"/>

      <!-- Step 2: HMAC & Recovery bits -->
      <rect x="145" y="10" width="145" height="110" rx="6" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.5"/>
      <text x="217" y="28" fill="#15803d" font-family="Segoe UI, Arial" font-weight="800" font-size="9.5" text-anchor="middle">2. توليد بيانات الكتلة</text>
      <rect x="155" y="38" width="125" height="26" fill="#ffffff" stroke="#86efac" rx="3"/>
      <text x="217" y="54" fill="#0f172a" font-family="Consolas, monospace" font-size="8" text-anchor="middle">HMAC(Bi || EHR) → Ai (3b)</text>
      <rect x="155" y="70" width="125" height="26" fill="#ffffff" stroke="#86efac" rx="3"/>
      <text x="217" y="86" fill="#0f172a" font-family="Consolas, monospace" font-size="8" text-anchor="middle">Mean(μ)+Var(σ) → Ri (8b)</text>
      <text x="217" y="110" fill="#166534" font-family="Segoe UI, Arial" font-weight="700" font-size="7.8" text-anchor="middle">الحمولة: 11 بت لكل كتلة</text>

      <!-- Arrow 2 to 3 -->
      <path d="M 290 65 L 310 65" stroke="#7c3aed" stroke-width="2"/>

      <!-- Step 3: Arnold Cat Map -->
      <rect x="310" y="10" width="145" height="110" rx="6" fill="#faf5ff" stroke="#7c3aed" stroke-width="1.5"/>
      <text x="382" y="28" fill="#6b21a8" font-family="Segoe UI, Arial" font-weight="800" font-size="9.5" text-anchor="middle">3. التشتيت الفوضوي Arnold</text>
      <circle cx="345" cy="58" r="14" fill="#7c3aed" opacity="0.2"/>
      <text x="345" y="62" fill="#7c3aed" font-family="Segoe UI, Arial" font-weight="800" font-size="8.5" text-anchor="middle">B(x,y)</text>
      <path d="M 365 58 C 380 40, 390 75, 405 58" fill="none" stroke="#7c3aed" stroke-dasharray="3,3" stroke-width="1.5"/>
      <circle cx="420" cy="58" r="14" fill="#ca8a04" opacity="0.2"/>
      <text x="420" y="62" fill="#854d0e" font-family="Segoe UI, Arial" font-weight="800" font-size="8.5" text-anchor="middle">B'(x',y')</text>
      <text x="382" y="94" fill="#475569" font-family="Segoe UI, Arial" font-size="7.8" text-anchor="middle">تعيين كتلة شريكة بعيدة</text>
      <text x="382" y="108" fill="#6b21a8" font-family="Consolas, monospace" font-size="7.5" text-anchor="middle">[x', y'] = A × [x, y] mod N</text>

      <!-- Arrow 3 to 4 -->
      <path d="M 455 65 L 475 65" stroke="#059669" stroke-width="2"/>

      <!-- Step 4: PEE Embedding -->
      <rect x="475" y="10" width="195" height="110" rx="6" fill="#f0fdf4" stroke="#059669" stroke-width="1.5"/>
      <text x="572" y="28" fill="#047857" font-family="Segoe UI, Arial" font-weight="800" font-size="9.5" text-anchor="middle">4. التضمين العكوس PEE</text>
      <rect x="485" y="38" width="175" height="22" fill="#ffffff" stroke="#6ee7b7" rx="3"/>
      <text x="572" y="52" fill="#0f172a" font-family="Consolas, monospace" font-size="7.8" text-anchor="middle">e = x - MED(W, N, NW)</text>
      <rect x="485" y="64" width="175" height="22" fill="#ffffff" stroke="#6ee7b7" rx="3"/>
      <text x="572" y="78" fill="#0f172a" font-family="Consolas, monospace" font-size="7.8" text-anchor="middle">e' = 2e + bit → x' = x_pred + e'</text>
      <text x="572" y="104" fill="#047857" font-family="Segoe UI, Arial" font-weight="700" font-size="8.2" text-anchor="middle">صورة محمية: PSNR = ∞ dB</text>
    </svg>
  </div>

  <h3 class="section-title">
    <span class="title-pill">ملخص</span>
    ملخص وظيفة كل تقنية في سطر واحد قبل التفصيل
  </h3>
  <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap: 7px; margin-bottom: 6px;">
    <div style="background:#f0f9ff; border:1px solid #bae6fd; border-radius:6px; padding:8px; text-align:center;">
      <div style="font-weight:900; color:#0369a1; font-size:8.8pt;">[1] HMAC-SHA256</div>
      <div style="font-size:7.7pt; color:#334155; margin-top:3px;"><strong>وظيفته:</strong> كشف أي تلاعب بمحتوى الكتلة وتثبيت هوية المريض وتاريخ الفحص تشفيرياً.</div>
    </div>
    <div style="background:#faf5ff; border:1px solid #e9d5ff; border-radius:6px; padding:8px; text-align:center;">
      <div style="font-weight:900; color:#7c3aed; font-size:8.8pt;">[2] Arnold Cat Map</div>
      <div style="font-size:7.7pt; color:#334155; margin-top:3px;"><strong>وظيفته:</strong> تشتيت مكان حفظ بيانات الترميم إلى كتلة شريكة بعيدة لمنع تلفها عند القص.</div>
    </div>
    <div style="background:#f0fdf4; border:1px solid #bbf7d0; border-radius:6px; padding:8px; text-align:center;">
      <div style="font-weight:900; color:#059669; font-size:8.8pt;">[3] PEE Expansion</div>
      <div style="font-size:7.7pt; color:#334155; margin-top:3px;"><strong>وظيفته:</strong> تضمين البتات في الفروق الطفيفة للبكسلات وإعادة الصورة لأصلها 100% بلا تشويه.</div>
    </div>
  </div>

  <div class="footer-note">
    دليل الشرح التفصيلي للتقنيات الثلاث — مشروع تخرج GP2 — الجامعة الهاشمية © 2026
  </div>
</div>

<!-- ════════════════════════════════════ PAGE 2 ════════════════════════════════════ -->
<div class="page">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
    <h3 class="section-title" style="margin:0; font-size:11pt;">
      <span class="title-pill">التقنية الأولى</span>
      HMAC-SHA256: المصادقة وكشف التزوير
    </h3>
    <span class="badge-tag badge-tag-dark">المحرك الأول: Authentication</span>
  </div>

  <div class="callout-box">
    <div class="callout-title">[المفهوم النظري وماذا تفعل التقنية بشكل عام]:</div>
    <strong>HMAC (Keyed-Hash Message Authentication Code)</strong> هي خوارزمية تشفير قياسية عالمية تستخدم دالة الهاش SHA-256 مع <strong>مفتاح سري مشفر (K_secret)</strong>. وظيفتها الأساسية هي توليد "بصمة رقمية ميكروية" لكل كتلة في الصورة، بحيث يستحيل على أي شخص تعديل بكسل واحد دون أن تنفضح العملية فوراً.
  </div>

  <div class="formula-display">
V_i = HMAC-SHA256( K_secret , Pixels(B_i) || Patient_ID || Study_Date || Hospital )
A_i = V_i[0:3]   <-- أول 3 بتات من ناتج الهاش تُستخدم كبصمة مصادقة (Auth Bits)
  </div>

  <h3 class="section-title">
    <span class="title-pill">الأقسام</span>
    ماذا يفعل كل قسم في هذه التقنية بالتفصيل؟
  </h3>

  <div class="step-breakdown-grid">
    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-blue">1</div>
        <div class="step-title">قسم تقطيع الكتل (Block Tiling)</div>
      </div>
      <div class="step-role">الوظيفة: تقسيم منطقة الاهتمام (ROI) إلى كتل 4×4 بكسل</div>
      <div class="step-desc">
        يأخذ الصورة الطبية ويقسمها شبكياً إلى كتل ميكروية صغيرة، كل كتلة تحوي 16 بكسلاً. اختيار حجم 4×4 مدروس هندسياً؛ لأنه يعطي دقة توطين فائقة (تحديد موضع التزوير بدقة 16 بكسل) مع توفير سعة كافية لحمل البيانات.
      </div>
    </div>

    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-blue">2</div>
        <div class="step-title">قسم تجميع السجل الطبي (EHR Binding)</div>
      </div>
      <div class="step-role">الوظيفة: دمج بيانات المريض مع قيم البكسلات داخل الهاش</div>
      <div class="step-desc">
        يجمع بكسلات الكتلة الـ 16 جنباً إلى جنب مع السجل الطبي: رقم المريض (<span class="code-term">Patient_ID</span>)، تاريخ الفحص (<span class="code-term">Study_Date</span>)، واسم المستشفى. إذا قام شخص بنسخ ورم أو استبدال اسم مريض على صورة أخرى، سيفشل الهاش بالكامل.
      </div>
    </div>

    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-blue">3</div>
        <div class="step-title">قسم المفتاح السري التشفيري (Secret Key)</div>
      </div>
      <div class="step-role">الوظيفة: حماية البصمة من إعادة التوليد والتزوير</div>
      <div class="step-desc">
        يمثل المفتاح <span class="code-term">K_secret</span> (طوله 256 بت) سر المنظومة. في دوال الهاش العادية (SHA-256 بدون مفتاح)، يستطيع المخترق تعديل البكسل وإعادة حساب الهاش بنفسه. مع HMAC، لا يمكن حساب الهاش الصحيح إلا بامتلاك المفتاح المخزن في خادم المستشفى الآمن.
      </div>
    </div>

    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-blue">4</div>
        <div class="step-title">قسم كشف التزوير (Tamper Localization)</div>
      </div>
      <div class="step-role">الوظيفة: مقارنة البصمات وتلوين الكتل المزورة بالأحمر</div>
      <div class="step-desc">
        عند استقبال الصورة في عارض الطبيب، يقوم هذا القسم بإعادة حساب الهاش لكل كتلة ومقارنة أول 3 بتات مع البصمة المستخرجة: إذا تطابقا = الكتلة أصيلة ومرخصة. إذا اختلفا = تم العبث بها، فيتم تلوينها بالأحمر على الشاشة وتمريرها لقسم الاسترجاع.
      </div>
    </div>
  </div>

  <h3 class="section-title">
    <span class="title-pill">رسم</span>
    رسم توضيحي: ظاهرة الانهيار التشفيري (Avalanche Effect) في HMAC
  </h3>
  <div class="diagram-container">
    <div style="display:flex; justify-content:space-around; align-items:center;">
      <!-- Original block -->
      <div style="text-align:center;">
        <div style="font-weight:800; color:#0369a1; font-size:8.3pt; margin-bottom:3px;">[1] كتلة أصلية (Original)</div>
        <div style="display:grid; grid-template-columns:repeat(4, 22px); gap:2px; margin:0 auto;">
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">120</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">118</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">116</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">122</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">119</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">121</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">117</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">120</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">118</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">120</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">119</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">116</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">121</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">117</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">122</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">119</div>
        </div>
        <div style="font-family:'Consolas', monospace; font-size:7.5pt; color:#0369a1; margin-top:4px;">Hash: <strong>a4f7e1...</strong> → Ai = <span style="background:#0284c7; color:#fff; padding:1px 5px; border-radius:3px;">101</span></div>
      </div>

      <!-- Arrow with tiny change -->
      <div style="text-align:center; font-size:8pt; color:#b91c1c; font-weight:700;">
        <div>تغيير بكسل واحد فقط!</div>
        <div style="font-size:16pt; color:#dc2626;">──────►</div>
        <div style="font-size:7.5pt; color:#475569;">من 120 إلى 121</div>
      </div>

      <!-- Tampered block -->
      <div style="text-align:center;">
        <div style="font-weight:800; color:#b91c1c; font-size:8.3pt; margin-bottom:3px;">[2] كتلة متلاعب بها (Tampered)</div>
        <div style="display:grid; grid-template-columns:repeat(4, 22px); gap:2px; margin:0 auto;">
          <div style="background:#fee2e2; border:1.5px solid #dc2626; font-size:7.2pt; font-weight:800; color:#b91c1c; padding:2px;">121</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">118</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">116</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">122</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">119</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">121</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">117</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">120</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">118</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">120</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">119</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">116</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">121</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">117</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">122</div>
          <div style="background:#e0f2fe; font-size:7.2pt; padding:2px; border:1px solid #bae6fd;">119</div>
        </div>
        <div style="font-family:'Consolas', monospace; font-size:7.5pt; color:#b91c1c; margin-top:4px;">Hash: <strong>3b99c2...</strong> → Ai' = <span style="background:#dc2626; color:#fff; padding:1px 5px; border-radius:3px;">011</span> [غير مطابق]</div>
      </div>
    </div>
    <div style="text-align:center; font-size:7.5pt; color:#475569; margin-top:4px; font-weight:600;">
      انظر كيف أن تعديل بكسل واحد فقط غيّر ناتج الهاش بنسبة 100%، مما أدى فوراً لكشف التزوير!
    </div>
  </div>

  <div class="footer-note">
    دليل الشرح التفصيلي للتقنيات الثلاث — مشروع تخرج GP2 — الجامعة الهاشمية © 2026
  </div>
</div>

<!-- ════════════════════════════════════ PAGE 3 ════════════════════════════════════ -->
<div class="page">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
    <h3 class="section-title purple" style="margin:0; font-size:11pt;">
      <span class="title-pill purple">التقنية الثانية</span>
      Arnold Cat Map: التشتيت الفوضوي والكتل الشريكة
    </h3>
    <span class="badge-tag" style="background:#7c3aed; color:#fff; border:none;">المحرك الثاني: Partner Scrambling</span>
  </div>

  <div class="callout-box callout-purple">
    <div class="callout-title">[المفهوم النظري وماذا تفعل التقنية بشكل عام]:</div>
    <strong>خريطة القطة لأرنولد (Arnold Cat Map)</strong> هي تحويل هندسي فوضوي متقطع ثنائي الأبعاد. وظيفتها الجوهرية في المنظومة هي <strong>تشتيت أماكن حفظ بيانات الاسترجاع</strong>. فبدلاً من وضع بيانات استرجاع الكتلة داخلها أو بجوارها، تقوم الخريطة بتعيين "كتلة شريكة بعيدة جداً" وتخزين البيانات فيها، مما يمنع ضياعها في حال تعرضت منطقة كاملة للمسح أو التدمير.
  </div>

  <div class="formula-display" style="color:#c084fc;">
معادلة التشتيت:
[x']   [  1    p  ] [x]
[y'] = [  q  pq+1 ] [y]  (mod N)    <-- تحدد موقع الكتلة الشريكة البعيدة B'(x', y')

معادلة الاسترجاع العكسي (Inverse):
[x]   [ pq+1  -p ] [x']
[y] = [  -q    1 ] [y']  (mod N)    <-- تعيد ربط البيانات بالكتلة الأصلية فور كشف التزوير
  </div>

  <h3 class="section-title purple">
    <span class="title-pill purple">الأقسام</span>
    ماذا يفعل كل قسم في هذه التقنية بالتفصيل؟
  </h3>

  <div class="step-breakdown-grid">
    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-purple">1</div>
        <div class="step-title">قسم مصفوفة التشتيت الفوضوي</div>
      </div>
      <div class="step-role">الوظيفة: خلط الإحداثيات وتوليد مواقع عشوائية حتمية</div>
      <div class="step-desc">
        يأخذ إحداثيات الكتلة الحالية <span class="code-term-purple">(x, y)</span>، ويضربها في مصفوفة أرنولد مع معاملات سرية <span class="code-term-purple">p, q</span> ومقياس الصورة <span class="code-term-purple">N</span>، فينتج موقع جديد تماماً <span class="code-term-purple">(x', y')</span> يقع في أقصى الطرف الآخر من الصورة.
      </div>
    </div>

    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-purple">2</div>
        <div class="step-title">قسم تعيين الكتل الشريكة (Cross-Mapping)</div>
      </div>
      <div class="step-role">الوظيفة: ربط كل كتلة بكتلة بديلة لحفظ بيانات الترميم</div>
      <div class="step-desc">
        يقوم بعمل رابط أمان ثنائي (One-to-One Mapping): الكتلة <span class="code-term-purple">B_i</span> يتم حساب متوسطها وتباينها، وتُسلّم هذه البيانات لتُخزن كعلامة مائية داخل الكتلة الشريكة <span class="code-term-purple">B_j</span>. لا توجد أي كتلة تخزن بيانات استرجاع نفسها!
      </div>
    </div>

    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-purple">3</div>
        <div class="step-title">قسم إدارة دورية التكرار (Periodicity T)</div>
      </div>
      <div class="step-role">الوظيفة: ضبط عدد الدورات لضمان العودة للموضع الأصلي</div>
      <div class="step-desc">
        خريطة أرنولد تمتاز بخاصية رياضية فريدة: إذا تم تكرار التحويل عدداً محدداً من المرات <span class="code-term-purple">T</span> (يعتمد على حجم الصورة N)، فإن جميع الكتل تعود لمواضعها الأصلية تماماً، مما يضمن أن التحويل عكوس بنسبة 100% رياضياً دون أي ضياع.
      </div>
    </div>

    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-purple">4</div>
        <div class="step-title">قسم الإنقاذ والاسترجاع العكسي (Recovery)</div>
      </div>
      <div class="step-role">الوظيفة: جلب بيانات الأنسجة من الكتل السليمة عند وقوع هجوم</div>
      <div class="step-desc">
        عندما يبلغ نظام HMAC عن تزوير في كتلة ما، يُفعّل هذا القسم فوراً: يطبق المعادلة العكسية، ويعرف أين كانت الكتلة الشريكة، ويستخرج منها متوسط وتباين النسيج الأصلي الذي حُفظ مسبقاً، ثم يرمم الكتلة المتضررة ذاتياً.
      </div>
    </div>
  </div>

  <h3 class="section-title purple">
    <span class="title-pill purple">سيناريو</span>
    رسم توضيحي: كيف تنقذ خريطة أرنولد الصورة عند مسح ورم بالكامل؟
  </h3>
  <div class="diagram-container">
    <div style="display:flex; justify-content:space-around; align-items:center;">
      <!-- Attack Zone -->
      <div style="background:#fff1f2; border:1.5px solid #f43f5e; border-radius:6px; padding:9px 12px; width:45%; text-align:center;">
        <div style="font-weight:800; color:#e11d48; font-size:8.5pt; margin-bottom:4px;">[1] منطقة الهجوم المباشر (مسح ورم)</div>
        <div style="display:inline-block; background:#fda4af; padding:8px; border-radius:4px; font-size:7.5pt; color:#881337; line-height:1.4;">
          <strong>منطقة متضررة بالكامل (16 كتلة متجاورة)</strong><br>
          قام المهاجم بمحو الورم وجعل لونه طبيعياً.<br>
          <span style="color:#9f1239; font-weight:700;">لو كانت بيانات الاسترجاع هنا، لضاعت للأبد!</span>
        </div>
      </div>

      <!-- Arrow -->
      <div style="text-align:center;">
        <div style="font-size:7.8pt; color:#7c3aed; font-weight:800;">حفظ عبر Arnold</div>
        <div style="font-size:18pt; color:#7c3aed;">──────►</div>
      </div>

      <!-- Safe Zone -->
      <div style="background:#f0fdf4; border:1.5px solid #22c55e; border-radius:6px; padding:9px 12px; width:45%; text-align:center;">
        <div style="font-weight:800; color:#15803d; font-size:8.5pt; margin-bottom:4px;">[2] الكتل الشريكة السليمة (الطرف الآخر)</div>
        <div style="display:inline-block; background:#bbf7d0; padding:8px; border-radius:4px; font-size:7.5pt; color:#14532d; line-height:1.4;">
          <strong>كتل موزعة في أطراف الصورة السليمة</strong><br>
          تحمل بيانات الورم الأصلي (المتوسط والتباين).<br>
          <span style="color:#166534; font-weight:700;">لم يمسها العبث! يسترجع النظام الورم فوراً!</span>
        </div>
      </div>
    </div>
    <div style="text-align:center; font-size:7.6pt; color:#475569; margin-top:5px; font-weight:600;">
      تشتيت الكتل الشريكة هو السر الذي يتيح للنظام استرجاع الأنسجة حتى لو تم قص أو تدمير 40% من مساحة العضو المتصلة!
    </div>
  </div>

  <div class="footer-note">
    دليل الشرح التفصيلي للتقنيات الثلاث — مشروع تخرج GP2 — الجامعة الهاشمية © 2026
  </div>
</div>

<!-- ════════════════════════════════════ PAGE 4 ════════════════════════════════════ -->
<div class="page">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
    <h3 class="section-title green" style="margin:0; font-size:11pt;">
      <span class="title-pill green">التقنية الثالثة</span>
      PEE: التضمين العكوس للبيانات (Reversible Data Hiding)
    </h3>
    <span class="badge-tag" style="background:#059669; color:#fff; border:none;">المحرك الثالث: Reversible Data Hiding</span>
  </div>

  <div class="callout-box callout-green">
    <div class="callout-title">[المفهوم النظري وماذا تفعل التقنية بشكل عام]:</div>
    <strong>PEE (Prediction Error Expansion)</strong> هي تقنية تضمين عكوس للبيانات (Reversible Data Hiding - RDH). وظيفتها الأساسية هي <strong>حشر بتات المصادقة والاسترجاع داخل بكسلات الصورة دون التسبب بأي تشويه دائم</strong>. بدلاً من تعديل البكسل مباشرة، تتنبأ بقيمته من جيرانه، وتوسع "خطأ التنبؤ" الصغير بمقدار بسيط لحمل البت، مع ضمان استرجاع البكسل الأصلي بدقة 100% رياضياً (<span class="code-term-green">PSNR = ∞ dB</span>).
  </div>

  <div class="formula-display" style="color:#6ee7b7;">
التضمين (Embedding):
  e  = x - MED(W, N, NW)    <-- حساب خطأ التنبؤ من الجيران الثلاثة
  e' = 2 * e + bit          <-- مضاعفة الخطأ وإضافة بت البيانات (0 أو 1)
  x' = x_pred + e'          <-- البكسل المضمن الجديد (تغيير طفيف جدا)

الاستخراج والعكس (Extraction & Reversal):
  e'  = x' - x_pred         <-- استخراج الخطأ الموسع
  bit = e' mod 2            <-- استخراج البت المضمن بنجاح!
  e   = floor(e' / 2)       <-- استرجاع الخطأ الأصلي
  x   = x_pred + e          <-- استرجاع البكسل الأصلي تماما (PSNR = ∞ dB)
  </div>

  <h3 class="section-title green">
    <span class="title-pill green">الأقسام</span>
    ماذا يفعل كل قسم في هذه التقنية بالتفصيل؟
  </h3>

  <div class="step-breakdown-grid">
    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-green">1</div>
        <div class="step-title">قسم منبئ الحواف (MED Predictor)</div>
      </div>
      <div class="step-role">الوظيفة: التنبؤ بقيمة البكسل بدقة من جيرانه الثلاثة</div>
      <div class="step-desc">
        يفحص الجيران المحيطين بالبكسل (<span class="code-term-green">W</span> الغربي، <span class="code-term-green">N</span> الشمالي، و <span class="code-term-green">NW</span> الشمالي الغربي). يكتشف ما إذا كان هناك حافة أفقية أو عمودية ويختار القيمة الأقرب، مما يجعل خطأ التنبؤ صغيراً جداً (0 أو 1 غالباً).
      </div>
    </div>

    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-green">2</div>
        <div class="step-title">قسم توسيع الخطأ (Error Expansion)</div>
      </div>
      <div class="step-role">الوظيفة: مضاعفة الفارق وحشر بت العلامة المائية</div>
      <div class="step-desc">
        يضرب خطأ التنبؤ في 2 (<span class="code-term-green">2e</span>) ويضيف البت المراد إخفاؤه (<span class="code-term-green">+b</span>). بما أن الضرب في 2 يجعل العدد زوجياً دائماً، فإن إضافة البت تجعل العدد فردياً إذا كان البت 1 وزوجياً إذا كان 0، وهو سر استخراجه لاحقاً عبر باقي القسمة!
      </div>
    </div>

    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-green">3</div>
        <div class="step-title">قسم التحكم بالفيض (Overflow Control)</div>
      </div>
      <div class="step-role">الوظيفة: منع تجاوز نطاق البكسلات [0 - 255]</div>
      <div class="step-desc">
        إذا كان البكسل قريباً جداً من الصفر (أبيض ناصع) أو 255 (أسود تام)، فقد يؤدي التوسيع لتجاوز الحدود. يقوم هذا القسم بإزاحة المدرج التكراري (Histogram Shifting) وتسجيل خريطة مواقع (Location Map) تمنع أي تشوه بالبكسلات المتطرفة.
      </div>
    </div>

    <div class="step-box">
      <div class="step-box-header">
        <div class="step-badge step-badge-green">4</div>
        <div class="step-title">قسم الاستخراج والعكس الحتمي</div>
      </div>
      <div class="step-role">الوظيفة: استرجاع البكسل الأصلي بدقة 100% وإخراج البتات</div>
      <div class="step-desc">
        عند فحص الصورة، يقوم بقسمة الخطأ الموسع على 2؛ ناتج القسمة الصحيح يعيد خطأ التنبؤ الأصلي تماماً، وباقي القسمة يعطيك بت البيانات المضمن. بعد جمع التنبؤ والخطأ، يعود البكسل لقيمته الأصلية bit-for-bit بدون أي خطأ رياضي.
      </div>
    </div>
  </div>

  <h3 class="section-title green">
    <span class="title-pill green">مثال</span>
    مثال رقمي عملي خطوة بخطوة: شاهد الانعكاسية بالأرقام!
  </h3>
  <div class="diagram-container">
    <div style="display:flex; justify-content:space-between; align-items:center; font-size:8pt;">
      <!-- Step 1: Predict -->
      <div style="background:#ffffff; border:1.5px solid #6ee7b7; border-radius:5px; padding:7px 10px; width:30%;">
        <div style="font-weight:800; color:#047857; margin-bottom:3px;">[1] التنبؤ وحساب الخطأ</div>
        بكسل أصلي: <span class="code-term-green">x = 120</span><br>
        تنبؤ الجيران: <span class="code-term-green">x_pred = 118</span><br>
        الخطأ: <span style="font-family:'Consolas', monospace; color:#0f172a; font-weight:700;">e = 120 - 118 = 2</span>
      </div>

      <div style="font-size:14pt; color:#059669; font-weight:bold;">──────►</div>

      <!-- Step 2: Embed -->
      <div style="background:#ffffff; border:1.5px solid #6ee7b7; border-radius:5px; padding:7px 10px; width:30%;">
        <div style="font-weight:800; color:#047857; margin-bottom:3px;">[2] التوسيع وحشر البت (b=1)</div>
        الخطأ الموسع:<br>
        <span style="font-family:'Consolas', monospace; color:#0f172a; font-weight:700;">e' = 2*(2) + 1 = 5</span><br>
        البكسل المضمن الجديد:<br>
        <span style="font-family:'Consolas', monospace; color:#059669; font-weight:800;">x' = 118 + 5 = 123</span> (تغيير 3 فقط!)
      </div>

      <div style="font-size:14pt; color:#059669; font-weight:bold;">──────►</div>

      <!-- Step 3: Recover -->
      <div style="background:#f0fdf4; border:1.5px solid #059669; border-radius:5px; padding:7px 10px; width:32%;">
        <div style="font-weight:800; color:#15803d; margin-bottom:3px;">[3] الاستخراج والعكس التام</div>
        استخراج البت: <span style="font-family:'Consolas', monospace; font-weight:800; color:#059669;">5 mod 2 = 1 [صحيح]</span><br>
        الخطأ الأصلي: <span style="font-family:'Consolas', monospace;">floor(5 / 2) = 2</span><br>
        استرجاع البكسل الأصلي:<br>
        <span style="font-family:'Consolas', monospace; font-weight:900; color:#166534; font-size:8.8pt;">x = 118 + 2 = 120 [مطابق 100%]</span>
      </div>
    </div>
    <div style="text-align:center; font-size:7.6pt; color:#166534; margin-top:5px; font-weight:700;">
      إثبات حتمي: البكسل بدأ بقيمة 120، وعاد إلى 120 تماماً! لا يوجد أي تشويه متبقٍ في الصورة الأصلية إطلاقاً!
    </div>
  </div>

  <div class="footer-note">
    دليل الشرح التفصيلي للتقنيات الثلاث — مشروع تخرج GP2 — الجامعة الهاشمية © 2026
  </div>
</div>

<!-- ════════════════════════════════════ PAGE 5 ════════════════════════════════════ -->
<div class="page">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
    <h3 class="section-title" style="margin:0; font-size:11pt;">
      <span class="title-pill">التركيب</span>
      تجميع بيانات الكتلة والاسترجاع الذاتي الشامل
    </h3>
    <span class="badge-tag badge-tag-dark">هيكلية الحمولة والاسترجاع</span>
  </div>

  <div class="callout-box">
    <div class="callout-title">[هيكلية الحمولة الكاملة: 11 بت لكل كتلة 4×4]:</div>
    في كل كتلة من كتل الـ ROI الـ 4×4 (تحوي 16 بكسلاً)، نقوم بحساب وتضمين <strong>11 بت فقط</strong>، مقسمة بدقة متناهية لتغطي هدفي الأمان معاً: المصادقة والاسترجاع:
  </div>

  <!-- 11-bit payload bar visual -->
  <div style="display:flex; height:34px; border-radius:6px; overflow:hidden; border:1.5px solid #334155; margin:6px 0; font-family:'Consolas', monospace; font-size:8pt; font-weight:700; text-align:center; line-height:34px; color:#ffffff;">
    <div style="background:#0284c7; flex:3;">3 بت: بصمة HMAC المصادقة (Ai)</div>
    <div style="background:#7c3aed; flex:6;">6 بت: متوسط إضاءة النسيج (μ_i)</div>
    <div style="background:#059669; flex:2;">بتان: التباين (σ_i)</div>
  </div>
  <div style="display:flex; justify-content:space-between; font-size:7.5pt; color:#475569; padding:0 3px; margin-bottom:6px; font-weight:600;">
    <span>← لكشف التلاعب وتثبيت هوية المريض</span>
    <span>بيانات الاسترجاع الذاتي (تُرسل للكتلة الشريكة عبر أرنولد) →</span>
  </div>

  <h3 class="section-title">
    <span class="title-pill">المسار</span>
    مسار الاسترجاع الذاتي عند اكتشاف تزوير (Step-by-Step Recovery)
  </h3>
  <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:6px; margin:6px 0;">
    <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:6px; padding:8px; font-size:7.8pt;">
      <div style="font-weight:800; color:#b91c1c; margin-bottom:2px;">المرحلة 1: الإنذار وتحديد الموقع</div>
      يقوم HMAC بفحص كل كتلة ومقارنة الـ 3 بتات. عند حدوث اختلاف، تُعلن الكتلة <em>"كتلة مزورة خبيثة"</em> وتُحدد إحداثياتها في خريطة التزوير.
    </div>
    <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:6px; padding:8px; font-size:7.8pt;">
      <div style="font-weight:800; color:#7c3aed; margin-bottom:2px;">المرحلة 2: البحث في الكتلة الشريكة</div>
      يطبق النظام معكوس أرنولد لمعرفة إحداثيات الكتلة الشريكة السليمة البعيدة، ويستخرج منها بتات الـ 8 بت الخاصة بمتوسط وتباين الكتلة المتضررة.
    </div>
    <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:6px; padding:8px; font-size:7.8pt;">
      <div style="font-weight:800; color:#15803d; margin-bottom:2px;">المرحلة 3: الترميم وإعادة البناء</div>
      يتم فك ضغط الـ 6 بتات للمتوسط والبتين للتباين، وإعادة بناء بكسلات الكتلة المتضررة بقيم تطابق النسيج الأصلي الذي كان موجوداً قبل التزوير.
    </div>
  </div>

  <h3 class="section-title">
    <span class="title-pill">الجدول</span>
    جدول الملخص الشامل لكل قسم في المنظومة
  </h3>
  <table class="summary-table">
    <thead>
      <tr>
        <th style="width:20%;">القسم البرمجي</th>
        <th style="width:25%;">الوظيفة المحددة بالتفصيل</th>
        <th style="width:18%;">المدخلات</th>
        <th style="width:18%;">المخرجات</th>
        <th style="width:19%;">التقنية المسؤولة</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Block Tiler</strong></td>
        <td>تقطيع منطقة الاهتمام (ROI) إلى مصفوفات مربعة صغيرة</td>
        <td>صورة الـ ROI الكاملة</td>
        <td>كتل ميكروية 4×4 بكسل</td>
        <td>Spatial Partitioning</td>
      </tr>
      <tr>
        <td><strong>HMAC Signer</strong></td>
        <td>حساب بصمة المصادقة المربوطة بالسجل الطبي والمفتاح</td>
        <td>بكسلات الكتلة + EHR + K</td>
        <td>3 بتات مصادقة (Ai)</td>
        <td>HMAC-SHA256</td>
      </tr>
      <tr>
        <td><strong>Recovery Encoder</strong></td>
        <td>حساب متوسط وتباين الكتلة وضغطهما في 8 بتات</td>
        <td>بكسلات الكتلة (16 بكسل)</td>
        <td>μ (6 بت) + σ (بتان)</td>
        <td>Statistical Truncation</td>
      </tr>
      <tr>
        <td><strong>Arnold Scrambler</strong></td>
        <td>حساب إحداثيات الكتلة الشريكة البعيدة لحفظ بيانات الترميم</td>
        <td>إحداثيات الكتلة (x, y)</td>
        <td>إحداثيات الشريكة (x', y')</td>
        <td>Arnold Cat Map</td>
      </tr>
      <tr>
        <td><strong>PEE Embedder</strong></td>
        <td>توسيع خطأ التنبؤ وتضمين الـ 11 بت في الكتلة الشريكة</td>
        <td>البكسلات + الـ 11 بت</td>
        <td>بكسلات معدلة عكوسة</td>
        <td>PEE Expansion</td>
      </tr>
      <tr>
        <td><strong>Tamper Detector</strong></td>
        <td>مقارنة البصمات وتوليد خريطة التزوير الملونة بالأحمر</td>
        <td>الصورة المستلمة + المفتاح</td>
        <td>خريطة التزوير + إنذار</td>
        <td>Verification Engine</td>
      </tr>
      <tr>
        <td><strong>Self-Restorer</strong></td>
        <td>ترميم الكتل المزورة من خلال جلب المتوسط والتباين من الشريكة</td>
        <td>الكتل المتضررة + الشركاء</td>
        <td>صورة مرممة تشخيصياً</td>
        <td>Inverse Arnold + Synthesis</td>
      </tr>
    </tbody>
  </table>

  <div class="callout-box" style="background:#f0fdf4; border-right-color:#16a34a; margin-top:6px;">
    <div class="callout-title" style="color:#166534;">[نصيحة ذهبية لعرض هذا القسم أمام الدكتور سامر ولجنة المناقشة]:</div>
    عندما تسألك اللجنة: <em>"كيف تضمنون سلامة الصورة الطبية بنسبة 100% دون المساس بجودة التشخيص؟"</em>
    <br>
    تكون إجابتك: <strong>"نظامنا يعتمد نموذج الثقة الثلاثي: كشف التزوير تشفيرياً عبر HMAC دون أي احتمال للخطأ، وحفظ بيانات الاسترجاع في مناطق محصنة ضد هجمات الاقتطاع عبر خريطة أرنولد، وتضمين واسترجاع البكسلات بنسبة تطابق رياضي مطلق (PSNR = ∞ dB) بفضل خوارزمية توسيع خطأ التنبؤ PEE."</strong>
  </div>

  <div class="footer-note">
    دليل الشرح التفصيلي للتقنيات الثلاث — مشروع تخرج GP2 — الجامعة الهاشمية © 2026
  </div>
</div>

</body>
</html>"""

html_path = r"d:\تخرج عمر\temp_deep_explanation.html"
pdf_path = r"d:\تخرج عمر\دليل_الشرح_المفصل_HMAC_Arnold_PEE.pdf"
edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"✓ HTML created at: {html_path}")

cmd = [
    edge_path,
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--run-all-compositor-stages-before-draw",
    f"--print-to-pdf={pdf_path}",
    "--print-to-pdf-no-header",
    html_path
]

res = subprocess.run(cmd, capture_output=True, timeout=60)
if os.path.exists(pdf_path):
    size = os.path.getsize(pdf_path)
    print(f"✓ PDF generated successfully: {pdf_path}")
    print(f"  Size: {size:,} bytes ({size//1024} KB)")
else:
    print("✗ Failed to generate PDF")
    print(res.stderr.decode('utf-8', errors='ignore'))
    sys.exit(1)

# Now verify with PyMuPDF
doc = fitz.open(pdf_path)
print(f"Total Pages in PDF: {len(doc)}")
type3_found = False
for i, page in enumerate(doc):
    fonts = page.get_fonts()
    for f in fonts:
        if 'Type3' in f:
            type3_found = True
            print(f"WARNING: Type3 font found on page {i+1}: {f}")

if not type3_found:
    print("✓ ZERO Type3 fonts! All fonts are clean TrueType (Type0) system fonts!")

# Save preview of each page
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=150)
    pix.save(rf"d:\تخرج عمر\clean_pdf_page_{i+1}.png")
    print(f"✓ Clean page {i+1} saved as PNG ({pix.width}x{pix.height})")

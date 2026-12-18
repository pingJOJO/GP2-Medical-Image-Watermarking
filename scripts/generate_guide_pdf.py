# -*- coding: utf-8 -*-
"""
Script to generate the polished GP2 guide PDF with clean mathematical typography.
"""
import os
import subprocess
import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

html_content = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>GP2 - Secure Medical Image Watermarking - دليل المشروع الشامل وخارطة الطريق</title>
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&family=Tajawal:wght@400;500;700;800&family=Fira+Code:wght@400;500;600&display=swap');

    @page {
        size: A4;
        margin: 14mm 12mm 14mm 12mm;
        @bottom-left {
            content: "مشروع تخرج GP2 • د. سامر خصاونة • إعداد: عمر";
            font-family: 'Cairo', sans-serif;
            font-size: 8pt;
            color: #64748b;
        }
        @bottom-right {
            content: "صفحة " counter(page);
            font-family: 'Cairo', sans-serif;
            font-size: 8pt;
            color: #64748b;
        }
    }

    * {
        box-sizing: border-box;
        -webkit-print-color-adjust: exact !important;
        print-color-adjust: exact !important;
    }

    body {
        font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif;
        color: #1e293b;
        background-color: #ffffff;
        line-height: 1.55;
        font-size: 9.8pt;
        margin: 0;
        padding: 0;
    }

    .cover-page {
        page-break-after: always;
        break-after: page;
        min-height: 92vh;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        text-align: center;
        padding: 30px 15px 15px 15px;
    }

    .cover-badge {
        display: inline-block;
        background: linear-gradient(135deg, #0d9488, #0284c7);
        color: white;
        padding: 5px 18px;
        border-radius: 30px;
        font-size: 10.5pt;
        font-weight: 700;
        margin-bottom: 20px;
        box-shadow: 0 4px 12px rgba(13, 148, 136, 0.2);
    }

    .cover-title {
        font-size: 24pt;
        font-weight: 900;
        color: #0f172a;
        line-height: 1.35;
        margin-bottom: 10px;
    }

    .cover-subtitle-en {
        font-size: 13pt;
        font-weight: 700;
        color: #0284c7;
        direction: ltr;
        display: block;
        margin-bottom: 18px;
        font-family: 'Segoe UI', sans-serif;
    }

    .cover-desc {
        font-size: 11pt;
        color: #475569;
        max-width: 650px;
        margin: 0 auto 25px auto;
        line-height: 1.65;
    }

    .cover-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 15px;
        max-width: 620px;
        margin: 0 auto 25px auto;
        text-align: right;
    }

    .meta-box {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-right: 4px solid #0284c7;
        border-radius: 8px;
        padding: 12px 16px;
    }
    .meta-box.teal { border-right-color: #0d9488; }

    .meta-label {
        font-size: 8.5pt;
        color: #64748b;
        font-weight: 600;
    }
    .meta-val {
        font-size: 11pt;
        color: #0f172a;
        font-weight: 800;
        margin-top: 2px;
    }

    .cover-footer {
        font-size: 9pt;
        color: #94a3b8;
        border-top: 1px solid #e2e8f0;
        padding-top: 12px;
    }

    /* Section Headers */
    h1 {
        font-size: 15pt;
        color: #0369a1;
        border-bottom: 2px solid #0284c7;
        padding-bottom: 5px;
        margin-top: 18px;
        margin-bottom: 10px;
        page-break-after: avoid;
        break-after: avoid;
    }

    h2 {
        font-size: 12pt;
        color: #0f172a;
        background: #f1f5f9;
        padding: 5px 12px;
        border-right: 3.5px solid #0d9488;
        border-radius: 4px;
        margin-top: 14px;
        margin-bottom: 8px;
        page-break-after: avoid;
        break-after: avoid;
    }

    h3 {
        font-size: 10.5pt;
        color: #1e293b;
        margin-top: 10px;
        margin-bottom: 5px;
        page-break-after: avoid;
        break-after: avoid;
    }

    p {
        margin: 0 0 8px 0;
        text-align: justify;
    }

    /* Cards, Alerts, Avoid Breaks */
    .card, .alert, table, pre, .diagram-box {
        page-break-inside: avoid;
        break-inside: avoid;
    }

    .card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 10px 14px;
        margin-bottom: 10px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.03);
    }

    .alert {
        padding: 10px 14px;
        border-radius: 6px;
        margin-bottom: 10px;
        font-size: 9.5pt;
    }

    .alert-info {
        background-color: #f0f9ff;
        border: 1px solid #bae6fd;
        border-right: 4px solid #0284c7;
        color: #0369a1;
    }

    .alert-warning {
        background-color: #fffbeb;
        border: 1px solid #fde68a;
        border-right: 4px solid #f59e0b;
        color: #92400e;
    }

    .alert-success {
        background-color: #f0fdf4;
        border: 1px solid #bbf7d0;
        border-right: 4px solid #10b981;
        color: #065f46;
    }

    .alert-danger {
        background-color: #fef2f2;
        border: 1px solid #fecaca;
        border-right: 4px solid #ef4444;
        color: #991b1b;
    }

    /* Tables */
    table {
        width: 100%;
        border-collapse: collapse;
        margin: 10px 0 14px 0;
        font-size: 9pt;
    }

    th, td {
        border: 1px solid #cbd5e1;
        padding: 6px 8px;
        text-align: right;
    }

    th {
        background-color: #0f172a;
        color: #ffffff;
        font-weight: 700;
    }

    tr:nth-child(even) td {
        background-color: #f8fafc;
    }

    td.center, th.center { text-align: center; }

    /* Badges */
    .badge {
        display: inline-block;
        padding: 1px 6px;
        border-radius: 4px;
        font-size: 8pt;
        font-weight: 700;
    }
    .badge-teal { background: #ccfbf1; color: #0f766e; }
    .badge-blue { background: #e0f2fe; color: #0369a1; }
    .badge-amber { background: #fef3c7; color: #b45309; }
    .badge-red { background: #fee2e2; color: #b91c1c; }
    .badge-green { background: #dcfce7; color: #15803d; }

    /* Code */
    code {
        font-family: 'Fira Code', Consolas, monospace;
        font-size: 8.5pt;
        background-color: #f1f5f9;
        padding: 1px 4px;
        border-radius: 3px;
        direction: ltr;
        display: inline-block;
    }

    pre {
        background: #0f172a;
        color: #e2e8f0;
        padding: 10px 14px;
        border-radius: 6px;
        direction: ltr;
        text-align: left;
        font-family: 'Fira Code', Consolas, monospace;
        font-size: 8pt;
        line-height: 1.45;
        margin: 8px 0 12px 0;
    }

    pre .comment { color: #64748b; font-style: italic; }
    pre .keyword { color: #38bdf8; font-weight: bold; }
    pre .string { color: #4ade80; }
    pre .func { color: #fbbf24; }

    ul, ol {
        margin: 4px 0 8px 20px;
        padding: 0;
    }

    li { margin-bottom: 4px; }

    .diagram-box {
        background: #f8fafc;
        border: 1px dashed #94a3b8;
        border-radius: 8px;
        padding: 12px;
        margin: 10px 0;
        text-align: center;
    }

    .step-chain {
        display: flex;
        justify-content: space-around;
        align-items: center;
        gap: 6px;
        margin-top: 8px;
    }

    .step-item {
        background: #ffffff;
        border: 1px solid #0284c7;
        border-radius: 6px;
        padding: 6px 8px;
        flex: 1;
        font-size: 8pt;
        font-weight: 700;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }

    .step-arrow {
        color: #0284c7;
        font-size: 12pt;
        font-weight: bold;
    }
</style>
</head>
<body>

<!-- ================= COVER PAGE ================= -->
<div class="cover-page">
    <div>
        <div class="cover-badge">وثيقة التحليل الهندسي وخطة الإنجاز الشاملة • GP2</div>
        <div class="cover-title">مشروع تخرج: نظام العلامات المائية الآمن للصور الطبية لحماية البيانات وتوثيق هوية المرضى</div>
        <span class="cover-subtitle-en">Secure Medical Image Watermarking for Patient Authentication and Data Protection</span>
        <p class="cover-desc">
            دراسة تفصيلية متقدمة تفكك ورقة المشروع، تقيم المنهجية ثلاثية الطبقات (Multi-Layer Architecture)، تصحح التناقضات والثغرات الهندسية، وتقدم خارطة طريق برمجية متكاملة تحقق متطلبات الدكتور سامر خصاونة بأعلى جودة أكاديمية وتطبيقية.
        </p>
    </div>

    <div class="cover-grid">
        <div class="meta-box">
            <div class="meta-label">المشرف الأكاديمي</div>
            <div class="meta-val">د. سامر خصاونة (Dr. Samer Khasawneh)</div>
        </div>
        <div class="meta-box teal">
            <div class="meta-label">المرحلة الدراسية</div>
            <div class="meta-val">مشروع التخرج 2 (GP2)</div>
        </div>
        <div class="meta-box teal">
            <div class="meta-label">إعداد الطالب</div>
            <div class="meta-val">عمر (Omar)</div>
        </div>
        <div class="meta-box">
            <div class="meta-label">تاريخ الإصدار</div>
            <div class="meta-val">أكتوبر 2026 • النسخة المعتمدة 1.0</div>
        </div>
    </div>

    <div class="cover-footer">
        مرجع استراتيجي يربط بين المتطلبات النظرية في الورقة والخطوات البرمجية التنفيذية، مع مصفوفات المقارنة وأكواد بايثون النموذجية.
    </div>
</div>

<!-- ================= SECTION 1: OVERVIEW & THREAT MODEL ================= -->
<div>
    <h1>1. الإطار العام للمشروع ونموذج التهديدات الأمنية</h1>
    
    <h2>1.1 السياق السريري وأهمية المشكلة</h2>
    <p>
        تُعد الصور الطبية الرقمية (مثل صور الرنين المغناطيسي <b>MRI</b>، والتصوير المقطعي <b>CT</b>، والأشعة السينية <b>X-Ray</b>) العمود الفقري للتشخيص السريري والتخطيط الجراحي. ومع شيوع أنظمة الأرشفة والتداول (PACS) والطب الاتصالي (Telemedicine)، باتت هذه الوسائط عرضة لثلاثة مخاطر أمنية رئيسية حددها المشرف:
    </p>

    <div class="card">
        <ol style="margin-right: 15px;">
            <li><b>الإفشاء غير المصرح به للبيانات (Unauthorized Disclosure):</b> انتهاك سرية المريض وهويته وبياناته الحساسة المحمية بموجب معايير HIPAA و GDPR.</li>
            <li><b>التلاعب والتزوير الخبيث (Malicious Tampering):</b> التعديل المتعمد على الصورة (مثل إخفاء ورم سرطاني أو إضافة كسر مصطنع)، مما يقود لتشخيص خاطئ مميت أو احتيال تأميني.</li>
            <li><b>تبديل وخلط الهويات (Misidentification):</b> انفصال بيانات المريض عن صورته الطبية، مما يؤدي لعلاج مريض ببيانات مريض آخر.</li>
        </ol>
    </div>

    <h2>1.2 المعادلة الصعبة: الحماية بدون أدنى تشويه تشخيصي (Zero-Clinical Degradation)</h2>
    <p>
        في الصور التقليدية يُقبل تشويه طفيف بالبكسلات (Noise) مقابل إخفاء علامة مائية. أما في الصور الطبية، <b>فأي تغيير طفيف على بكسلات المنطقة التشخيصية (ROI) قد يُفسَّر كآفة مرضية أو ورم خبيث</b>. من هنا تنبع ضرورة بناء نظام يجمع بين: توثيق الهوية، كشف التلاعب بدقة، الانعكاسية التامة (Lossless Reversibility) عند السلامة، واسترجاع الأجزاء المتضررة عند التلاعب.
    </p>

    <h2>1.3 المنهجية المعمارية ثلاثية الطبقات (High-Level Architecture)</h2>
    <table>
        <thead>
            <tr>
                <th style="width: 20%;">الطبقة</th>
                <th style="width: 28%;">الهدف الوظيفي</th>
                <th style="width: 24%;">مكان التخزين</th>
                <th style="width: 28%;">الخاصية الفيزيائية الأهم</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><b>1. Zero Watermark</b></td>
                <td>توثيق هوية المريض والملكية</td>
                <td>قاعدة بيانات آمنة (خارج الصورة)</td>
                <td>مقاومة فائقة للتشويش والضغط (Robustness) دون تعديل بكسل واحد.</td>
            </tr>
            <tr>
                <td><b>2. Integrity Protection</b></td>
                <td>كشف وتحديد موضع التلاعب</td>
                <td>المنطقة التشخيصية (ROI)</td>
                <td>انعكاسية تامة (Reversible / Lossless) عند ثبوت سلامة الصورة.</td>
            </tr>
            <tr>
                <td><b>3. Recovery Layer</b></td>
                <td>استرجاع التلف + هوية احتياطية</td>
                <td>المنطقة غير التشخيصية (RONI)</td>
                <td>سعة تضمين عالية (High Capacity) لا تؤثر على التشخيص السريري.</td>
            </tr>
        </tbody>
    </table>
</div>

<!-- ================= SECTION 2: LAYER 1 ANALYSIS ================= -->
<div>
    <h1>2. التشريح الفني للطبقة الأولى (The Zero-Watermark Layer)</h1>

    <h2>2.1 المفهوم وآلية العمل الرياضية</h2>
    <p>
        تعتمد العلامة المائية الصفرية (Zero-Watermarking) على استخراج <b>بصمة رياضية ثابتة (Invariant Features)</b> تمثل الهيكل العميق للصورة دون تعديل أي بكسل، ثم دمجها عبر عملية حصرية (XOR أو Secure Hash) مع معرف المريض (Patient ID/Logo)، وتخزين المفتاح الناتج في قاعدة بيانات آمنة.
    </p>
    <p>
        <b>عند التحقق:</b> يُعاد استخراج البصمة من الصورة المستلمة وتطبيق المفتاح المخزن لاستخراج هوية المريض؛ وإذا تطابقت بنسبة عالية (معامل الارتباط القياسي NC ≥ 0.95)، تُعلن الصورة أصيلة وتعود للمريض ذاته حتى لو تعرضت لضغط JPEG أو تشويش عابر.
    </p>

    <h2>2.2 دراسة مقارنة للتقنيات المقترحة (إجابة مهمة المشرف الأولى)</h2>
    <table>
        <thead>
            <tr>
                <th>التقنية</th>
                <th>متطلبات التدريب</th>
                <th>سرعة التنفيذ</th>
                <th>مقاومة الضغط والتشويش</th>
                <th>التعقيد الحسابي</th>
                <th>التقييم لمشروع GP2</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><b>DWT + DCT</b></td>
                <td><span class="badge badge-green">معدومة (حتمية)</span></td>
                <td><span class="badge badge-green">فائقة (&lt;0.05 ث)</span></td>
                <td><span class="badge badge-green">ممتازة ضد JPEG وNoise</span></td>
                <td>منخفض جداً</td>
                <td><b>الخيار الأمثل والموصى به بقوة</b></td>
            </tr>
            <tr>
                <td><b>DWT + SVD</b></td>
                <td><span class="badge badge-green">معدومة (حتمية)</span></td>
                <td><span class="badge badge-green">سريعة جداً</span></td>
                <td><span class="badge badge-teal">عالية جداً (خاصة للتدوير)</span></td>
                <td>منخفض - متوسط</td>
                <td><b>بديل ممتاز جداً (خيار ثانٍ)</b></td>
            </tr>
            <tr>
                <td><b>DTCWT + DCT</b></td>
                <td><span class="badge badge-green">معدومة</span></td>
                <td><span class="badge badge-amber">متوسطة</span></td>
                <td><span class="badge badge-teal">فائقة ضد الإزاحة</span></td>
                <td>متوسط - مرتفع</td>
                <td>قوية ولكنها تتطلب مكتبات معقدة</td>
            </tr>
            <tr>
                <td><b>NSCT / Contourlet</b></td>
                <td><span class="badge badge-green">معدومة</span></td>
                <td><span class="badge badge-red">بطيئة نسبياً</span></td>
                <td><span class="badge badge-teal">ممتازة للحواف المنحنية</span></td>
                <td>مرتفع حسابياً</td>
                <td>تعقيد إضافي لا يبرر فارق الأداء</td>
            </tr>
            <tr>
                <td><b>LBP / Gradient</b></td>
                <td><span class="badge badge-green">معدومة</span></td>
                <td><span class="badge badge-green">فائقة</span></td>
                <td><span class="badge badge-amber">ضعيفة ضد التشويش القوي</span></td>
                <td>منخفض جداً</td>
                <td>غير مناسبة لبيئة طبية عالية التشويش</td>
            </tr>
            <tr>
                <td><b>Deep CNN (AI)</b></td>
                <td><span class="badge badge-red">عالية (تحتاج Dataset)</span></td>
                <td><span class="badge badge-amber">متوسطة (تحتاج GPU)</span></td>
                <td><span class="badge badge-teal">فائقة ومتقدمة</span></td>
                <td>مرتفع ومعتمد على العتاد</td>
                <td>تزيد تعقيد المشروع ومخاطر Overfitting</td>
            </tr>
        </tbody>
    </table>

    <div class="alert alert-success">
        <b>القرار الهندسي الموصى به:</b> اعتماد <b>DWT + DCT</b> (Discrete Wavelet + Discrete Cosine Transform).<br>
        تحويل DWT يفصل الصورة لنطاقات ترددية، ويحتفظ النطاق التقريبي <code>LL</code> بالهيكل الأساسي الثابت، بينما يركز DCT الطاقة في الترددات المنخفضة المقاومة للضغط والتشويش الجاوسي. كما أنها خوارزمية رياضية دقيقة لا تتطلب تدريب شبكات عصبونية، مما يجنبك مخاطر ندرة البيانات الطبية.
    </div>
</div>

<!-- ================= SECTION 3: LAYER 2 ANALYSIS ================= -->
<div>
    <h1>3. التشريح الفني للطبقة الثانية (The Integrity Protection Layer)</h1>

    <h2>3.1 الهدف وتقسيم الصورة (ROI vs RONI Segmentation)</h2>
    <p>
        حماية التكامل السريري تبدأ بفصل الصورة الطبية إلى <b>ROI</b> (المنطقة الحيوية للتشخيص) و <b>RONI</b> (الخلفية أو الأنسجة المحيطة غير التشخيصية).
    </p>

    <h2>3.2 توليد الختم الذكي المتسلسل (Chained Block-based Seal Generation)</h2>
    <p>
        يتم تقسيم الـ ROI إلى كتل صغيرة متساوية (4×4 بكسل). لكل كتلة يتم حساب ختم مشفر بربط أربعة عناصر حيوية:
    </p>
    <div class="card" style="text-align: center;">
        <span style="font-weight: 800; color: #0284c7; font-size: 10.5pt; direction: ltr; display: inline-block;">
            Seal_i = Hash( Position(x_i, y_i) || Seal_{i-1} || Study_ID || MSBs(Block_i) )
        </span>
        <ul style="text-align: right; margin-top: 8px; font-size: 9pt;">
            <li><b>موقع الكتلة (x, y):</b> يمنع هجمات نقل الكتل داخل نفس الصورة (Copy-Move Attack).</li>
            <li><b>ختم الكتلة السابقة (Adjacent Seal):</b> ربط تسلسلي (Block Chaining)؛ العبث بأي بلوك يكسر السلسلة اللاحقة ويمنع إعادة الترتيب (Block Shuffling).</li>
            <li><b>معرف الفحص (Image Study ID):</b> يمنع استبدال كتل من صور فحص أخرى لنفس المريض أو لمرضى آخرين (Collage Attack).</li>
            <li><b>البتات الأكثر أهمية (MSBs):</b> توليد بصمة لمحتوى الكتلة الفعلي.</li>
        </ul>
    </div>

    <h2>3.3 التضمين الانعكاسي (Reversible Data Hiding - RDH) وكشف التلاعب</h2>
    <div class="card">
        <h3>خوارزمية توسيع خطأ التنبؤ (Prediction Error Expansion - PEE)</h3>
        <p>
            تتنبأ PEE بقيمة البكسل <i>x</i> استناداً إلى جيرانه المحيطين لتوليد القيمة المتوقعة <i>x̂</i>، ويكون خطأ التنبؤ <code>e = x - x̂</code>.<br>
            يتم تضمين بت الختم <i>b</i> بتوسيع الخطأ: <code>e' = 2e + b</code>، والبكسل المعدل الناتج هو: <code>x' = x̂ + e'</code>.<br>
            <b>عند التحقق:</b> يُستخرج البت عبر: <code>b = e' mod 2</code>، ويُستعاد البكسل الأصلي بدقة 100% وبلا أي فقد: <code>x = x̂ + ⌊e'/2⌋</code>.
        </p>
        <p style="margin-bottom: 0;">
            <b>آلية كشف التلاعب (Tamper Localization):</b> يُعاد حساب الختم ومقارنته بالمستخرج؛ إذا تطابقت كافة البلوكات تُعلن الصورة أصلية (Genuine) وتُحذف الأختام تماماً. وإذا اختلف أي بلوك، يُوسم فوراً ككتلة متلاعب بها (Tampered Block) برسم قناع ملون يحدد موقعه بدقة.
        </p>
    </div>
</div>

<!-- ================= SECTION 4: LAYER 3 & AUDIT ================= -->
<div>
    <h1>4. التشريح الفني للطبقة الثالثة والتدقيق المنهجي الشامل</h1>

    <h2>4.1 دور الطبقة الثالثة (The Recovery Layer)</h2>
    <p>
        تُخزن بيانات هذه الطبقة حصراً داخل منطقة <b>RONI</b>، وتخدم وظيفتين حيويتين: حمل نسخة قوية واحتياطية من هوية المريض داخل الصورة مباشرة (In-band Patient ID)، وتخزين بيانات ترميم الـ ROI في حال كشفت الطبقة الثانية عن حدوث تلاعب.
    </p>

    <h2>4.2 التدقيق المنهجي والنقدي لمتطلبات المشرف (Double-Check Consistency)</h2>
    <div class="alert alert-danger">
        <b>1. التصحيح الطباعي لاسم الطبقة:</b> ورد في الوثيقة <i>"The third layer is the recover0079 layer"</i>، والتسمية المعتمدة هي <b>The Recovery Layer</b> (رقم 0079 ناتج عن خلل في ترميز الخطوط).
    </div>

    <div class="alert alert-warning">
        <b>2. إشكالية التشفير باستخدام XOR المنفرد (Weak Encryption):</b> الـ XOR بمفرده بمفتاح ثابت هش ومعرض للكسر. <b>التصحيح الموصى به:</b> استخدام تشفير فوضوي (Chaotic Stream Cipher مثل 1D Logistic Map أو Henon Map) لتوليد تدفق مفاتيح ديناميكي شبه عشوائي قبل تطبيق الـ XOR.
    </div>

    <div class="alert alert-warning">
        <b>3. حتمية التوزيع الفوضوي للبلوكات (Block Mapping Requirement):</b> إذا خُزنت بيانات استرجاع بلوك الـ ROI في نفس الموقع المقابل له في الـ RONI وتعرّضت زاوية من الصورة للقص، ستضيع بيانات الاسترجاع بالتزامن مع تلف الأصل! <b>التصحيح الموصى به:</b> تطبيق دالة خلط فوضوية (Arnold's Cat Map) لبعثرة وتوزيع بيانات استرجاع بلوكات الـ ROI في مواقع متباعدة ومعاكسة داخل الـ RONI.
    </div>

    <div class="alert alert-info">
        <b>4. حسابات سعة التضمين (Capacity vs Distortion):</b> تخزين المتوسط اللوني (Mean Intensity) يتطلب 8 بت لكل بلوك، وفي الصور ذات الـ ROI الكبير قد تعجز الـ RONI عن استيعاب البيانات. <b>الحل الهندسي:</b> إجراء تكميم للمتوسط (Quantization) لتمثيله بـ 5 أو 6 بتات فقط لكل بلوك.
    </div>

    <h2>4.3 الترتيب الزمني الصحيح للعمليات (Execution Pipeline)</h2>
    <div class="diagram-box">
        <div style="font-weight: 800; margin-bottom: 6px; color: #0f172a; font-size: 9pt;">مخطط التسلسل الزمني في طرف الإرسال (Embedding Workflow)</div>
        <div class="step-chain">
            <div class="step-item">1. تجزئة الصورة<br>(ROI & RONI)</div>
            <div class="step-arrow">←</div>
            <div class="step-item">2. استخراج بصمة L1<br>(DWT-DCT) وحفظها</div>
            <div class="step-arrow">←</div>
            <div class="step-item">3. حساب متوسطات ROI<br>وتشفير حمولة L3</div>
            <div class="step-arrow">←</div>
            <div class="step-item">4. تضمين أختام L2<br>انعكاسياً داخل ROI</div>
            <div class="step-arrow">←</div>
            <div class="step-item">5. تضمين حمولة L3<br>داخل RONI</div>
        </div>
    </div>
</div>

<!-- ================= SECTION 5: ROADMAP & IMPLEMENTATION ================= -->
<div>
    <h1>5. خارطة الطريق الهندسية والتنفيذية لإنجاز المشروع بأفضل شكل</h1>

    <h2>5.1 بيئة العمل والأدوات البرمجية الموصى بها</h2>
    <ul>
        <li><b>لغة البرمجة:</b> <code>Python 3.10+</code> (أفضل وأحدث من MATLAB لسهولة ربطه بواجهات الويب وقواعد البيانات).</li>
        <li><b>المكتبات:</b> <code>OpenCV (cv2)</code>, <code>scikit-image</code>, <code>PyWavelets (pywt)</code> للـ DWT، <code>scipy.fftpack</code> للـ DCT، <code>NumPy</code>، و <code>Streamlit</code> للواجهة التفاعلية.</li>
        <li><b>قواعد البيانات الطبية (Datasets):</b> <code>Kaggle Chest X-Ray</code> (للأشعة السينية)، <code>BraTS</code> (للرنين المغناطيسي MRI)، و <code>TCIA</code> (للتصوير المقطعي CT).</li>
    </ul>

    <h2>5.2 مصفوفة مقاييس التقييم العلمي (Evaluation Metrics)</h2>
    <table>
        <thead>
            <tr>
                <th>المقياس</th>
                <th>المعادلة / الهدف</th>
                <th>القيمة المستهدفة المقبولة طبياً</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><b>PSNR (Peak Signal-to-Noise Ratio)</b></td>
                <td>قياس جودة الصورة بعد التضمين</td>
                <td><span class="badge badge-green">&gt; 45 dB</span> للـ ROI، و <span class="badge badge-teal">&gt; 38 dB</span> للـ RONI</td>
            </tr>
            <tr>
                <td><b>SSIM (Structural Similarity Index)</b></td>
                <td>التشابه الهيكلي والإدراكي مع الأصل</td>
                <td><span class="badge badge-green">&gt; 0.99</span> (تطابق بنيوي شبه مطلق)</td>
            </tr>
            <tr>
                <td><b>NC (Normalized Correlation)</b></td>
                <td>دقة استخراج العلامة المائية وهويتها</td>
                <td><span class="badge badge-green">&gt; 0.98</span> طبيعياً، و <span class="badge badge-teal">&gt; 0.90</span> تحت الهجمات</td>
            </tr>
            <tr>
                <td><b>BER (Bit Error Rate)</b></td>
                <td>نسبة الخطأ في استرجاع البتات</td>
                <td><span class="badge badge-green">≈ 0.00%</span></td>
            </tr>
            <tr>
                <td><b>Tamper Detection F1-Score</b></td>
                <td>دقة وحساسية تحديد مكان التلاعب</td>
                <td><span class="badge badge-green">&gt; 98%</span></td>
            </tr>
        </tbody>
    </table>

    <h2>5.3 الخطة الزمنية المقترحة للمشروع (8 أسابيع)</h2>
    <table>
        <thead>
            <tr>
                <th style="width: 10%;" class="center">الأسبوع</th>
                <th style="width: 40%;">المرحلة</th>
                <th style="width: 50%;">المخرجات الملموسة</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td class="center">1</td>
                <td>الدراسة الأدبية وفصل الـ ROI/RONI</td>
                <td>كود تجزئة الصور الطبية (Otsu Thresholding) وتجهيز الداتا</td>
            </tr>
            <tr>
                <td class="center">2</td>
                <td>بناء واختبار Layer 1 (Zero-Watermark)</td>
                <td>موديول DWT+DCT وحساب الـ NC تحت هجمات الضغط والتشويش</td>
            </tr>
            <tr>
                <td class="center">3</td>
                <td>تطوير أختام Layer 2 وحساباتها</td>
                <td>خوارزمية توليد الأختام المتسلسلة (Block-Chaining Hash)</td>
            </tr>
            <tr>
                <td class="center">4</td>
                <td>تطبيق التضمين الانعكاسي (RDH - PEE)</td>
                <td>كود التضمين في الـ ROI مع إثبات الاسترجاع 100% Lossless</td>
            </tr>
            <tr>
                <td class="center">5</td>
                <td>بناء موديول Layer 3 (Recovery)</td>
                <td>تشفير البيلود وتضمينه في RONI مع خوارزمية التوزيع الفوضوي</td>
            </tr>
            <tr>
                <td class="center">6</td>
                <td>اختبارات الهجمات المتقدمة (Stress Testing)</td>
                <td>محاكاة التلاعب (Cut-and-Paste, Noise, Filtering) واستخراج النتائج</td>
            </tr>
            <tr>
                <td class="center">7</td>
                <td>بناء الواجهة التفاعلية (Streamlit App)</td>
                <td>لوحة تحكم تفاعلية متكاملة للعرض التقديمي</td>
            </tr>
            <tr>
                <td class="center">8</td>
                <td>كتابة تقرير التخرج النهائي والبروفات</td>
                <td>تسليم مسودة التقرير للدكتور سامر وتجهيز السلايدات للمناقشة</td>
            </tr>
        </tbody>
    </table>
</div>

<!-- ================= SECTION 6: SAMPLE CODE SNIPPETS ================= -->
<div>
    <h1>6. نماذج برمجية تأسيسية للمشروع (Core Python Implementations)</h1>

    <h2>6.1 استخراج الخصائص الثابتة للطبقة الأولى (Zero-Watermarking via DWT-DCT)</h2>
    <pre>
<span class="keyword">import</span> numpy <span class="keyword">as</span> np
<span class="keyword">import</span> pywt
<span class="keyword">from</span> scipy.fftpack <span class="keyword">import</span> dct

<span class="keyword">def</span> <span class="func">extract_zero_watermark_features</span>(image_roi):
    <span class="comment"># الخطوة 1: تطبيق DWT للحصول على النطاق التقريبي LL المستقر</span>
    coeffs = pywt.dwt2(image_roi, <span class="string">'haar'</span>)
    LL, (LH, HL, HH) = coeffs
    
    <span class="comment"># الخطوة 2: تقسيم LL إلى كتل 8x8 وتطبيق تحويل جيب التمام DCT</span>
    h, w = LL.shape
    features = []
    <span class="keyword">for</span> r <span class="keyword">in</span> range(0, h - h % 8, 8):
        <span class="keyword">for</span> c <span class="keyword">in</span> range(0, w - w % 8, 8):
            block = LL[r:r+8, c:c+8]
            dct_block = dct(dct(block.T, norm=<span class="string">'ortho'</span>).T, norm=<span class="string">'ortho'</span>)
            <span class="comment"># استخراج المعامل منخفض التردد المقاوم للضغط</span>
            val = dct_block[0, 1] + dct_block[1, 0]
            features.append(1 <span class="keyword">if</span> val &gt; 0 <span class="keyword">else</span> 0)
            
    <span class="keyword">return</span> np.array(features, dtype=np.uint8)

<span class="keyword">def</span> <span class="func">generate_zero_watermark_key</span>(features, patient_id_bits):
    <span class="comment"># دمج الخصائص مع هوية المريض عبر XOR وتخزين المفتاح بقاعدة البيانات</span>
    <span class="keyword">return</span> np.bitwise_xor(features[:len(patient_id_bits)], patient_id_bits)
    </pre>

    <h2>6.2 توليد ختم التكامل المقترن بالكتل المجاورة (Layer 2 Chained Seal)</h2>
    <pre>
<span class="keyword">import</span> hashlib

<span class="keyword">def</span> <span class="func">generate_block_seal</span>(block, x, y, prev_seal, study_id):
    <span class="comment"># ربط البيانات: الموقع + الختم السابق + معرف الفحص + بتات البلوك MSBs</span>
    msb_data = (block &gt;&gt; 4).tobytes()
    hasher = hashlib.md5()
    hasher.update(f<span class="string">"{x}_{y}_{study_id}_"</span>.encode(<span class="string">'utf-8'</span>))
    hasher.update(str(prev_seal).encode(<span class="string">'utf-8'</span>))
    hasher.update(msb_data)
    
    <span class="comment"># اختصار الهاش إلى 3 بتات لتضمينها انعكاسياً</span>
    <span class="keyword">return</span> int(hasher.hexdigest(), 16) & 0b111
    </pre>

    <div class="alert alert-success">
        <b>توصية ختامية للمناقشة مع الدكتور سامر:</b>
        عند لقائك بالدكتور سامر، اعرض عليه هذا التحليل الهيكلي وأبلغه بأنك أعددت مقارنة شاملة للطبقة الأولى (وترشح <code>DWT+DCT</code> لثباتها الرياضي وسرعتها)، وقمت بتصحيح إشكالية التشفير البسيط في الطبقة الثالثة باقتراح التشفير الفوضوي والربط التسلسلي للأختام. هذا الطرح سيبرهن للدكتور استيعابك الهندسي العميق للمشروع ويرفع تقييمك لمشروع GP2 إلى أعلى مستوى.
    </div>
</div>

</body>
</html>
"""

html_path = os.path.abspath("GP2_Secure_Medical_Image_Watermarking_Guide.html")
pdf_path = os.path.abspath("GP2_Secure_Medical_Image_Watermarking_Guide.pdf")

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print("HTML generated successfully.")

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if not os.path.exists(edge_path):
    edge_path = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"

args = [
    edge_path,
    "--headless=new",
    "--disable-gpu",
    "--no-pdf-header-footer",
    f"--print-to-pdf={pdf_path}",
    html_path
]

result = subprocess.run(args, capture_output=True, text=True)

if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
    print(f"SUCCESS: PDF generated successfully! Size: {os.path.getsize(pdf_path)} bytes")
else:
    print(f"ERROR: Failed to generate PDF. Edge stderr: {result.stderr}")

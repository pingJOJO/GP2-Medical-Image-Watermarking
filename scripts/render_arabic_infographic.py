# -*- coding: utf-8 -*-
"""
Generate a world-class, professional Arabic infographic image using Chromium/Edge rendering.
Fixes the disconnected/reversed Arabic text bug completely.
"""
import os
import subprocess
import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

html_content = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>مخطط الهيكلية المعمارية وسير العملية</title>
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&family=Tajawal:wght@400;500;700;800&family=Fira+Code:wght@400;500;600&display=swap');

    * {
        box-sizing: border-box;
        margin: 0;
        padding: 0;
    }

    body {
        font-family: 'Cairo', 'Tajawal', sans-serif;
        background-color: #0b1120;
        color: #f8fafc;
        padding: 30px 40px;
        width: 1600px;
        min-height: 2200px;
        line-height: 1.5;
        direction: rtl;
    }

    /* Outer Wrapper */
    .infographic-wrapper {
        background: #0f172a;
        border: 2px solid #1e293b;
        border-radius: 16px;
        padding: 24px 28px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.5);
    }

    /* Master Header */
    .master-header {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #2563eb 100%);
        border: 2px solid #3b82f6;
        border-radius: 12px;
        padding: 20px 24px;
        text-align: center;
        margin-bottom: 24px;
        box-shadow: 0 6px 20px rgba(37, 99, 235, 0.25);
    }

    .master-header h1 {
        font-size: 26pt;
        font-weight: 900;
        color: #ffffff;
        margin-bottom: 6px;
        letter-spacing: -0.5px;
    }

    .master-header .sub {
        font-size: 13pt;
        color: #cbd5e1;
        font-weight: 600;
        direction: ltr;
        display: inline-block;
    }

    /* Stage Container */
    .stage-card {
        background: #1e293b;
        border-radius: 12px;
        margin-bottom: 22px;
        position: relative;
        padding: 22px 20px 18px 20px;
        border: 2px solid #334155;
    }

    .stage-card.blue { border-color: #3b82f6; }
    .stage-card.purple { border-color: #8b5cf6; }
    .stage-card.amber { border-color: #f59e0b; }
    .stage-card.emerald { border-color: #10b981; }

    .stage-badge {
        position: absolute;
        top: -16px;
        right: 24px;
        padding: 4px 18px;
        border-radius: 20px;
        font-size: 12pt;
        font-weight: 800;
        color: #ffffff;
        box-shadow: 0 4px 10px rgba(0,0,0,0.3);
    }

    .badge-blue { background: #2563eb; }
    .badge-purple { background: #7c3aed; }
    .badge-amber { background: #d97706; }
    .badge-emerald { background: #059669; }

    /* Grid for Stage 1 */
    .stage-grid-3 {
        display: grid;
        grid-template-columns: 1fr 1.35fr 1fr;
        gap: 16px;
        align-items: stretch;
    }

    .sub-box {
        background: #0f172a;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 16px 18px;
        display: flex;
        flex-direction: column;
    }

    .sub-box h3 {
        font-size: 13pt;
        font-weight: 800;
        margin-bottom: 4px;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .sub-box .sub-en {
        font-size: 9.5pt;
        color: #94a3b8;
        direction: ltr;
        text-align: right;
        margin-bottom: 12px;
        font-weight: 600;
    }

    .content-box {
        background: #1e293b;
        border: 1px solid #475569;
        border-radius: 8px;
        padding: 12px 14px;
        flex-grow: 1;
        font-size: 10.5pt;
        color: #e2e8f0;
    }

    .content-box ul {
        list-style: none;
        padding: 0;
    }

    .content-box li {
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .content-box li::before {
        content: "•";
        color: #38bdf8;
        font-weight: bold;
        font-size: 14pt;
    }

    /* ROI / RONI Split */
    .split-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 10px;
    }

    .roi-panel {
        background: #172554;
        border: 1.5px solid #2563eb;
        border-radius: 8px;
        padding: 12px;
    }

    .roni-panel {
        background: #1e1b4b;
        border: 1.5px solid #6366f1;
        border-radius: 8px;
        padding: 12px;
    }

    /* Stage 2 Dual Split */
    .dual-grid {
        display: grid;
        grid-template-columns: 1fr 1.35fr;
        gap: 16px;
    }

    .code-pill {
        background: #0f172a;
        border: 1px solid #475569;
        border-radius: 6px;
        padding: 8px 12px;
        font-family: 'Fira Code', monospace;
        font-size: 10pt;
        direction: ltr;
        text-align: left;
        color: #38bdf8;
        margin: 6px 0;
    }

    /* Downward Connector Arrow */
    .arrow-down-divider {
        text-align: center;
        margin: -10px 0 12px 0;
    }

    .arrow-down-divider svg {
        width: 38px;
        height: 38px;
        filter: drop-shadow(0 2px 6px rgba(0,0,0,0.4));
    }

    /* Stage 3 Attacks Grid */
    .attack-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 12px;
        margin-top: 14px;
    }

    .attack-box {
        background: #292524;
        border: 1.5px solid #78716c;
        border-radius: 8px;
        padding: 12px;
        text-align: center;
    }

    .attack-box.red-border {
        background: #450a0a;
        border-color: #ef4444;
    }

    .attack-box h4 {
        font-size: 11pt;
        font-weight: 800;
        margin-bottom: 2px;
    }

    .attack-box .en {
        font-size: 8.5pt;
        color: #f87171;
        direction: ltr;
        display: block;
        margin-bottom: 8px;
    }

    .attack-box ul {
        list-style: none;
        padding: 0;
        text-align: right;
        font-size: 9.5pt;
        color: #fecaca;
    }

    .attack-box ul li {
        margin-bottom: 4px;
    }

    /* Stage 4 Decision & Branches */
    .decision-container {
        text-align: center;
        margin-bottom: 16px;
    }

    .decision-diamond {
        display: inline-block;
        background: #064e3b;
        border: 2px solid #10b981;
        border-radius: 10px;
        padding: 12px 28px;
        box-shadow: 0 4px 14px rgba(16, 185, 129, 0.25);
    }

    .decision-diamond h3 {
        font-size: 13pt;
        color: #ffffff;
        margin-bottom: 4px;
    }

    .decision-diamond span {
        font-family: 'Fira Code', monospace;
        font-size: 10pt;
        color: #a7f3d0;
        direction: ltr;
        display: block;
    }

    .branches-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 18px;
    }

    .branch-box {
        border-radius: 10px;
        padding: 16px 20px;
    }

    .branch-box.valid {
        background: #052e16;
        border: 2px solid #22c55e;
    }

    .branch-box.tampered {
        background: #450a0a;
        border: 2px solid #ef4444;
    }

    .branch-box h4 {
        font-size: 13pt;
        font-weight: 800;
        margin-bottom: 8px;
    }

    .branch-box p {
        font-size: 10.5pt;
        line-height: 1.6;
        margin-bottom: 6px;
    }

    /* Master Footer */
    .master-footer {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 14px 20px;
        text-align: center;
        margin-top: 20px;
    }

    .master-footer .row1 {
        font-size: 11pt;
        font-weight: 800;
        color: #ffffff;
        margin-bottom: 4px;
    }

    .master-footer .row2 {
        font-size: 9.5pt;
        color: #94a3b8;
    }
</style>
</head>
<body>

<div class="infographic-wrapper">

    <!-- MASTER HEADER -->
    <div class="master-header">
        <h1>مخطط الهيكلية المعمارية وسير العملية (System Architecture & Pipeline Workflow)</h1>
        <div class="sub">GP2: Dual-Keyed HMAC • Arnold Cat Permutation • Prediction Error Expansion (PEE)</div>
    </div>

    <!-- ==================== STAGE 1 ==================== -->
    <div class="stage-card blue">
        <div class="stage-badge badge-blue">المرحلة الأولى • تجهيز المدخلات وفصل المناطق (Input & Partitioning)</div>
        
        <div class="stage-grid-3">
            <!-- Box 1 -->
            <div class="sub-box">
                <h3 style="color: #60a5fa;">1. الصورة الطبية السريرية</h3>
                <div class="sub-en">Medical PACS Image (X-Ray / CT)</div>
                <div class="content-box">
                    <ul>
                        <li>صورة إشعاعية كاملة مع الترويسة الطبية</li>
                        <li>بيانات المريض + المعايير الفنية للجهاز</li>
                        <li>أبعاد عالية الدقة (2K / Full HD)</li>
                        <li>تدرج رمادي نقي 100% (Single-channel)</li>
                    </ul>
                </div>
            </div>

            <!-- Box 2 -->
            <div class="sub-box">
                <h3 style="color: #60a5fa;">2. محرك التجزئة والفصل الذكي</h3>
                <div class="sub-en">ROI vs RONI Intelligent Segmentation</div>
                <div class="split-grid">
                    <div class="roi-panel">
                        <strong style="color: #93c5fd; font-size: 11pt; display: block; margin-bottom: 4px;">منطقة الاهتمام (ROI)</strong>
                        <ul style="font-size: 9.5pt; color: #cbd5e1; list-style: none; padding: 0;">
                            <li>• الأنسجة الحيوية (رئتين، عظام)</li>
                            <li>• تقسيم إلى كتل 4×4 بكسل</li>
                            <li>• تضمين انعكاسي PEE بدون تشويه</li>
                            <li>• حماية السلامة والاسترجاع الذاتي</li>
                        </ul>
                    </div>
                    <div class="roni-panel">
                        <strong style="color: #c7d2fe; font-size: 11pt; display: block; margin-bottom: 4px;">المنطقة الهامشية (RONI)</strong>
                        <ul style="font-size: 9.5pt; color: #cbd5e1; list-style: none; padding: 0;">
                            <li>• خلفية الفيلم السوداء وهوامشه</li>
                            <li>• نصوص الترويسة واسم المستشفى</li>
                            <li>• تضمين السجل الطبي المشفر (EHR)</li>
                            <li>• علامة مائية متينة Layer 1 صامدة</li>
                        </ul>
                    </div>
                </div>
            </div>

            <!-- Box 3 -->
            <div class="sub-box">
                <h3 style="color: #60a5fa;">3. حمولة السجل الطبي المشفر</h3>
                <div class="sub-en">EHR Payload & HMAC Secret Key</div>
                <div class="content-box" style="font-family: 'Fira Code', monospace; font-size: 9.5pt;">
                    <div style="color: #f8fafc; margin-bottom: 4px;">• Name: Mohammad Sabzekar</div>
                    <div style="color: #f8fafc; margin-bottom: 4px;">• ID: PT_1400008029</div>
                    <div style="color: #f8fafc; margin-bottom: 4px;">• Hospital: RAHIMI BIRJAND</div>
                    <div style="color: #f8fafc; margin-bottom: 6px;">• Date: 2024/04/31</div>
                    <div style="color: #fbbf24; background: #0f172a; padding: 4px 8px; border-radius: 4px; border: 1px dashed #d97706;">
                        🔑 Secret Key: K_secret (HMAC-SHA256)
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- Connector Arrow -->
    <div class="arrow-down-divider">
        <svg viewBox="0 0 24 24" fill="#8b5cf6"><path d="M11 4h2v12h4l-5 5-5-5h4V4z"/></svg>
    </div>

    <!-- ==================== STAGE 2 ==================== -->
    <div class="stage-card purple">
        <div class="stage-badge badge-purple">المرحلة الثانية • التوليد والتضمين المزدوج (Dual-Layer Embedding)</div>
        
        <div class="dual-grid">
            <!-- Left Column: Layer 1 -->
            <div class="sub-box">
                <h3 style="color: #c084fc;">الطبقة الأولى: التضمين المتين في الـ RONI (Layer 1)</h3>
                <div class="sub-en">DWT-DCT-SVD Robust Watermarking Scheme</div>
                
                <div style="margin-bottom: 10px;">
                    <span style="font-size: 10pt; color: #e9d5ff; font-weight: 700;">1. توليد كود توثيق السجل الطبي المشفر:</span>
                    <div class="code-pill">Tag = HMAC-SHA256(K_secret, EHR_Record)</div>
                </div>

                <div>
                    <span style="font-size: 10pt; color: #e9d5ff; font-weight: 700;">2. تحويل المويجات والجيوب وتعديل القيم المنفردة:</span>
                    <div class="code-pill">DWT(RONI) -> DCT -> SVD -> Modify S-values</div>
                    <p style="font-size: 9.5pt; color: #cbd5e1; margin-top: 6px;">
                        تضمين بيانات السجل وهوية المريض برمز HMAC داخل القيم المنفردة، مما يجعلها صامدة ضد أقوى هجمات الضغط والتشويش.
                    </p>
                </div>
            </div>

            <!-- Right Column: Layer 2 -->
            <div class="sub-box">
                <h3 style="color: #38bdf8;">الطبقة الثانية: كشف التلاعب والاسترجاع الذاتي في الـ ROI (Layer 2)</h3>
                <div class="sub-en">Reversible PEE + Arnold Cat Map Partner Blocks</div>
                
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 10px;">
                    <div style="background: #082f49; border: 1px solid #0284c7; border-radius: 6px; padding: 10px;">
                        <strong style="color: #7dd3fc; font-size: 10pt; display: block; margin-bottom: 4px;">أ. بتات المصادقة (Auth):</strong>
                        <div class="code-pill" style="font-size: 8.5pt;">Ai = HMAC(K, B_i)[0:3]</div>
                        <span style="font-size: 8.5pt; color: #bae6fd;">بصمة تشفيرية لكل كتلة 4×4</span>
                    </div>
                    <div style="background: #064e3b; border: 1px solid #059669; border-radius: 6px; padding: 10px;">
                        <strong style="color: #6ee7b7; font-size: 10pt; display: block; margin-bottom: 4px;">ب. بتات الاسترجاع (Recovery):</strong>
                        <div class="code-pill" style="font-size: 8.5pt;">Ri = Mean(6b) || Var(2b)</div>
                        <span style="font-size: 8.5pt; color: #a7f3d0;">8 بتات لترميم الكتلة بدقة</span>
                    </div>
                </div>

                <div style="background: #0f172a; border: 1px solid #334155; border-radius: 6px; padding: 10px;">
                    <strong style="color: #93c5fd; font-size: 10pt; display: block; margin-bottom: 4px;">ج. تشتيت الكتل بأرنولد + التضمين الانعكاسي بتوسيع خطأ التنبؤ (PEE):</strong>
                    <div class="code-pill">Partner: [x', y'] = Arnold_Map([x, y])  |  PEE: e' = 2e + b</div>
                    <p style="font-size: 9pt; color: #cbd5e1; margin-top: 4px;">
                        تخزين بيانات استرجاع الكتلة داخل كتلة شريكة بعيدة جداً، مما يضمن نجاة بيانات الاسترجاع إذا تم مسح منطقة متصلة بالكامل.
                    </p>
                </div>
            </div>
        </div>
    </div>

    <!-- Connector Arrow -->
    <div class="arrow-down-divider">
        <svg viewBox="0 0 24 24" fill="#f59e0b"><path d="M11 4h2v12h4l-5 5-5-5h4V4z"/></svg>
    </div>

    <!-- ==================== STAGE 3 ==================== -->
    <div class="stage-card amber">
        <div class="stage-badge badge-amber">المرحلة الثالثة • قناة الإرسال ومختبر الهجمات والعبث الجنائي (Channel & Attacks)</div>
        
        <div style="background: #0f172a; border: 1px solid #d97706; border-radius: 8px; padding: 12px 18px; text-align: center;">
            <strong style="color: #fef3c7; font-size: 12pt; display: block;">صورة طبية موسومة ومحمية بالكامل (Watermarked Scan: PSNR > 48 dB, SSIM > 0.995)</strong>
            <span style="color: #cbd5e1; font-size: 10pt;">
                الصورة متطابقة بصرياً بنسبة 100% مع الأصلية، وتحمل علامة الـ HMAC والسجل الطبي وبيانات كشف التلاعب الذاتي
            </span>
        </div>

        <div class="attack-grid">
            <div class="attack-box red-border">
                <h4 style="color: #fca5a5;">تزوير طبي عمدي</h4>
                <span class="en">Medical Forgery</span>
                <ul>
                    <li>• محو ورم بالفرشاة</li>
                    <li>• إضافة بقعة تشخيصية</li>
                    <li>• تزوير اسم المريض أو التاريخ</li>
                </ul>
            </div>

            <div class="attack-box">
                <h4 style="color: #e2e8f0;">ضغط فقداني للصور</h4>
                <span class="en" style="color: #94a3b8;">JPEG Compression</span>
                <ul style="color: #cbd5e1;">
                    <li>• ضغط خفيف QF = 90, 70</li>
                    <li>• ضغط شديد QF = 50, 30</li>
                    <li>• صمود هوية المريض EHR</li>
                </ul>
            </div>

            <div class="attack-box">
                <h4 style="color: #e2e8f0;">تشويش قنوات النقل</h4>
                <span class="en" style="color: #94a3b8;">Channel Noise</span>
                <ul style="color: #cbd5e1;">
                    <li>• ضوضاء غاوسية Gaussian</li>
                    <li>• ضوضاء الفلفل والملح S&P</li>
                    <li>• تشويش نقطي Speckle</li>
                </ul>
            </div>

            <div class="attack-box">
                <h4 style="color: #e2e8f0;">هجمات الفلترة والقص</h4>
                <span class="en" style="color: #94a3b8;">Filtering & Cropping</span>
                <ul style="color: #cbd5e1;">
                    <li>• فلتر التنعيم Median / Blur</li>
                    <li>• قص 10% إلى 40% من الأطراف</li>
                    <li>• محاولات التلاعب بالترويسة</li>
                </ul>
            </div>
        </div>
    </div>

    <!-- Connector Arrow -->
    <div class="arrow-down-divider">
        <svg viewBox="0 0 24 24" fill="#10b981"><path d="M11 4h2v12h4l-5 5-5-5h4V4z"/></svg>
    </div>

    <!-- ==================== STAGE 4 ==================== -->
    <div class="stage-card emerald">
        <div class="stage-badge badge-emerald">المرحلة الرابعة • الاستقبال، كشف التلاعب، والاسترجاع الذاتي (Detection & Self-Recovery)</div>
        
        <div class="decision-container">
            <div class="decision-diamond">
                <h3>هل كود الـ HMAC مطابق للكتلة ولبيانات المريض؟</h3>
                <span>Verification Check: Computed_HMAC == Extracted_HMAC</span>
            </div>
        </div>

        <div class="branches-grid">
            <!-- Branch 1: Valid -->
            <div class="branch-box valid">
                <h4 style="color: #4ade80;">✅ الحالة الأولى: لا يوجد تلاعب (Untampered / Authentic)</h4>
                <p style="color: #bbf7d0;">1. استخراج السجل الطبي (EHR) من منطقة الـ RONI ومطابقته تشفيرياً مع المستشفى بنسبة 100%.</p>
                <p style="color: #bbf7d0;">2. تطبيق عكس عملية توسيع خطأ التنبؤ (Inverse PEE) على بكسلات الـ ROI.</p>
                <div style="background: #14532d; border: 1.5px solid #4ade80; border-radius: 6px; padding: 10px; margin-top: 8px;">
                    <strong style="color: #86efac; font-size: 11pt; display: block;">
                        🌟 استرجاع بكسلات الصورة الأصلية تماماً بنسبة تطابق 100% دون أي فقدان (PSNR = ∞ dB)
                    </strong>
                    <span style="font-size: 9pt; color: #dcfce7;">جاهزة للفحص السريري الطبي والتشخيص الدقيق</span>
                </div>
            </div>

            <!-- Branch 2: Tampered -->
            <div class="branch-box tampered">
                <h4 style="color: #f87171;">🚨 الحالة الثانية: تم كشف تلاعب أو تزوير (Tampered / Forged)</h4>
                <p style="color: #fecaca;">1. تحديد وتلوين الكتل المتلاعب بها باللون الأحمر الفاقع على الشاشة (Tamper Localization Map).</p>
                <p style="color: #fecaca;">2. إطلاق إنذار فوري بوجود تزوير وتحديد إحداثيات ومساحة الضرر بدقة الكتل 4×4 بكسل.</p>
                <div style="background: #7f1d1d; border: 1.5px solid #ef4444; border-radius: 6px; padding: 10px; margin-top: 8px;">
                    <strong style="color: #fca5a5; font-size: 11pt; display: block;">
                        🩹 جلب بتات الاسترجاع Ri من الكتل الشريكة (Arnold Inverse) وترميم الأنسجة ذاتياً 100%
                    </strong>
                    <span style="font-size: 9pt; color: #fee2e2;">إعادة إظهار الورم أو العظم المتضرر ومنع أي تشخيص خاطئ</span>
                </div>
            </div>
        </div>
    </div>

    <!-- MASTER FOOTER -->
    <div class="master-footer">
        <div class="row1">مشروع تخرج GP2: Secure Medical Image Watermarking • إشراف: د. سامر خصاونة • إعداد الطالب: عمر</div>
        <div class="row2">المعايير المعتمدة: دقة تحديد التلاعب 4×4 بكسل • الانعكاسية التامة PSNR = ∞ • صمود تام أمام هجمات ضغط قنوات النقل</div>
    </div>

</div>

</body>
</html>
"""

infographic_html_path = r"d:\تخرج عمر\مخطط_هيكلية_سير_العملية.html"
infographic_png_path = r"d:\تخرج عمر\مخطط_هيكلية_سير_العملية.png"

print("1. Writing Infographic HTML with native Arabic Cairo styling...")
with open(infographic_html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"HTML written to: {infographic_html_path}")

edge_paths = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Users\JOJO\AppData\Local\Microsoft\Edge\Application\msedge.exe"
]

edge_exe = None
for p in edge_paths:
    if os.path.exists(p):
        edge_exe = p
        break

if not edge_exe:
    print("Error: msedge.exe not found!")
    sys.exit(1)

print(f"2. Rendering crystal-clear Arabic PNG using Edge headless: {edge_exe}")
cmd = [
    edge_exe,
    "--headless",
    "--disable-gpu",
    f"--screenshot={infographic_png_path}",
    "--window-size=1640,2450",
    infographic_html_path
]

res = subprocess.run(cmd, capture_output=True, text=True)
if res.returncode == 0 and os.path.exists(infographic_png_path):
    size_kb = os.path.getsize(infographic_png_path) / 1024.0
    print(f"SUCCESS: High-Res Arabic Infographic PNG generated -> {infographic_png_path} ({size_kb:.1f} KB)")
else:
    print(f"Edge process exited with code {res.returncode}")
    print("Stderr:", res.stderr)


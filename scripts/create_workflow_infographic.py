import os
import sys
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')

# High resolution canvas: 1600 x 2000
width = 1600
height = 2050
canvas = Image.new('RGB', (width, height), color='#0f172a') # Medical Dark Theme
draw = ImageDraw.Draw(canvas)

font_title_path = "C:\\Windows\\Fonts\\arialbd.ttf"
font_reg_path = "C:\\Windows\\Fonts\\arial.ttf"
font_mono_path = "C:\\Windows\\Fonts\\consola.ttf"

font_title = ImageFont.truetype(font_title_path, 34)
font_subtitle = ImageFont.truetype(font_reg_path, 20)
font_sec_title = ImageFont.truetype(font_title_path, 22)
font_box_title = ImageFont.truetype(font_title_path, 18)
font_box_desc = ImageFont.truetype(font_reg_path, 15)
font_code = ImageFont.truetype(font_mono_path, 14)
font_badge = ImageFont.truetype(font_title_path, 13)

def draw_rounded_rect(draw, bbox, radius, fill, outline=None, width=1):
    x1, y1, x2, y2 = bbox
    draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill, outline=outline, width=width)

# ==================== HEADER ====================
draw_rounded_rect(draw, (40, 30, width - 40, 140), 12, fill='#1e293b', outline='#3b82f6', width=2)
draw.text((width // 2, 55), "مخطط الهيكلية المعمارية وسير العملية (System Architecture & Pipeline Workflow)", fill='#ffffff', font=font_title, anchor='mm')
draw.text((width // 2, 100), "Layer 2: Dual-Keyed HMAC • Arnold Cat Permutation • Prediction Error Expansion (PEE)", fill='#94a3b8', font=font_subtitle, anchor='mm')

# Helper to draw stage container
def draw_stage(top_y, stage_num, title_ar, title_en, color_border, color_bg='#1e293b'):
    h = 370
    draw_rounded_rect(draw, (50, top_y, width - 50, top_y + h), 10, fill=color_bg, outline=color_border, width=2)
    # Stage header bar
    draw_rounded_rect(draw, (70, top_y - 18, 500, top_y + 22), 6, fill=color_border)
    draw.text((85, top_y + 2), f"{stage_num} • {title_ar} ({title_en})", fill='#ffffff', font=font_sec_title, anchor='lm')
    return top_y, h

# ==================== STAGE 1: INPUT & PREPARATION ====================
y1, h1 = draw_stage(170, "المرحلة الأولى", "تجهيز المدخلات وفصل المناطق", "Input & ROI/RONI Partitioning", '#3b82f6')

# Box 1.1: Original Scan
draw_rounded_rect(draw, (80, y1 + 45, 480, y1 + 330), 8, fill='#0f172a', outline='#334155', width=1)
draw.text((280, y1 + 75), "1. الصورة الطبية السريرية", fill='#60a5fa', font=font_box_title, anchor='mm')
draw.text((280, y1 + 105), "Medical PACS Image (X-Ray / CT)", fill='#94a3b8', font=font_box_desc, anchor='mm')
draw_rounded_rect(draw, (120, y1 + 130, 440, y1 + 300), 6, fill='#1e293b', outline='#475569')
draw.text((280, y1 + 170), "• فيلم كامل مع الترويسة", fill='#cbd5e1', font=font_box_desc, anchor='mm')
draw.text((280, y1 + 205), "• بيانات مريض + معايير فنية", fill='#cbd5e1', font=font_box_desc, anchor='mm')
draw.text((280, y1 + 240), "• أبعاد عالية (2K / HD)", fill='#cbd5e1', font=font_box_desc, anchor='mm')
draw.text((280, y1 + 275), "• دقة تشخيصية سريرية", fill='#38bdf8', font=font_box_desc, anchor='mm')

# Arrow 1 -> 2
draw.polygon([(500, y1 + 185), (540, y1 + 185), (540, y1 + 175), (560, y1 + 190), (540, y1 + 205), (540, y1 + 195), (500, y1 + 195)], fill='#3b82f6')

# Box 1.2: Segmentation
draw_rounded_rect(draw, (580, y1 + 45, 1020, y1 + 330), 8, fill='#0f172a', outline='#334155', width=1)
draw.text((800, y1 + 75), "2. محرك التجزئة والفصل الذكي", fill='#60a5fa', font=font_box_title, anchor='mm')
draw.text((800, y1 + 105), "ROI vs RONI Intelligent Segmentation", fill='#94a3b8', font=font_box_desc, anchor='mm')

# Sub Box ROI
draw_rounded_rect(draw, (605, y1 + 130, 790, y1 + 300), 6, fill='#172554', outline='#2563eb')
draw.text((697, y1 + 160), "منطقة الاهتمام (ROI)", fill='#93c5fd', font=font_box_title, anchor='mm')
draw.text((697, y1 + 195), "• الأنسجة التشخيصية", fill='#cbd5e1', font=font_box_desc, anchor='mm')
draw.text((697, y1 + 225), "• الرئتين، العظام، الأورام", fill='#cbd5e1', font=font_box_desc, anchor='mm')
draw.text((697, y1 + 255), "• تقسيم كتل 4×4 بكسل", fill='#cbd5e1', font=font_box_desc, anchor='mm')
draw.text((697, y1 + 280), "• حماية السلامة والاسترجاع", fill='#38bdf8', font=font_box_desc, anchor='mm')

# Sub Box RONI
draw_rounded_rect(draw, (810, y1 + 130, 995, y1 + 300), 6, fill='#1e1b4b', outline='#6366f1')
draw.text((902, y1 + 160), "المنطقة غير الحيوية (RONI)", fill='#c7d2fe', font=font_box_title, anchor='mm')
draw.text((902, y1 + 195), "• خلفية وهوامش الفيلم", fill='#cbd5e1', font=font_box_desc, anchor='mm')
draw.text((902, y1 + 225), "• نصوص الترويسة الطبية", fill='#cbd5e1', font=font_box_desc, anchor='mm')
draw.text((902, y1 + 255), "• تضمين السجل الطبي EHR", fill='#cbd5e1', font=font_box_desc, anchor='mm')
draw.text((902, y1 + 280), "• علامة مائية متينة (Layer 1)", fill='#818cf8', font=font_box_desc, anchor='mm')

# Arrow 2 -> 3
draw.polygon([(1040, y1 + 185), (1075, y1 + 185), (1075, y1 + 175), (1095, y1 + 190), (1075, y1 + 205), (1075, y1 + 195), (1040, y1 + 195)], fill='#3b82f6')

# Box 1.3: EHR & HMAC Key
draw_rounded_rect(draw, (1115, y1 + 45, 1520, y1 + 330), 8, fill='#0f172a', outline='#334155', width=1)
draw.text((1317, y1 + 75), "3. حمولة السجل الطبي (EHR)", fill='#60a5fa', font=font_box_title, anchor='mm')
draw.text((1317, y1 + 105), "Electronic Health Record Payload", fill='#94a3b8', font=font_box_desc, anchor='mm')
draw_rounded_rect(draw, (1140, y1 + 130, 1495, y1 + 300), 6, fill='#1e293b', outline='#475569')
draw.text((1317, y1 + 160), "• Patient Name: Mohammad", fill='#f8fafc', font=font_code, anchor='mm')
draw.text((1317, y1 + 190), "• Patient ID: PT_1400008029", fill='#f8fafc', font=font_code, anchor='mm')
draw.text((1317, y1 + 220), "• Hospital: RAHIMI BIRJAND", fill='#f8fafc', font=font_code, anchor='mm')
draw.text((1317, y1 + 250), "• Study Date: 2024/04/31", fill='#f8fafc', font=font_code, anchor='mm')
draw.text((1317, y1 + 280), "🔑 Secret Key K_secret (HMAC)", fill='#fbbf24', font=font_code, anchor='mm')

# Big downward arrow Stage 1 -> Stage 2
draw.polygon([(width // 2 - 10, y1 + h1 + 5), (width // 2 + 10, y1 + h1 + 5), (width // 2 + 10, y1 + h1 + 25), (width // 2 + 25, y1 + h1 + 25), (width // 2, y1 + h1 + 45), (width // 2 - 25, y1 + h1 + 25), (width // 2 - 10, y1 + h1 + 25)], fill='#8b5cf6')

# ==================== STAGE 2: DUAL-LAYER EMBEDDING ====================
y2, h2 = draw_stage(590, "المرحلة الثانية", "التوليد والتضمين المزدوج للعلامة المائية", "Dual-Layer Embedding & Scrambling", '#8b5cf6')

# Left side: Layer 1 Robust in RONI
draw_rounded_rect(draw, (80, y2 + 45, 680, y2 + 330), 8, fill='#0f172a', outline='#4c1d95', width=1)
draw.text((380, y2 + 75), "الطبقة الأولى: التضمين المتين في الـ RONI (Layer 1)", fill='#a78bfa', font=font_box_title, anchor='mm')
draw.text((380, y2 + 105), "DWT-DCT-SVD Robust Watermarking", fill='#94a3b8', font=font_box_desc, anchor='mm')

draw_rounded_rect(draw, (105, y2 + 130, 655, y2 + 220), 6, fill='#2e1065', outline='#7c3aed')
draw.text((380, y2 + 155), "توليد توقيع السجل الطبي المشفر:", fill='#e9d5ff', font=font_box_desc, anchor='mm')
draw.text((380, y2 + 185), "Tag = HMAC-SHA256(K, EHR_Record)", fill='#fbcfe8', font=font_code, anchor='mm')

draw_rounded_rect(draw, (105, y2 + 235, 655, y2 + 315), 6, fill='#1e1b4b', outline='#6366f1')
draw.text((380, y2 + 260), "تحويل المويجات والجيوب وتعديل القيم المنفردة:", fill='#cbd5e1', font=font_box_desc, anchor='mm')
draw.text((380, y2 + 288), "DWT (LL) -> DCT -> SVD -> Modify S-values", fill='#a5b4fc', font=font_code, anchor='mm')

# Right side: Layer 2 Fragile Reversible in ROI
draw_rounded_rect(draw, (720, y2 + 45, 1520, y2 + 330), 8, fill='#0f172a', outline='#1e3a8a', width=1)
draw.text((1120, y2 + 75), "الطبقة الثانية: كشف التلاعب والاسترجاع الذاتي في الـ ROI (Layer 2)", fill='#38bdf8', font=font_box_title, anchor='mm')
draw.text((1120, y2 + 105), "Reversible PEE + Arnold Cat Map Partner Blocks", fill='#94a3b8', font=font_box_desc, anchor='mm')

# Step 1: Block Auth
draw_rounded_rect(draw, (745, y2 + 130, 1110, y2 + 220), 6, fill='#082f49', outline='#0284c7')
draw.text((927, y2 + 155), "1. بتات المصادقة (Auth Bits):", fill='#bae6fd', font=font_box_desc, anchor='mm')
draw.text((927, y2 + 185), "Ai = HMAC(K, Block_i || ID || Date)[0:3]", fill='#e0f2fe', font=font_code, anchor='mm')

# Step 2: Recovery Bits
draw_rounded_rect(draw, (1130, y2 + 130, 1495, y2 + 220), 6, fill='#064e3b', outline='#059669')
draw.text((1312, y2 + 155), "2. بتات الاسترجاع الذاتي (Recovery):", fill='#a7f3d0', font=font_box_desc, anchor='mm')
draw.text((1312, y2 + 185), "Ri = Truncate(Mean_i, 6b) || Var(2b)", fill='#d1fae5', font=font_code, anchor='mm')

# Step 3 & 4: Arnold & PEE
draw_rounded_rect(draw, (745, y2 + 235, 1495, y2 + 315), 6, fill='#0f172a', outline='#3b82f6')
draw.text((1120, y2 + 260), "3. تشتيت الكتل بخريطة أرنولد الفوضوية + التضمين الانعكاسي بتوسيع خطأ التنبؤ:", fill='#93c5fd', font=font_box_desc, anchor='mm')
draw.text((1120, y2 + 288), "Partner Mapping: [x', y'] = Arnold([x, y])  |  PEE Embedding: e' = 2e + b", fill='#f8fafc', font=font_code, anchor='mm')

# Big downward arrow Stage 2 -> Stage 3
draw.polygon([(width // 2 - 10, y2 + h2 + 5), (width // 2 + 10, y2 + h2 + 5), (width // 2 + 10, y2 + h2 + 25), (width // 2 + 25, y2 + h2 + 25), (width // 2, y2 + h2 + 45), (width // 2 - 25, y2 + h2 + 25), (width // 2 - 10, y2 + h2 + 25)], fill='#f59e0b')

# ==================== STAGE 3: TRANSMISSION & ATTACK SIMULATOR ====================
y3, h3 = draw_stage(1010, "المرحلة الثالثة", "قناة الإرسال ومختبر الهجمات والعبث الجنائي", "Transmission Channel & Attack Lab", '#f59e0b')

draw_rounded_rect(draw, (80, y3 + 45, 1520, y3 + 130), 8, fill='#1e293b', outline='#d97706', width=1)
draw.text((width // 2, y3 + 70), "صورة طبية موسومة ومحمية بالكامل (Secure Watermarked Scan: PSNR > 48 dB)", fill='#fef3c7', font=font_box_title, anchor='mm')
draw.text((width // 2, y3 + 100), "الصورة مطابقة للأصلية بنسبة 100% بصرياً، وتحمل السجل الطبي المشفر وبيانات كشف التزوير والاسترجاع في كافة أجزائها", fill='#cbd5e1', font=font_box_desc, anchor='mm')

# Attack Types Grid
draw_rounded_rect(draw, (80, y3 + 150, 420, y3 + 330), 6, fill='#450a0a', outline='#ef4444')
draw.text((250, y3 + 180), "هجوم التزوير الطبي العمدي", fill='#fca5a5', font=font_box_title, anchor='mm')
draw.text((250, y3 + 210), "(Malicious Medical Forgery)", fill='#f87171', font=font_box_desc, anchor='mm')
draw.text((250, y3 + 245), "• مسح أو إضافة ورم بالفرشاة", fill='#fecaca', font=font_box_desc, anchor='mm')
draw.text((250, y3 + 275), "• تعديل اسم المريض أو التاريخ", fill='#fecaca', font=font_box_desc, anchor='mm')
draw.text((250, y3 + 305), "• نسخ ولصق أنسجة غير مطابقة", fill='#fecaca', font=font_box_desc, anchor='mm')

draw_rounded_rect(draw, (445, y3 + 150, 785, y3 + 330), 6, fill='#292524', outline='#78716c')
draw.text((615, y3 + 180), "ضغط الصور الفقداني", fill='#e7e5e4', font=font_box_title, anchor='mm')
draw.text((615, y3 + 210), "(JPEG Lossy Compression)", fill='#a8a29e', font=font_box_desc, anchor='mm')
draw.text((615, y3 + 245), "• جودة ضغط QF = 90, 70, 50", fill='#d6d3d1', font=font_box_desc, anchor='mm')
draw.text((615, y3 + 275), "• ضغط شديد QF = 30, 10", fill='#d6d3d1', font=font_box_desc, anchor='mm')
draw.text((615, y3 + 305), "• اختبار صمود هوية المريض EHR", fill='#38bdf8', font=font_box_desc, anchor='mm')

draw_rounded_rect(draw, (810, y3 + 150, 1150, y3 + 330), 6, fill='#292524', outline='#78716c')
draw.text((980, y3 + 180), "تشويش قنوات النقل", fill='#e7e5e4', font=font_box_title, anchor='mm')
draw.text((980, y3 + 210), "(Transmission Noise)", fill='#a8a29e', font=font_box_desc, anchor='mm')
draw.text((980, y3 + 245), "• ضوضاء غاوسية (Gaussian)", fill='#d6d3d1', font=font_box_desc, anchor='mm')
draw.text((980, y3 + 275), "• ضوضاء الفلفل والملح (S&P)", fill='#d6d3d1', font=font_box_desc, anchor='mm')
draw.text((980, y3 + 305), "• تشويش نقطي (Speckle)", fill='#d6d3d1', font=font_box_desc, anchor='mm')

draw_rounded_rect(draw, (1175, y3 + 150, 1520, y3 + 330), 6, fill='#292524', outline='#78716c')
draw.text((1347, y3 + 180), "هجمات الفلترة والقص", fill='#e7e5e4', font=font_box_title, anchor='mm')
draw.text((1347, y3 + 210), "(Filtering & Cropping)", fill='#a8a29e', font=font_box_desc, anchor='mm')
draw.text((1347, y3 + 245), "• فلتر الوسيط Median Filter", fill='#d6d3d1', font=font_box_desc, anchor='mm')
draw.text((1347, y3 + 275), "• فلتر التنعيم Gaussian Blur", fill='#d6d3d1', font=font_box_desc, anchor='mm')
draw.text((1347, y3 + 305), "• قص 10% إلى 40% من الأطراف", fill='#d6d3d1', font=font_box_desc, anchor='mm')

# Big downward arrow Stage 3 -> Stage 4
draw.polygon([(width // 2 - 10, y3 + h3 + 5), (width // 2 + 10, y3 + h3 + 5), (width // 2 + 10, y3 + h3 + 25), (width // 2 + 25, y3 + h3 + 25), (width // 2, y3 + h3 + 45), (width // 2 - 25, y3 + h3 + 25), (width // 2 - 10, y3 + h3 + 25)], fill='#10b981')

# ==================== STAGE 4: RECEIVER, DETECTION & RECOVERY ====================
y4, h4 = draw_stage(1430, "المرحلة الرابعة", "الاستقبال، كشف التلاعب، والاسترجاع الذاتي", "Receiver, Localization & Self-Recovery", '#10b981')

# Center decision diamond
# Draw box for decision
draw_rounded_rect(draw, (620, y4 + 40, 980, y4 + 140), 10, fill='#064e3b', outline='#10b981', width=2)
draw.text((800, y4 + 70), "فحص مطابقة رمز HMAC لكل كتلة؟", fill='#ffffff', font=font_box_title, anchor='mm')
draw.text((800, y4 + 105), "Compare: Computed_HMAC == Extracted_HMAC", fill='#a7f3d0', font=font_code, anchor='mm')

# Left Branch: Valid (Untampered)
draw_rounded_rect(draw, (80, y4 + 170, 750, y4 + 330), 8, fill='#052e16', outline='#22c55e', width=2)
draw.text((415, y4 + 200), "✅ الحالة الأولى: لا يوجد تلاعب (Untampered / Authentic)", fill='#4ade80', font=font_box_title, anchor='mm')
draw.text((415, y4 + 235), "1. استخراج السجل الطبي (EHR) من الـ RONI ومطابقته بنسبة 100%", fill='#bbf7d0', font=font_box_desc, anchor='mm')
draw.text((415, y4 + 265), "2. عكس عملية توسيع خطأ التنبؤ (Inverse PEE Algorithm)", fill='#bbf7d0', font=font_box_desc, anchor='mm')
draw.text((415, y4 + 298), "🌟 استرجاع بكسلات الصورة الأصلية تماماً بنسبة تطابق 100% (PSNR = ∞ dB)", fill='#86efac', font=font_box_title, anchor='mm')

# Right Branch: Tampered
draw_rounded_rect(draw, (850, y4 + 170, 1520, y4 + 330), 8, fill='#450a0a', outline='#ef4444', width=2)
draw.text((1185, y4 + 200), "🚨 الحالة الثانية: تم كشف تلاعب أو تزوير (Tampered / Forged)", fill='#f87171', font=font_box_title, anchor='mm')
draw.text((1185, y4 + 235), "1. تلوين الكتل المتلاعب بها باللون الأحمر الفاقع على الشاشة (Tamper Map)", fill='#fecaca', font=font_box_desc, anchor='mm')
draw.text((1185, y4 + 265), "2. فك خريطة أرنولد المعكوسة (Arnold Inverse) وجلب بتات الاسترجاع Ri", fill='#fecaca', font=font_box_desc, anchor='mm')
draw.text((1185, y4 + 298), "🩹 ترميم وتصليح الأنسجة المتضررة ذاتياً بنسبة 100% من داخل الصورة", fill='#fca5a5', font=font_box_title, anchor='mm')

# Connectors from decision box to branches
draw.line([(700, y4 + 140), (700, y4 + 170)], fill='#22c55e', width=3)
draw.line([(900, y4 + 140), (900, y4 + 170)], fill='#ef4444', width=3)

# ==================== FOOTER ====================
draw_rounded_rect(draw, (40, 1830, width - 40, 2010), 8, fill='#1e293b', outline='#334155', width=1)
draw.text((width // 2, 1865), "مشروع تخرج GP2: Secure Medical Image Watermarking • إشراف: د. سامر خصاونة • إعداد الطالب: عمر", fill='#ffffff', font=font_box_title, anchor='mm')
draw.text((width // 2, 1905), "المعايير المعتمدة: دقة تحديد التلاعب 4×4 بكسل • الانعكاسية التامة PSNR = ∞ • صمود تام أمام هجمات ضغط قنوات النقل", fill='#94a3b8', font=font_box_desc, anchor='mm')
draw.text((width // 2, 1945), "Designed for Clinical PACS Radiology & Interactive Live Defense Demonstration", fill='#38bdf8', font=font_code, anchor='mm')

output_img = r"d:\تخرج عمر\مخطط_هيكلية_سير_العملية.png"
canvas.save(output_img, format='PNG')
print(f"Generated architecture workflow infographic: {output_img}")


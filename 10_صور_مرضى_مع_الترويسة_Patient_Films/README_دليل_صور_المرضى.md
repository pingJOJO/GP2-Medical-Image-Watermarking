# دليل صور المرضى السريرية المكتملة مع الترويسة والمعلومات (Patient Clinical Films with DICOM Metadata)
## مشروع التخرج: GP2 Secure Medical Image Watermarking

تم تصميم وتوليد هذه المجموعة المكونة من **10 صور طبية سريرية متكاملة** لتحاكي بدقة متناهية **أفلام الأشعة التشخيصية المسلّمة للمرضى في المستشفيات وأقسام الأشعة الرقمية (PACS / RIS)**، مطابقة تماماً لنمط عينة الفحص الإشعاعي الحقيقي.

---

### 🌟 العناصر الإشعاعية والسريرية المدمجة في كل فيلم:
1. **كتلة بيانات المريض (Top-Left):**
   - اسم المريض الرباعي (`Name`).
   - الرقم الوطني الطبي / معرّف السجل الطبي (`Patient ID / MRN`).
   - الجنس (`Sex`) والعمر (`Age`).
   - تاريخ الفحص الإشعاعي (`Study Date`).
2. **كتلة المعايير الفنية لجهاز الأشعة (Top-Right):**
   - جهد أنبوبة الأشعة الفائق (`kV / kVp`).
   - شدة التيار الإشعاعي (`mA`).
   - زمن التعريض بالأجزاء من الثانية (`mS`).
   - مؤشر التعريض الإشعاعي الرقمي (`EXI`).
3. **محدد التوجيه التشريحي (Orientation Marker):**
   - حرف الإشارة التشريحية اللاتيني الكبير (`R` لليمين أو `L` لليسار) موضوع بجوار عظم الترقوة والكتف.
4. **مسطرة القياس المعيارية ونسبة التكبير (Scale Bar & Zoom):**
   - مسطرة مدرجة بالمليمترات (`mm Scale`) مع علامات تقسيم على الحافة الجانبية، ونسبة العرض التكبيري (`Zoom %`).
5. **كتلة البيانات التشغيلية والطبيب المعالج (Bottom-Left):**
   - معرّف فني الأشعة (`Operator`).
   - اسم الطبيب الاستشاري المحول أو أخصائي الأشعة (`Physician`).
   - وقت وتوقيت الالتقاط الدقيق (`Time`).
6. **شريط وترويسة المستشفى والمركز الطبي (Bottom-Right Banner):**
   - اسم المستشفى الرسمي وقسم الأشعة بخط عريض وبارز (مثل: *RAHIMI BIRJAND HOSPITAL, KING ABDULLAH UNIVERSITY HOSPITAL, JORDAN UNIVERSITY HOSPITAL, ROYAL MEDICAL SERVICES*).

---

## 📋 الفهرس التفصيلي لصور المرضى الـ 10:

| الرقم | اسم الملف | اسم المريض | رقم المريض (MRN) | النمط الطبي والفحص | الأبعاد (W × H) | الحجم | المستشفى / المركز الطبي |
| :---: | :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| **01** | `Patient_Film_01_Mohammad_Sabzekar.png` | Mohammad Mahdi Sabzekar | `PT_1400008029` | أشعة صدر PA معيارية (مثل العينة) | **1845 × 1512** | 609 KB | RAHIMI BIRJAND HOSPITAL |
| **02** | `Patient_Film_02_Sarah_AlKhatib.png` | Sarah Ahmad Al-Khatib | `PT_1400009142` | أشعة صدر سريرية PA | **1852 × 1548** | 788 KB | KING ABDULLAH UNIV. HOSPITAL (KAUH) |
| **03** | `Patient_Film_03_Omar_AlNuaimi.png` | Omar Khaled Al-Nuaimi | `PT_1400010583` | أشعة صدر PA (فحص التهاب رئوي) | **1892 × 1714** | 1,084 KB | JORDAN UNIVERSITY HOSPITAL (JUH) |
| **04** | `Patient_Film_04_Fatima_Mansoor.png` | Fatima Hassan Mansoor | `PT_1400011294` | أشعة صدر PA (متابعة تضخم القلب) | **1972 × 2040** | 1,169 KB | ROYAL MEDICAL SERVICES - AMMAN |
| **05** | `Patient_Film_05_Tariq_AlMajali.png` | Tariq Ziad Al-Majali | `PT_1400012716` | أشعة صدر PA (فحص رضوض قفص صدري) | **1908 × 1950** | 1,159 KB | AL-ISRA HOSPITAL - RADIOLOGY |
| **06** | `Patient_Film_06_Layla_AlOmari_2K.png` | Layla Yousef Al-Omari | `PT_1400013890` | أشعة سينية 2K فائقة الدقة | **2248 × 2288** | 1,395 KB | SPECIALIZED MEDICAL CENTER |
| **07** | `Patient_Film_07_Ibrahim_AlHarbi_2K.png` | Ibrahim Saleh Al-Harbi | `PT_1400014521` | أشعة سينية 2K فائقة الدقة للعمود الفقري | **2248 × 2288** | 1,389 KB | PRINCE HAMZAH HOSPITAL - PACS |
| **08** | `Patient_Film_08_Nour_Bahaa_BrainMRI.png` | Nour Eldin Bahaa | `PT_1400015934` | رنين مغناطيسي محوري للمخ (Axial T2) | **1280 × 1320** | 279 KB | NEURO-RADIOLOGY IMAGING CENTER |
| **09** | `Patient_Film_09_Reem_AlMasri_ChestCT.png` | Reem Adel Al-Masri | `PT_1400016482` | مفراس حلزوني محوري للرئة (Axial CT) | **2099 × 1704** | 1,483 KB | KING HUSSEIN CANCER CENTER (KHCC) |
| **10** | `Patient_Film_10_Zaid_AlHusseini_ChestCT.png` | Zaid Mahmoud Al-Husseini | `PT_1400017355` | مفراس حلزوني محوري صدري (Axial CT) | **2224 × 1763** | 927 KB | AMMAN SURGICAL HOSPITAL |

---

## 💡 كيف تخدم هذه الصور مشروع التخرج (GP2 Watermarking)؟

في نظام العلامات المائية الطبية المقترح من الدكتور سامر خصاونة، يتم الاستفادة من هذه الصور المسلمة كالتالي:

1. **الطبقة الأولى (Layer 1 - Robust Watermark):**
   - تم استخراج كافة البيانات النصية والترويسة لكل مريض وتخزينها في ملف JSON مهيكل:  
     `patient_records_EHR.json`
   - في الخوارزمية، تأخذ هذه البيانات النصية (`Name, ID, Date, Hospital, kV, mA`) وتحولها إلى سلسلة بتات ثنائية (Binary Stream).
   - تشفر السلسلة بخريطة فوضوية (Chaotic Map مثل Arnold Cat Map أو 2D Sine-Logistic Map).
   - يتم تضمين العلامة المشفرة إما داخل منطقة الخلفية المحيطة بالصورة (RONI) أو في المعاملات منخفضة التردد (DWT-DCT LL) لتكون علامة متينة (Robust) مقاومة للقص والضغط والقرصنة.

2. **الطبقة الثانية (Layer 2 - Reversible Fragile Watermark):**
   - تطبق على المنطقة التشخيصية الحيوية (ROI) كالأنسجة الرئوية أو عظام القفص الصدري.
   - تعمل بخوارزمية توسيع خطأ التنبؤ (PEE) أو التجزئة لكُتل $4 \times 4$ لحساب بصمة تجزئة (Hash/Parity).
   - تكتشف فوراً أي تلاعب تشخيصي وتحدد موضعه الدقيق، وتسترجع البكسلات الأصلية بنسبة 100% دون أي فقد ($PSNR = \infty$).

---

## 💻 مثال بايثون لاستدعاء فيلم المريض وبياناته المهيكلة:

```python
import cv2
import json
import os
import matplotlib.pyplot as plt

folder = r"d:\تخرج عمر\10_صور_مرضى_مع_الترويسة_Patient_Films"

# 1. قراءة بيانات السجل الطبي الإلكتروني (EHR Metadata)
with open(os.path.join(folder, "patient_records_EHR.json"), "r", encoding="utf-8") as f:
    records = json.load(f)

patient_01 = records[0]
print("Patient Name:", patient_01["patient_demographics"]["patient_name"])
print("Patient ID  :", patient_01["patient_demographics"]["patient_id"])
print("Hospital    :", patient_01["administrative"]["hospital_name"])

# 2. قراءة صورة فيلم المريض
film_path = os.path.join(folder, patient_01["filename"])
film_img = cv2.imread(film_path, cv2.IMREAD_GRAYSCALE)
print("Film Image Shape:", film_img.shape)  # e.g., (1512, 1845)

# 3. استخراج النص لاستخدامه كـ Watermark Payload
payload_str = f"{patient_01['patient_demographics']['patient_id']};{patient_01['patient_demographics']['patient_name']};{patient_01['administrative']['hospital_name']}"
payload_bits = ''.join(format(ord(c), '08b') for c in payload_str)
print(f"Generated Watermark Payload ({len(payload_bits)} bits):", payload_bits[:64], "...")
```


"""
HMAC Medical Authentication Engine (GP2 Secure Medical Image Watermarking)
===========================================================================
هذا الملف يطبق خوارزمية HMAC-SHA256 لربط السجل الطبي للمريض (اسم المريض، اسم المستشفى،
تاريخ ووقت الصورة، والمعايير الفنية) بمفتاح تشفير سري، وضمان كشف أي تزوير أو تلاعب.
"""

import hmac
import hashlib
import json
import os

class MedicalHMACEngine:
    def __init__(self, secret_key: str = "Dr_Samer_Khasawneh_GP2_SecretKey_2026"):
        """تهيئة محرك HMAC مع مفتاح الأمان السري"""
        self.secret_key = secret_key.encode('utf-8')

    def build_canonical_message(self, patient_data: dict) -> str:
        """بناء نص معياري موحد يحتوي على كافة تفاصيل المريض والصورة"""
        demo = patient_data.get("patient_demographics", {})
        admin = patient_data.get("administrative", {})
        tech = patient_data.get("technical_parameters", {})
        
        canonical_str = (
            f"ID:{demo.get('patient_id', '')}|"
            f"NAME:{demo.get('patient_name', '')}|"
            f"SEX:{demo.get('sex', '')}|"
            f"AGE:{demo.get('age', '')}|"
            f"DATE:{demo.get('study_date', '')}|"
            f"TIME:{demo.get('study_time', '')}|"
            f"HOSPITAL:{admin.get('hospital_name', '')}|"
            f"KV:{tech.get('kvp', '')}|"
            f"MA:{tech.get('ma', '')}"
        )
        return canonical_str

    def generate_hmac_tag(self, canonical_msg: str, digest_length: int = 32) -> str:
        """
        توليد رمز HMAC-SHA256 المشفر.
        digest_length: 32 bytes (256 bits) أو يمكن تقليصه إلى 16 bytes (128 bits) لتسهيل التضمين.
        """
        h = hmac.new(self.secret_key, canonical_msg.encode('utf-8'), hashlib.sha256)
        full_digest = h.hexdigest()
        return full_digest[:digest_length * 2] # hex string

    def verify_record(self, patient_data: dict, received_hmac_tag: str) -> bool:
        """التحقق التشفيري: هل تم التلاعب بأي حرف في بيانات المريض أو تاريخ الصورة؟"""
        expected_msg = self.build_canonical_message(patient_data)
        expected_hmac = self.generate_hmac_tag(expected_msg, len(received_hmac_tag) // 2)
        return hmac.compare_digest(expected_hmac.lower(), received_hmac_tag.lower())

    def create_watermark_bitstream(self, patient_data: dict) -> tuple:
        """
        تجهيز الحمولة الكاملة (النص المعياري + توقيع HMAC)
        وتحويلها إلى مصفوفة بتات ثنائية جاهزة للتضمين داخل الصورة.
        """
        canonical_msg = self.build_canonical_message(patient_data)
        # نستخدم 128 بت (16 bytes = 32 hex chars) كـ HMAC tag فائق الأمان ومناسب للتضمين المائي
        hmac_tag = self.generate_hmac_tag(canonical_msg, digest_length=16)
        
        # الدمج: الرسالة النصية + فاصل + كود الـ HMAC
        payload = f"{canonical_msg}##HMAC:{hmac_tag}"
        
        # تحويل السلسلة إلى سلسلة بتات ثنائية (0 و 1)
        bitstream = ''.join(format(ord(c), '08b') for c in payload)
        
        return payload, hmac_tag, [int(b) for b in bitstream]

    def decode_watermark_bitstream(self, bitstream_list: list) -> tuple:
        """استرجاع النص المعياري ورمز الـ HMAC من مصفوفة البتات بعد استخراجها من الصورة"""
        # تجميع البتات إلى بايتات
        bit_str = ''.join(str(b) for b in bitstream_list)
        chars = []
        for i in range(0, len(bit_str), 8):
            byte = bit_str[i:i+8]
            if len(byte) == 8:
                chars.append(chr(int(byte, 2)))
        
        full_text = ''.join(chars)
        if "##HMAC:" in full_text:
            msg_part, hmac_part = full_text.split("##HMAC:", 1)
            return msg_part, hmac_part
        return full_text, ""


# اختبار عملي يوضح قوة HMAC في كشف التلاعب
if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    
    print("=" * 70)
    print("🏥 تجربة تشفير وتوثيق السجل الطبي باستخدام HMAC-SHA256")
    print("=" * 70)
    
    engine = MedicalHMACEngine()
    
    # 1. بيانات مريض حقيقية من ملفنا
    sample_patient = {
        "patient_demographics": {
            "patient_id": "PT_1400008029",
            "patient_name": "Mohammad Mahdi Sabzekar",
            "sex": "F",
            "age": "28 Y",
            "study_date": "2024/04/31",
            "study_time": "08:05:33"
        },
        "administrative": {
            "hospital_name": "RAHIMI BIRJAND HOSPITAL",
            "ordering_physician": "Dr. A. Rahimi, MD",
            "operator_id": "Tech. User01"
        },
        "technical_parameters": {
            "kvp": "115",
            "ma": "400"
        }
    }
    
    # بناء الرسالة وتوليد الـ HMAC
    msg = engine.build_canonical_message(sample_patient)
    tag = engine.generate_hmac_tag(msg, digest_length=16)
    payload, hmac_tag, bits = engine.create_watermark_bitstream(sample_patient)
    
    print(f"\n1. النص المعياري للبيانات الطبية المراد ربطها بالصورة:")
    print(f"   {msg}")
    print(f"\n2. رمز التوثيق HMAC-SHA256 المولد بالمفتاح السري:")
    print(f"   🔑 HMAC Tag: {tag}")
    print(f"   📊 إجمالي البتات لتضمينها كعلامة مائية: {len(bits)} بت ({len(bits)//8} بايت)")
    
    # 3. التحقق في الحالة الطبيعية (بدون تلاعب)
    is_valid = engine.verify_record(sample_patient, tag)
    print(f"\n3. نتيجة فحص التوثيق الأصلي: {'✅ معتمد ومطابق 100%' if is_valid else '❌ فشل'}")
    
    # 4. محاكاة هجوم تزوير: تم تغيير اسم المريض أو التاريخ
    tampered_patient = json.loads(json.dumps(sample_patient))
    tampered_patient["patient_demographics"]["patient_name"] = "Ahmad Mahdi Sabzekar" # تغيير اسم المريض
    is_tampered_valid = engine.verify_record(tampered_patient, tag)
    
    print(f"\n4. محاكاة تزوير (تغيير اسم المريض إلى Ahmad بدلاً من Mohammad):")
    print(f"   نتيجة فحص الـ HMAC: {'✅ معتمد' if is_tampered_valid else '🚨 تم كشف التزوير فوراً! (HMAC Mismatch)'}")
    
    # 5. محاكاة تزوير: تم التلاعب بتاريخ الصورة
    tampered_date_patient = json.loads(json.dumps(sample_patient))
    tampered_date_patient["patient_demographics"]["study_date"] = "2024/05/01" # تغيير التاريخ
    is_date_tampered = engine.verify_record(tampered_date_patient, tag)
    print(f"\n5. محاكاة تزوير (تغيير تاريخ الفحص من 2024/04/31 إلى 2024/05/01):")
    print(f"   نتيجة فحص الـ HMAC: {'✅ معتمد' if is_date_tampered else '🚨 تم كشف التزوير فوراً! (HMAC Mismatch)'}")
    print("=" * 70)


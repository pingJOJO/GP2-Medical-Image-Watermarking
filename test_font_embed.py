import fitz
import subprocess
import os

test_html = """<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
<meta charset="UTF-8">
<style>
  body { font-family: 'Segoe UI', Tahoma, Arial, sans-serif; font-size: 11pt; color: #000; }
</style>
</head>
<body>
  <h1>التقنية الثالثة: PEE التضمين العكوس للبيانات</h1>
  <p>هذا نص عربي تجريبي واضح جدا للتأكد من الخطوط الحقيقية</p>
</body>
</html>"""

html_path = r"d:\تخرج عمر\test_font.html"
pdf_path = r"d:\تخرج عمر\test_font.pdf"
edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

with open(html_path, "w", encoding="utf-8") as f:
    f.write(test_html)

subprocess.run([
    edge_path,
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    f"--print-to-pdf={pdf_path}",
    html_path
])

doc = fitz.open(pdf_path)
page = doc[0]
print("Fonts in test_font.pdf:")
for f in page.get_fonts():
    print(f)


import os

file_path = "backend/services/extractor.py"

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

content = content.replace(
    r"C:\\Users\\ADMIN\\anaconda3\\Library\\bin\\ffmpeg.exe",
    "/usr/bin/ffmpeg"
).replace(
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    "/usr/bin/soffice"
).replace(
    r"C:\\Program Files\\Tesseract-OCR\\tesseract.exe",
    "/usr/bin/tesseract"
)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

print("✅ extractor.py đã được cập nhật cho Docker.")

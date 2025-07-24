import pytesseract
from pdf2image import convert_from_path

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def extract_pdf_with_ocr(file_path):
    print(f"📄 Đang OCR file PDF: {file_path}")
    try:
        images = convert_from_path(file_path, dpi=300)
        full_text = ""
        for i, img in enumerate(images):
            text = pytesseract.image_to_string(img, lang="vie")
            print(f"\n--- 📄 Trang {i+1} ---\n{text[:500]}")
            full_text += f"\n--- Trang {i+1} ---\n{text}"
        return full_text
    except Exception as e:
        print(f"❌ Lỗi khi OCR PDF: {e}")
        return ""

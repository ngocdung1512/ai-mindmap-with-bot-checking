import os
from typing import List
from langchain.docstore.document import Document

from langchain_community.document_loaders import (
    PyMuPDFLoader,
    Docx2txtLoader,
    UnstructuredPowerPointLoader,
    UnstructuredExcelLoader,
    UnstructuredWordDocumentLoader,
    UnstructuredHTMLLoader,
    UnstructuredMarkdownLoader,
    TextLoader,
    UnstructuredODTLoader,
)

from pdf2image import convert_from_path
import pytesseract
from PyPDF2 import PdfReader

# 🔧 Cấu hình Tesseract và Poppler
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPPLER_PATH = r"C:\Release-24.08.0-0\poppler-24.08.0\Library\bin"

# 🧠 OCR PDF dạng ảnh
def extract_text_from_pdf_ocr(file_path: str) -> List[Document]:
    try:
        images = convert_from_path(file_path, dpi=300, poppler_path=POPPLER_PATH)
        all_text = ""
        for i, img in enumerate(images):
            text = pytesseract.image_to_string(img, lang="vie")
            all_text += f"\n--- Trang {i+1} ---\n{text}"
        return [Document(page_content=all_text)]
    except Exception as e:
        print(f"❌ Lỗi OCR PDF: {e}")
        return []

# 📄 Kiểm tra PDF có chứa văn bản gốc không
def is_pdf_with_text(file_path: str) -> bool:
    try:
        reader = PdfReader(file_path)
        for page in reader.pages:
            if page.extract_text():
                return True
        return False
    except Exception as e:
        print(f"❌ Lỗi khi kiểm tra PDF text: {e}")
        return False

# 📥 Hàm chính load tài liệu theo định dạng
def load_document(file_path: str) -> List[Document]:
    ext = os.path.splitext(file_path)[1].lower()
    filename = os.path.basename(file_path)
    abs_path = os.path.abspath(file_path)

    if ext == ".pdf":
        if is_pdf_with_text(file_path):
            print("📄 PDF có text gốc, sử dụng PyMuPDFLoader")
            return PyMuPDFLoader(file_path).load()
        else:
            print("📄 PDF dạng ảnh, đang chạy OCR...")
            return extract_text_from_pdf_ocr(file_path)

    elif ext == ".docx":
        return Docx2txtLoader(file_path).load()

    elif ext == ".doc":
        return UnstructuredWordDocumentLoader(file_path).load()

    elif ext in [".ppt", ".pptx", ".pptm"]:
        return UnstructuredPowerPointLoader(file_path).load()

    elif ext in [".xls", ".xlsx", ".xlsm"]:
        return UnstructuredExcelLoader(file_path).load()

    elif ext == ".csv":
        import pandas as pd
        try:
            df = pd.read_csv(file_path).fillna("")
            docs = []
            for _, row in df.iterrows():
                content = "\n".join([f"{col}: {row[col]}" for col in df.columns])
                docs.append(Document(
                    page_content=content,
                    metadata={
                        "source": file_path,
                        "filename": filename,
                        "filepath": abs_path,
                        "type": "csv"
                    }
                ))
            return docs
        except Exception as e:
            print(f"❌ Lỗi khi đọc CSV: {e}")
            return []

    elif ext == ".odt":
        return UnstructuredODTLoader(file_path).load()

    elif ext == ".html":
        return UnstructuredHTMLLoader(file_path).load()

    elif ext == ".txt":
        return TextLoader(file_path).load()

    else:
        raise ValueError("❌ Định dạng file không được hỗ trợ.")

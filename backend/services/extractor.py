import os
import tempfile
import shutil
import subprocess
import logging
from typing import List
from dotenv import load_dotenv

import pytesseract
from PIL import Image
import requests
from bs4 import BeautifulSoup
from youtube_transcript_api import YouTubeTranscriptApi
import yt_dlp
from openai import OpenAI

from backend.services.document_loader import load_document, is_pdf_with_text
from backend.services.ocr_fallback import extract_pdf_with_ocr

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)
load_dotenv()

FFMPEG_PATH = r"C:\\Users\\ADMIN\\anaconda3\\Library\\bin\\ffmpeg.exe"
LIBREOFFICE_PATH = r"C:\Program Files\LibreOffice\program\soffice.exe"
pytesseract.pytesseract.tesseract_cmd = r"C:\\Program Files\\Tesseract-OCR\\tesseract.exe"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    logger.error("Không tìm thấy biến môi trường OPENAI_API_KEY!")

client = OpenAI(api_key=OPENAI_API_KEY)

def save_upload_file_tmp(upload_file) -> str:
    suffix = os.path.splitext(upload_file.filename)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(upload_file.file, tmp)
        return tmp.name

LIBREOFFICE_PATH = r"C:\Program Files\LibreOffice\program\soffice.exe"  # Đường dẫn tuyệt đối

def convert_ppt_to_pptx_if_needed(file_path: str) -> str:
    if file_path.lower().endswith(".ppt"):
        converted_path = file_path + "x"
        try:
            logger.info(f"⚙️ Đang convert: {file_path} ➝ {converted_path}")
            result = subprocess.run([
                LIBREOFFICE_PATH, "--headless", "--convert-to", "pptx", file_path,
                "--outdir", os.path.dirname(file_path)
            ], capture_output=True, text=True, check=True)

            logger.info(f"🔧 STDOUT:\n{result.stdout}")
            logger.info(f"❗ STDERR:\n{result.stderr}")

            if os.path.exists(converted_path):
                logger.info(f"✅ Đã tạo file .pptx: {converted_path}")
                return converted_path
            else:
                logger.warning(f"❌ Không tìm thấy file .pptx sau khi convert.")
                return file_path
        except Exception as e:
            logger.error(f"Lỗi khi convert .ppt ➝ .pptx: {e}")
            return file_path
    return file_path


def convert_doc_or_xls_to_new_format(file_path: str) -> str:
    if file_path.lower().endswith((".doc", ".xls")):
        try:
            subprocess.run([
                "soffice", "--headless", "--convert-to", "docx" if file_path.endswith(".doc") else "xlsx", file_path,
                "--outdir", os.path.dirname(file_path)
            ], check=True)
            new_path = file_path + ("x" if file_path.endswith(".doc") else "x")
            return new_path if os.path.exists(new_path) else file_path
        except Exception as e:
            logger.error(f"Lỗi convert {file_path}: {e}")
    return file_path

def extract_text_from_upload_file(upload_file) -> str:
    tmp_path = save_upload_file_tmp(upload_file)
    try:
        ext = os.path.splitext(tmp_path)[1].lower()
        if ext == ".pdf":
            if is_pdf_with_text(tmp_path):
                docs: List = load_document(tmp_path)
                return "\n".join(doc.page_content for doc in docs)
            return extract_pdf_with_ocr(tmp_path)
        elif ext in [".ppt"]:
            tmp_path = convert_ppt_to_pptx_if_needed(tmp_path)
        elif ext in [".doc", ".xls"]:
            tmp_path = convert_doc_or_xls_to_new_format(tmp_path)

        docs: List = load_document(tmp_path)
        return "\n".join(doc.page_content for doc in docs)
    except Exception as e:
        logger.error(f"Lỗi extract từ file {upload_file.filename}: {e}")
        return ""
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass

def extract_text_from_url(url: str) -> str:
    try:
        res = requests.get(url, timeout=10)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        return soup.get_text(separator="\n")
    except Exception as e:
        logger.error(f"Lỗi extract từ web {url}: {e}")
        return ""

def summarize_webpage(url: str) -> str:
    try:
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        res.raise_for_status()
        text = BeautifulSoup(res.text, "html.parser").get_text(separator="\n")
        if not text.strip():
            return "Không lấy được nội dung."
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Bạn là trợ lý tóm tắt văn bản."},
                {"role": "user", "content": f"Tóm tắt nội dung sau:\n{text[:3000]}"}
            ],
            max_tokens=500,
            temperature=0.2
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"Tóm tắt web lỗi: {e}")
        return "Đã xảy ra lỗi khi tóm tắt."

def extract_youtube_transcript_or_whisper(url: str) -> str:
    try:
        video_id = extract_video_id(url)
        if video_id:
            transcript = " ".join([item["text"] for item in YouTubeTranscriptApi.get_transcript(video_id)])
            if transcript.strip():
                return transcript
    except Exception:
        logger.warning("Không có phụ đề, thử dùng Whisper")

    try:
        audio_path = download_audio_from_youtube(url)
        return transcribe_audio_with_whisper(audio_path) if audio_path else ""
    except Exception as e:
        logger.error(f"Lỗi Whisper YouTube: {e}")
        return ""

def extract_video_id(url: str) -> str:
    import re
    match = re.search(r"(?:v=|/)([0-9A-Za-z_-]{11})", url)
    return match.group(1) if match else ""

def download_audio_from_youtube(url: str) -> str:
    tmp_dir = tempfile.mkdtemp()
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(tmp_dir, "audio.%(ext)s"),
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "wav",
            "preferredquality": "192",
        }],
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": FFMPEG_PATH,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        for f in os.listdir(tmp_dir):
            if f.endswith(".wav"):
                compressed = os.path.join(tmp_dir, "audio_trimmed.wav")
                compress_and_trim_audio(os.path.join(tmp_dir, f), compressed)
                return compressed
        return ""
    except Exception as e:
        logger.error(f"Lỗi tải audio: {e}")
        shutil.rmtree(tmp_dir)
        return ""

def compress_and_trim_audio(input_path: str, output_path: str, duration_sec: int = 300):
    subprocess.run([
        FFMPEG_PATH, "-i", input_path,
        "-ac", "1", "-ar", "16000", "-t", str(duration_sec), "-y", output_path
    ], check=True)

def transcribe_audio_with_whisper(audio_path: str) -> str:
    try:
        with open(audio_path, "rb") as f:
            transcript = client.audio.transcriptions.create(
                file=f,
                model="whisper-1"
                # ❌ Không truyền language="vi"
            )
            return transcript.text
    except Exception as e:
        logger.error(f"Whisper error: {e}")
        return ""

def extract_text_from_image_bytes(image_bytes: bytes) -> str:
    from io import BytesIO
    try:
        img = Image.open(BytesIO(image_bytes))
        return pytesseract.image_to_string(img)
    except Exception as e:
        logger.error(f"OCR image bytes error: {e}")
        return ""

def speech_to_text_from_upload_file(upload_file) -> str:
    tmp_dir = tempfile.mkdtemp()
    try:
        suffix = os.path.splitext(upload_file.filename)[1]
        tmp_input = os.path.join(tmp_dir, f"input{suffix}")
        tmp_out = os.path.join(tmp_dir, "audio_trimmed.wav")

        with open(tmp_input, "wb") as f:
            shutil.copyfileobj(upload_file.file, f)

        compress_and_trim_audio(tmp_input, tmp_out)

        with open(tmp_out, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                file=audio_file,
                model="whisper-1"
                # ❌ Không truyền language="vi"
            )
        return transcript.text
    except Exception as e:
        logger.error(f"Whisper audio error: {e}")
        return ""
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

def speech_to_text_from_video_file(upload_file) -> str:
    tmp_dir = tempfile.mkdtemp()
    try:
        suffix = os.path.splitext(upload_file.filename)[1]
        video_path = os.path.join(tmp_dir, f"video{suffix}")
        audio_path = os.path.join(tmp_dir, "audio.wav")
        trimmed_path = os.path.join(tmp_dir, "audio_trimmed.wav")

        with open(video_path, "wb") as f:
            shutil.copyfileobj(upload_file.file, f)

        subprocess.run([
            FFMPEG_PATH, "-i", video_path, "-vn", "-acodec", "pcm_s16le",
            "-ar", "16000", "-ac", "1", "-y", audio_path
        ], check=True)

        compress_and_trim_audio(audio_path, trimmed_path)

        with open(trimmed_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                file=audio_file,
                model="whisper-1"
                # ❌ Không truyền language="vi"
            )
        return transcript.text
    except Exception as e:
        logger.error(f"Whisper video error: {e}")
        return ""
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

def summarize_text_with_gpt(text: str) -> str:
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Bạn là trợ lý tóm tắt văn bản."},
                {"role": "user", "content": f"Tóm tắt nội dung sau:\n{text[:3000]}"}
            ],
            max_tokens=500,
            temperature=0.2
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"GPT summarize error: {e}")
        return ""

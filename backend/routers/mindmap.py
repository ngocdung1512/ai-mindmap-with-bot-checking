from fastapi import APIRouter, UploadFile, File
from pydantic import BaseModel
from backend.services import extractor
from backend.services.mindmap_generator import create_mindmap_from_text
from backend.services.web_search import search_web
import textwrap

router = APIRouter()

# ==== Input Schemas ====
class UrlRequest(BaseModel):
    url: str

class TextRequest(BaseModel):
    text: str

class AskRequest(BaseModel):
    prompt: str
    search_on_web: bool = False

class SubtopicRequest(BaseModel):
    text: str
    prompt: str
    format: str = None
    search_on_web: bool = False

# ==== Constants ====
MAX_CHUNK_CHAR = 3000

# ==== Shared Utility ====
def generate_mindmap_chunks(text: str, root_name: str = "Mindmap"):
    chunks = textwrap.wrap(text, width=MAX_CHUNK_CHAR)
    mindmap_children = []

    for i, chunk in enumerate(chunks):
        try:
            sub_map = create_mindmap_from_text(chunk)
            if sub_map.get("children"):
                mindmap_children.append({
                    "text": f"Phần {i+1}",
                    "children": sub_map["children"]
                })
        except Exception:
            continue

    return {
        "root": root_name,
        "children": mindmap_children,
        "theme": "creately"
    }

# ==== Upload Handlers ====
@router.post("/upload/{format}")
async def upload_file(format: str, file: UploadFile = File(...)):
    text = extractor.extract_text_from_upload_file(file)
    mindmap = generate_mindmap_chunks(text, file.filename)
    mindmap["text"] = text
    return mindmap

@router.post("/upload/text")
async def upload_text(file: UploadFile = File(...)):
    try:
        content = await file.read()
        text = content.decode("utf-8")
        mindmap = generate_mindmap_chunks(text, file.filename)
        mindmap["text"] = text
        return mindmap
    except Exception as e:
        return {
            "root": "Không tạo được sơ đồ",
            "children": [{"text": f"Lỗi: {str(e)}"}]
        }

@router.post("/upload/audio")
async def upload_audio(file: UploadFile = File(...)):
    transcript = extractor.speech_to_text_from_upload_file(file)
    mindmap = generate_mindmap_chunks(transcript, file.filename)
    mindmap["transcript"] = transcript
    return mindmap

@router.post("/upload/video")
async def upload_video(file: UploadFile = File(...)):
    transcript = extractor.speech_to_text_from_video_file(file)
    mindmap = generate_mindmap_chunks(transcript, file.filename)
    mindmap["transcript"] = transcript
    return mindmap

# ==== URL Handlers ====
@router.post("/url/youtube")
async def youtube_auto(req: UrlRequest):
    text = extractor.extract_youtube_transcript_or_whisper(req.url)
    mindmap = generate_mindmap_chunks(text, "YouTube")
    return mindmap

@router.post("/url/web")
async def web_auto(req: UrlRequest):
    text = extractor.extract_text_from_url(req.url)
    mindmap = generate_mindmap_chunks(text, "Website")
    return mindmap

# ==== Tạo mindmap từ văn bản đơn lẻ ====
@router.post("/mindmap/text")
async def generate_mindmap(req: TextRequest):
    return generate_mindmap_chunks(req.text)

# ==== MindMap Vạn Năng (Hỏi chủ đề bất kỳ) ====
@router.post("/ask")
async def ask_mindmap(req: AskRequest):
    try:
        full_prompt = req.prompt
        if req.search_on_web:
            web_info = await search_web(req.prompt)
            full_prompt += f"\n\nThông tin từ web:\n{web_info}"

        return create_mindmap_from_text(full_prompt)

    except Exception as e:
        return {
            "root": "Không tạo được sơ đồ",
            "children": [{"text": f"Lỗi: {str(e)}"}]
        }

# ==== Mindmap từ 1 node cụ thể trong nội dung đã extract ====
@router.post("/subtopic")
async def subtopic_mindmap(req: SubtopicRequest):
    try:
        full_prompt = (
            f"Bạn hãy đọc nội dung sau đây (lấy từ một tài liệu học tập) và tạo sơ đồ tư duy CHỈ LIÊN QUAN ĐẾN CHỦ ĐỀ ĐƯỢC HỎI BÊN DƯỚI.\n\n"
            f"⚠️ Hãy bỏ qua các phần khác không liên quan nếu có.\n"
            f"⚠️ Nếu không đủ thông tin để tạo sơ đồ, trả về đúng JSON:\n"
            f'{{"root": "Không tạo được sơ đồ", "children": [{{"text": "Nội dung không đủ chi tiết để tạo sơ đồ như yêu cầu."}}]}}\n\n'
            f"📌 Chủ đề cần hỏi sâu: {req.prompt}\n\n"
            f"📄 Nội dung tài liệu:\n{req.text}"
        )

        if req.search_on_web:
            web_info = await search_web(req.prompt)
            full_prompt += f"\n\n🌐 Thông tin bổ sung từ web:\n{web_info}"

        return create_mindmap_from_text(full_prompt)

    except Exception as e:
        return {
            "root": "Không tạo được sơ đồ",
            "children": [{"text": f"Lỗi: {str(e)}"}]
        }

# ==== Tóm tắt nội dung ====
@router.post("/summarize")
async def summarize_text(req: TextRequest):
    summary = extractor.summarize_text_with_gpt(req.text)
    return {"summary": summary}

@router.post("/summarize/web")
async def summarize_web(req: UrlRequest):
    summary = extractor.summarize_webpage(req.url)
    return {"summary": summary}

from fastapi import APIRouter, UploadFile, File, Body
from pydantic import BaseModel
from backend.services import extractor
from backend.services.mindmap_generator import create_mindmap_from_text
import textwrap
from backend.services.web_search import search_web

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
MAX_CHUNK_CHAR = 3000  # ~1500 tokens

# ==== Shared Utility ====
def generate_mindmap_chunks(text: str, root_name: str = "Mindmap"):
    chunks = textwrap.wrap(text, width=MAX_CHUNK_CHAR)
    mindmap_children = []

    for i, chunk in enumerate(chunks):
        try:
            sub_map = create_mindmap_from_text(chunk)
            if (
                sub_map.get("children")
                and not (
                    len(sub_map["children"]) == 1 and
                    sub_map["children"][0].get("text") == "GPT trả về sai định dạng JSON"
                )
            ):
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

# ==== File Upload Routes ====
@router.post("/upload/doc")
async def upload_doc(file: UploadFile = File(...)):
    text = extractor.extract_text_from_upload_file(file)
    mindmap = generate_mindmap_chunks(text, file.filename)
    mindmap["text"] = text
    return mindmap

@router.post("/upload/pdf")
async def upload_pdf(file: UploadFile = File(...)):
    text = extractor.extract_text_from_upload_file(file)
    mindmap = generate_mindmap_chunks(text, file.filename)
    mindmap["text"] = text
    return mindmap

@router.post("/upload/ppt")
async def upload_ppt(file: UploadFile = File(...)):
    text = extractor.extract_text_from_upload_file(file)
    mindmap = generate_mindmap_chunks(text, file.filename)
    mindmap["text"] = text
    return mindmap

@router.post("/upload/csv")
async def upload_csv(file: UploadFile = File(...)):
    text = extractor.extract_text_from_upload_file(file)
    mindmap = generate_mindmap_chunks(text, file.filename)
    mindmap["text"] = text
    return mindmap

@router.post("/upload/excel")
async def upload_excel(file: UploadFile = File(...)):
    text = extractor.extract_text_from_upload_file(file)
    mindmap = generate_mindmap_chunks(text, file.filename)
    mindmap["text"] = text
    return mindmap

@router.post("/upload/markdown")
async def upload_markdown(file: UploadFile = File(...)):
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

# ==== Audio Upload ====
@router.post("/upload/audio")
async def upload_audio(file: UploadFile = File(...)):
    transcript = extractor.speech_to_text_from_upload_file(file)
    try:
        mindmap = generate_mindmap_chunks(transcript, file.filename)
        mindmap["transcript"] = transcript
        return mindmap
    except Exception as e:
        return {
            "transcript": transcript,
            "root": "Không tạo được sơ đồ",
            "children": [{"text": f"Lỗi: {str(e)}"}]
        }

# ==== Video Upload ====
@router.post("/upload/video")
async def upload_video(file: UploadFile = File(...)):
    transcript = extractor.speech_to_text_from_video_file(file)
    try:
        mindmap = generate_mindmap_chunks(transcript, file.filename)
        mindmap["transcript"] = transcript
        return mindmap
    except Exception as e:
        return {
            "transcript": transcript,
            "root": "Không tạo được sơ đồ",
            "children": [{"text": f"Lỗi: {str(e)}"}]
        }

# ==== URL-based Input ====
@router.post("/url/youtube")
async def youtube_auto(req: UrlRequest):
    text = extractor.extract_youtube_transcript_or_whisper(req.url)
    try:
        return generate_mindmap_chunks(text, "YouTube")
    except Exception as e:
        return {
            "root": "Không tạo được sơ đồ",
            "children": [{"text": f"Lỗi: {str(e)}"}]
        }

@router.post("/url/web")
async def web_content(req: UrlRequest):
    text = extractor.extract_text_from_url(req.url)
    try:
        return generate_mindmap_chunks(text, "Website")
    except Exception as e:
        return {
            "root": "Không tạo được sơ đồ",
            "children": [{"text": f"Lỗi: {str(e)}"}]
        }

# ==== Raw Text Mindmap ====
@router.post("/mindmap/text")
async def generate_mindmap(req: TextRequest):
    try:
        return generate_mindmap_chunks(req.text)
    except Exception as e:
        return {
            "root": "Không tạo được sơ đồ",
            "children": [{"text": f"Lỗi: {str(e)}"}]
        }

# ==== Summarization Endpoints ====
@router.post("/summarize")
async def summarize_text(req: TextRequest):
    summary = extractor.summarize_text_with_gpt(req.text)
    return {"summary": summary}

@router.post("/summarize/web")
async def summarize_web(req: UrlRequest):
    summary = extractor.summarize_webpage(req.url)
    return {"summary": summary}

# ==== Mindmap by Prompt ====
@router.post("/ask")
async def ask_mindmap(req: AskRequest):
    try:
        prompt = req.prompt
        if req.search_on_web:
            web_info = await search_web(prompt)
            prompt += f"\n\nThông tin từ web: {web_info}"
        return create_mindmap_from_text(prompt)
    except Exception as e:
        return {
            "root": "Không tạo được sơ đồ",
            "children": [{"text": f"Lỗi: {str(e)}"}]
        }

@router.post("/subtopic")
async def mindmap_subtopic(req: SubtopicRequest):
    try:
        # ✅ Prompt siết chặt – nếu không đủ nội dung thì không tạo mindmap
        full_prompt = (
            f"Hãy tạo một sơ đồ mindmap CHI TIẾT và ĐA CẤP từ nội dung dưới đây.\n\n"
            f"Yêu cầu:\n"
            f"- Sơ đồ cần có các nhánh chính, mỗi nhánh chính có nhánh phụ, nếu có thể hãy thêm ví dụ, phân tích.\n"
            f"- CHỈ tạo sơ đồ nếu nội dung đủ chi tiết.\n"
            f"- Nếu nội dung quá trừu tượng, không rõ ý hoặc không đủ để tạo sơ đồ, trả về đúng JSON sau:\n"
            f'{{"root": "Không tạo được sơ đồ", "children": [{{"text": "Nội dung không đủ chi tiết để tạo sơ đồ như yêu cầu."}}]}}\n\n'
            f"Yêu cầu sơ đồ: {req.prompt}\n\n"
            f"Nội dung file:\n{req.text}"
        )

        if req.search_on_web:
            web_info = await search_web(req.prompt)
            full_prompt += f"\n\nThông tin từ web: {web_info}"

        return create_mindmap_from_text(full_prompt)

    except Exception as e:
        return {
            "root": "Không tạo được sơ đồ",
            "children": [{"text": f"Lỗi: {str(e)}"}]
        }

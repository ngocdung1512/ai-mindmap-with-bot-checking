from fastapi import APIRouter, UploadFile, File
from pydantic import BaseModel
from typing import Literal
from openai import OpenAI
import os
from backend.services.extractor import extract_text_from_upload_file


router = APIRouter()


class SummarizeRequest(BaseModel):
    text: str
    mode: Literal["paragraph", "bullets", "custom"] = "paragraph"
    length: int = 1  # 0 short, 1 medium, 2 long
    custom_prompt: str | None = None


def build_summarize_system(mode: str, length: int, custom_prompt: str | None) -> str:
    length = max(0, min(int(length or 1), 2))
    length_hint = [
        "Tóm tắt thật ngắn gọn (1-3 câu).",
        "Tóm tắt cô đọng (3-6 câu).",
        "Tóm tắt chi tiết (6-10 câu nhưng không lan man).",
    ][length]

    if mode == "bullets":
        style = "Xuất ra danh sách gạch đầu dòng rõ ý; mỗi ý ngắn gọn."
    elif mode == "custom" and custom_prompt:
        style = custom_prompt
    else:
        style = "Viết dạng đoạn văn mạch lạc."

    return (
        "Bạn là trợ lý tóm tắt văn bản tiếng Việt và tiếng Anh. "
        "Giữ nguyên sự thật, không bịa. Hạn chế trích nguyên văn dài. "
        f"{length_hint} {style}"
    )


@router.post("/summarize")
async def summarize(req: SummarizeRequest):
    if not req.text or not req.text.strip():
        return {"summary": ""}
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    system_prompt = build_summarize_system(req.mode, req.length, req.custom_prompt)
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": req.text[:12000]},
        ],
        temperature=0.2,
        max_tokens=900,
    )
    return {"summary": completion.choices[0].message.content.strip()}


@router.post("/summarize/upload")
async def summarize_upload(file: UploadFile = File(...), mode: str = "paragraph", length: int = 1):
    text = extract_text_from_upload_file(file)
    return await summarize(SummarizeRequest(text=text, mode=mode, length=length))



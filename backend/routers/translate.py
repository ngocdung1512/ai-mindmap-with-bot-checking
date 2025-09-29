from fastapi import APIRouter
from pydantic import BaseModel
from typing import Literal
from openai import OpenAI
import os


router = APIRouter()


class TranslateRequest(BaseModel):
    text: str
    source: str = "auto"  # auto, vi, en, ja, ko, zh, fr, de, es, ru, th, id, ms, hi
    target: str = "en"
    tone: Literal["neutral", "formal", "casual"] = "neutral"


def build_translate_system(source: str, target: str, tone: str) -> str:
    tone_map = {
        "neutral": "Trung tính, tự nhiên.",
        "formal": "Trang trọng, lịch sự.",
        "casual": "Thân mật, đời thường."}
    src = "Tự phát hiện" if source == "auto" else source
    return (
        "Bạn là trợ lý dịch thuật chuyên nghiệp. "
        f"Ngôn ngữ nguồn: {src}. Ngôn ngữ đích: {target}. "
        f"Giữ nguyên nghĩa và tên riêng; định dạng, số liệu không đổi. "
        f"Giọng điệu: {tone_map.get(tone, 'Trung tính')}. "
        "Chỉ trả về bản dịch, không kèm giải thích."
    )


@router.post("/translate")
async def translate(req: TranslateRequest):
    if not req.text or not req.text.strip():
        return {"result": ""}
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    system_prompt = build_translate_system(req.source, req.target, req.tone)
    if req.source == "auto":
        user_content = f"Dịch sang {req.target} đoạn sau:\n{req.text}"
    else:
        user_content = f"Dịch từ {req.source} sang {req.target} đoạn sau:\n{req.text}"

    completion = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        temperature=0.2,
        max_tokens=2000,
    )
    return {"result": completion.choices[0].message.content.strip()}



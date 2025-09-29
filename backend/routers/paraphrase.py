from fastapi import APIRouter
from pydantic import BaseModel
import os
from openai import OpenAI


router = APIRouter()


class ParaphraseRequest(BaseModel):
    text: str
    mode: str = "standard"  # standard, fluency, formal, academic, simple, creative, expand, shorten, humanize, custom
    level: int = 2  # 0..4 synonym intensity
    language: str | None = None  # vi, en, auto


def build_style_instructions(mode: str) -> str:
    mode = (mode or "standard").lower()
    mapping = {
        "standard": "Giữ nghĩa gốc, thay đổi cấu trúc câu tự nhiên.",
        "fluency": "Tối ưu ngữ pháp, độ mượt, đơn giản hóa nhẹ.",
        "formal": "Dùng văn phong trang trọng, mạch lạc, tránh khẩu ngữ.",
        "academic": "Văn phong học thuật, khách quan, thuật ngữ chuẩn, tránh lặp.",
        "simple": "Câu ngắn, từ vựng đơn giản, dễ hiểu.",
        "creative": "Đa dạng hóa cấu trúc và từ vựng vừa phải, vẫn đúng nghĩa.",
        "expand": "Mở rộng, làm rõ luận điểm nhưng không thêm thông tin bịa đặt.",
        "shorten": "Rút gọn tối đa nhưng đủ ý quan trọng.",
        "humanize": "Tự nhiên, giống người viết, ấm áp, dễ tiếp cận.",
        "custom": "Tối ưu chất lượng chung, tránh lặp, tự nhiên."
    }
    return mapping.get(mode, mapping["standard"]) 


@router.post("/paraphrase")
async def paraphrase_text(req: ParaphraseRequest):
    if not req.text or not req.text.strip():
        return {"result": ""}

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    style = build_style_instructions(req.mode)
    synonym_scale = max(0, min(int(req.level or 0), 4))

    system_prompt = (
        "Bạn là trợ lý AI chuyên paraphrase. Nhiệm vụ: viết lại đoạn văn giữ nguyên ý, "
        "tránh đạo văn, tránh lặp từ. Không bịa thông tin. Không thay đổi số liệu, ký hiệu. "
        f"Mức thay thế từ đồng nghĩa: {synonym_scale}/4. "
        f"Hướng dẫn phong cách: {style} "
        "Nếu đầu vào nằm trong markdown/code, giữ nguyên code và định dạng. "
        "Trả về chỉ nội dung đã paraphrase, không thêm lời giải thích."
    )

    user_lang = (req.language or "auto").lower()
    language_hint = ""
    if user_lang in ("vi", "en"):
        language_hint = f"Viết đầu ra bằng ngôn ngữ: {user_lang}."

    try:
        completion = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"{language_hint}\n\nNội dung:\n{req.text}"},
            ],
            temperature=0.6 if req.mode in ("formal", "academic", "shorten") else 0.8,
            max_tokens=1200,
        )
        output = completion.choices[0].message.content.strip()
        return {"result": output}
    except Exception as e:
        return {"error": f"Lỗi paraphrase: {str(e)}"}



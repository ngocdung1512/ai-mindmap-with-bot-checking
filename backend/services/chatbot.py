import os
from openai import AsyncOpenAI
from dotenv import load_dotenv
from backend.services.web_search import search_web

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

client = AsyncOpenAI(api_key=OPENAI_API_KEY)

REALTIME_KEYWORDS = ["hôm nay", "ngày mai", "giờ", "thời gian", "giá", "ai là", "hiện tại", "weather", "today", "now", "current", "bitcoin", "usd", "vàng"]

def should_use_search(prompt: str) -> bool:
    prompt_lower = prompt.lower()
    return any(keyword in prompt_lower for keyword in REALTIME_KEYWORDS)

async def get_chatbot_response(prompt: str) -> str:
    if should_use_search(prompt):
        search_result = await search_web(prompt)
        prompt = f"Câu hỏi: {prompt}\nDưới đây là thông tin tôi tìm được trên Internet:\n{search_result}\n\nHãy trả lời ngắn gọn và dễ hiểu dựa trên nội dung trên."

    try:
        completion = await client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "Bạn là một trợ lý AI thân thiện và thông minh, trả lời ngắn gọn, dễ hiểu."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=800
        )
        return completion.choices[0].message.content.strip()

    except Exception as e:
        return f"Lỗi khi gọi OpenAI: {str(e)}"

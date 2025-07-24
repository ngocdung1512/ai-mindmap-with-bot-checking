import os
import httpx
import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)
SERPER_API_KEY = os.getenv("SERPER_API_KEY")

async def search_web(query: str) -> str:
    if not SERPER_API_KEY:
        return "❌ Chưa cấu hình SERPER_API_KEY trong .env"

    url = "https://google.serper.dev/search"
    headers = {
        "X-API-KEY": SERPER_API_KEY,
        "Content-Type": "application/json"
    }
    payload = { "q": query }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers=headers)
            data = response.json()
    except Exception as e:
        logger.error(f"❌ Lỗi khi gọi Serper API: {e}")
        return f"❌ Lỗi khi tìm kiếm: {str(e)}"

    try:
        if "answerBox" in data:
            if data["answerBox"].get("answer"):
                return data["answerBox"]["answer"]
            if data["answerBox"].get("snippet"):
                return data["answerBox"]["snippet"]

        # Lấy nhiều kết quả hữu ích từ mục organic
        if data.get("organic"):
            top_results = data["organic"][:3]  # lấy tối đa 3 kết quả
            snippets = [f"- {item.get('snippet', '')}" for item in top_results if item.get('snippet')]
            if snippets:
                return "\n".join(snippets)

        return "⚠️ Không tìm thấy thông tin phù hợp trên web."

    except Exception as e:
        logger.error(f"❌ Lỗi xử lý kết quả tìm kiếm: {e}")
        return "❌ Lỗi khi phân tích dữ liệu tìm kiếm."

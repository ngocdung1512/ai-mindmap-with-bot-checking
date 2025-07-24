import os
import httpx
from dotenv import load_dotenv

load_dotenv()
SERPER_API_KEY = os.getenv("SERPER_API_KEY")

async def search_web(query: str) -> str:
    if not SERPER_API_KEY:
        return "Chưa cấu hình Serper API key."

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

        if "answerBox" in data and data["answerBox"].get("answer"):
            return data["answerBox"]["answer"]
        elif "answerBox" in data and data["answerBox"].get("snippet"):
            return data["answerBox"]["snippet"]
        elif data.get("organic"):
            return data["organic"][0].get("snippet", "Không tìm thấy kết quả phù hợp.")
        else:
            return "Không tìm thấy thông tin trên web."

    except Exception as e:
        return f"Lỗi khi tìm kiếm web: {str(e)}"

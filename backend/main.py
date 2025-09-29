import os
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI
from starlette.middleware.sessions import SessionMiddleware

from backend.routers import mindmap
from backend.routers import auth

# 🔧 Load biến môi trường từ .env
load_dotenv()

# 🚀 Khởi tạo ứng dụng FastAPI
app = FastAPI(
    title="Mindmap AI Backend",
    description="API xử lý tài liệu, video, audio, web và tạo mindmap bằng AI",
    version="1.0.0",
)

# 🔐 Session middleware (dùng cho OAuth)
SESSION_SECRET = os.getenv("SESSION_SECRET", "change_this_in_env")
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET, max_age=60 * 60 * 24)

# 📁 Mount frontend & static folder
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
frontend_dir = os.path.join(base_dir, "frontend")

app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dir, "assets")), name="assets")
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

# 📦 Mount router xử lý mindmap
app.include_router(mindmap.router, prefix="/api/mindmap")
app.include_router(auth.router, prefix="/api/auth", tags=["auth"]) 

# 🌐 Trả về giao diện chính
@app.get("/")
async def serve_index():
    return FileResponse(os.path.join(frontend_dir, "landing/landing.html"))

# 🌐 Trang index (mindmap chính)
@app.get("/index")
async def serve_main_index():
    return FileResponse(os.path.join(frontend_dir, "index.html"))

# 🌐 Trang đăng nhập nhanh
@app.get("/login")
async def serve_login():
    return FileResponse(os.path.join(frontend_dir, "login.html"))

# 🌐 Trang Templates
@app.get("/templates")
async def serve_templates():
    return FileResponse(os.path.join(frontend_dir, "templates.html"))

# 🌐 Trang WriteBot
@app.get("/writebot")
async def serve_writebot():
    return FileResponse(os.path.join(frontend_dir, "writebot.html"))

# ✅ Kiểm tra nếu prompt yêu cầu thông tin thời gian thực
def needs_web_search(prompt: str) -> bool:
    realtime_keywords = [
        "hôm nay", "hiện tại", "thời tiết", "giá", "tổng thống", "mới nhất", "bây giờ",
        "news", "tin tức", "mấy giờ", "xảy ra", "lịch chiếu", "vàng", "tỷ giá", "crypto",
        "ai đang", "ai là", "trực tiếp", "chỉ số"
    ]
    return any(keyword in prompt.lower() for keyword in realtime_keywords)

# 🔍 Tìm kiếm web bằng Serper API
def search_web(query: str) -> str:
    try:
        api_key = os.getenv("SERPER_API_KEY")
        if not api_key:
            return "Chưa cấu hình Serper API key."

        headers = {"X-API-KEY": api_key}
        payload = {"q": query}
        res = requests.post("https://google.serper.dev/search", headers=headers, json=payload)
        data = res.json()

        if "answerBox" in data and data["answerBox"].get("answer"):
            return data["answerBox"]["answer"]
        if "answerBox" in data and data["answerBox"].get("snippet"):
            return data["answerBox"]["snippet"]
        if data.get("organic"):
            return data["organic"][0].get("snippet", "Tìm thấy kết quả nhưng không có mô tả.")
        return "Không tìm thấy thông tin trên web."
    except Exception as e:
        return f"Không thể tìm kiếm web: {str(e)}"

# 💬 Chatbot tích hợp GPT và web search nếu cần
@app.post("/chatbot")
async def chatbot(req: Request):
    data = await req.json()
    prompt = data.get("prompt", "").strip()

    if not prompt:
        return JSONResponse(status_code=400, content={"error": "Prompt không được để trống."})

    try:
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

        # 🎯 Tạo prompt hệ thống + nội dung web nếu cần
        if needs_web_search(prompt):
            web_info = search_web(prompt)
            system_prompt = (
                "Bạn là một trợ lý AI học rộng, lịch sự và tinh tế.\n"
                f"Thông tin từ Internet: \"{web_info}\"\n"
                "Hãy trả lời ngắn gọn, chuẩn mực, giàu chất văn học và dễ hiểu cho người dùng."
            )
        else:
            system_prompt = (
                "Bạn là một trợ lý AI học rộng, thông thái, giao tiếp chuẩn mực và văn minh.\n"
                "Khi trả lời, hãy dùng ngôn ngữ lịch sự, trong sáng và nhẹ nhàng như một người trí thức hỗ trợ tận tâm."
            )

        # ⛩ Gọi API OpenAI
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.8,
            max_tokens=800,
        )
        result = response.choices[0].message.content.strip()
        return {"response": result}

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"Lỗi khi gọi GPT: {str(e)}"})

# 🔧 Chạy thủ công bằng Python trực tiếp
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8014,reload=True)


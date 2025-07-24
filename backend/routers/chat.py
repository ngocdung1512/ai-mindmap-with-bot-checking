from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from backend.services.chatbot import get_chatbot_response

router = APIRouter()

@router.post("/chatbot")
async def chatbot(request: Request):
    try:
        data = await request.json()
        prompt = data.get("prompt", "").strip()

        if not prompt:
            return JSONResponse(status_code=400, content={"error": "Prompt không được để trống."})

        result = await get_chatbot_response(prompt)
        return {"response": result}

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"Lỗi xử lý chatbot: {str(e)}"})

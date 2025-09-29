# backend/routers/usage.py
from fastapi import APIRouter, Request, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from backend.services.ipgeo import reverse_geocode
from backend.services import usage_logger

router = APIRouter()

class GeoBody(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    accuracy: float | None = None  # mét

@router.post("/geolog")
async def geo_log(request: Request, body: GeoBody, background_tasks: BackgroundTasks):
    user = request.session.get("user") or {}
    email = user.get("email")
    if not email:
        raise HTTPException(status_code=401, detail="Not authenticated")

    # Reverse geocode (best-effort)
    address = {}
    try:
        addr = await reverse_geocode(body.lat, body.lon) or {}
        address = {
            "country":  addr.get("country"),
            "state":    addr.get("state"),
            "city":     addr.get("city"),
            "district": addr.get("district"),
            "ward":     addr.get("ward"),
            "address":  addr.get("address"),
        }
    except Exception:
        pass

    # ✅ Cập nhật dòng login gần nhất (không tạo dòng mới)
    background_tasks.add_task(
        usage_logger.log_geo,
        email,
        body.lat,
        body.lon,
        body.accuracy,
        address,
    )
    return {"ok": True}

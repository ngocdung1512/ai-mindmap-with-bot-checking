# backend/services/ipgeo.py
"""
Tiện ích địa lý:
- geolocate_ip(ip):  Ước lượng vị trí theo IP (city/tỉnh + lat/lon nếu có).
- reverse_geocode(lat, lon): Đổi lat/lon ra địa chỉ (quốc gia, tỉnh/thành, quận/huyện, phường/xã…).

Lưu ý:
- geolocate_ip dùng ipapi.co (miễn phí, có rate-limit).
- reverse_geocode dùng Nominatim (OpenStreetMap). Tôn trọng rate-limit của Nominatim.
  Có thể đặt biến môi trường NOMINATIM_EMAIL để thêm vào User-Agent.
"""

from __future__ import annotations
import os
from typing import Any, Dict, Optional

import httpx


# ----------------------------- helpers -----------------------------

def _to_float(x: Any) -> Optional[float]:
    """Chuyển chuỗi '10,123' hoặc '10.123' thành float. Sai thì trả None."""
    if x is None:
        return None
    try:
        if isinstance(x, str):
            x = x.replace(",", ".").strip()
        return float(x)
    except Exception:
        return None


def _pick_first(*vals: Optional[str]) -> Optional[str]:
    """Lấy giá trị đầu tiên không rỗng trong danh sách."""
    for v in vals:
        if v:
            s = str(v).strip()
            if s:
                return s
    return None


def _nominatim_headers() -> Dict[str, str]:
    # Nominatim yêu cầu User-Agent mô tả ứng dụng. Có thể thêm email để liên hệ.
    email = os.getenv("NOMINATIM_EMAIL", "").strip()
    ua = "ai-mindmap/1.0 (+https://example.com)"
    if email:
        ua = f"ai-mindmap/1.0 ({email})"
    return {"User-Agent": ua, "Accept-Language": "vi,en;q=0.8"}


# ---------------------- public API: IP geolocation ----------------------

async def geolocate_ip(ip: Optional[str]) -> Dict[str, Any]:
    """
    Ước lượng vị trí theo IP (ipapi.co). Trả về:
    {
      "country", "state", "city", "lat", "lon", "provider"
    }
    Nếu là localhost -> {}.
    """
    try:
        if not ip or ip in {"127.0.0.1", "::1", "0.0.0.0"}:
            return {}

        url = f"https://ipapi.co/{ip}/json/"
        async with httpx.AsyncClient(timeout=5) as c:
            r = await c.get(url)
        j = r.json()

        lat = _to_float(j.get("latitude"))
        lon = _to_float(j.get("longitude"))

        return {
            "country": j.get("country_name"),
            "state": j.get("region"),
            "city": j.get("city"),
            "lat": lat,
            "lon": lon,
            "provider": j.get("org"),
            "location_source": "ip" if (lat is None or lon is None) else "ip+approx",
        }
    except Exception:
        return {}


# --------------- public API: reverse geocode (lat/lon -> địa chỉ) ---------------

async def reverse_geocode(lat: Any, lon: Any) -> Dict[str, Any]:
    """
    Nominatim reverse geocoding. Trả về:
    {
      "lat", "lon", "country", "state", "city", "district", "ward",
      "address", "location_source": "gps"
    }
    Nếu đầu vào không hợp lệ hoặc lỗi mạng -> {}.
    """
    _lat = _to_float(lat)
    _lon = _to_float(lon)
    if _lat is None or _lon is None:
        return {}

    try:
        url = "https://nominatim.openstreetmap.org/reverse"
        params = {
            "lat": f"{_lat:.6f}",
            "lon": f"{_lon:.6f}",
            "format": "jsonv2",
            "zoom": "18",               # cố gắng lấy chi tiết tới cấp phường/xã
            "addressdetails": 1,
        }
        headers = _nominatim_headers()
        async with httpx.AsyncClient(timeout=8, headers=headers) as c:
            r = await c.get(url, params=params)
        data = r.json()

        addr = data.get("address", {}) if isinstance(data, dict) else {}

        # Ánh xạ thông dụng cho OSM (tuỳ khu vực, các key có thể khác):
        country = _pick_first(addr.get("country"))
        state   = _pick_first(addr.get("state"), addr.get("region"))
        city    = _pick_first(
            addr.get("city"),
            addr.get("town"),
            addr.get("municipality"),
            addr.get("province")  # phòng khi OSM dùng province
        )
        district = _pick_first(
            addr.get("county"),
            addr.get("district"),
            addr.get("state_district"),
            addr.get("city_district"),
        )
        ward = _pick_first(
            addr.get("suburb"),
            addr.get("neighbourhood"),
            addr.get("quarter"),
            addr.get("village"),
            addr.get("hamlet"),
            addr.get("township"),
            addr.get("ward"),  # đôi khi OSM có luôn "ward"
        )

        display_name = data.get("display_name")

        return {
            "lat": _lat,
            "lon": _lon,
            "country": country,
            "state": state,
            "city": city,
            "district": district,
            "ward": ward,
            "address": display_name,
            "location_source": "gps",
        }
    except Exception:
        return {}

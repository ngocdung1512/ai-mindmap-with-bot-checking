# backend/services/usage_logger.py
"""
Ghi log người dùng vào Google Sheets (các tab 'logins' và 'events').

ENV bắt buộc:
- GOOGLE_SHEETS_ID=...  (ID file Google Sheets)

ENV tuỳ chọn (chọn 1):
- GOOGLE_SHEETS_CREDENTIALS_PATH=secrets/service-account.json
- GOOGLE_SHEETS_CREDENTIALS_JSON={"type":"service_account",...}  # 1 dòng JSON

ENV khác:
- APP_TZ=Asia/Ho_Chi_Minh                      (mặc định)
- USAGE_LOGINS_SHEET=logins                    (đổi tên tab logins, vd: Bảng_1)
- USAGE_EVENTS_SHEET=events                    (đổi tên tab events)

Cài thư viện:
    pip install gspread google-auth tzdata
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any, Optional

import gspread
from gspread.utils import rowcol_to_a1
from google.oauth2.service_account import Credentials

# timezone (Py3.9+). Nếu Windows thiếu tzdata -> pip install tzdata
try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# Cho phép cấu hình tên worksheet qua .env
SHEET_LOGINS = os.getenv("USAGE_LOGINS_SHEET", "logins").strip() or "logins"
SHEET_EVENTS = os.getenv("USAGE_EVENTS_SHEET", "events").strip() or "events"

# ===== Header chuẩn =====
LOGINS_HEADER = [
    "timestamp", "email", "name", "provider", "ip", "user_agent",
    "lat", "lon", "accuracy_m",
    "country", "state", "city", "district", "ward", "address",
    "location_source"  # "ip" hoặc "gps"
]
EVENTS_HEADER = ["timestamp", "email", "feature", "meta_json"]


# ===== Internals ==============================================================

def _credentials() -> Credentials:
    creds_json = os.getenv("GOOGLE_SHEETS_CREDENTIALS_JSON")
    creds_path = os.getenv("GOOGLE_SHEETS_CREDENTIALS_PATH") or "secrets/service-account.json"

    if creds_json:
        info = json.loads(creds_json)
        return Credentials.from_service_account_info(info, scopes=SCOPES)

    if os.path.isfile(creds_path):
        return Credentials.from_service_account_file(creds_path, scopes=SCOPES)

    raise RuntimeError("Thiếu GOOGLE_SHEETS_CREDENTIALS_JSON hoặc GOOGLE_SHEETS_CREDENTIALS_PATH trong .env")


def _sheet():
    sheet_id = os.getenv("GOOGLE_SHEETS_ID")
    if not sheet_id:
        raise RuntimeError("Thiếu GOOGLE_SHEETS_ID trong .env")
    client = gspread.authorize(_credentials())
    return client.open_by_key(sheet_id)


def _now_iso() -> str:
    tzname = os.getenv("APP_TZ", "Asia/Ho_Chi_Minh")
    if ZoneInfo:
        try:
            return datetime.now(ZoneInfo(tzname)).isoformat(timespec="seconds")
        except Exception:
            pass
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _ensure_ws_and_header(sh, title: str, header: list[str]):
    """Đảm bảo worksheet tồn tại & header đúng chuẩn (khác thì cập nhật)."""
    try:
        ws = sh.worksheet(title)
    except gspread.exceptions.WorksheetNotFound:
        ws = sh.add_worksheet(title=title, rows=1000, cols=max(20, len(header)))
        end = rowcol_to_a1(1, len(header))
        ws.update(f"A1:{end}", [header])
        return ws

    current = ws.row_values(1)
    if current != header:
        ws.resize(1)
        end = rowcol_to_a1(1, len(header))
        ws.update(f"A1:{end}", [header])
    return ws


def _truncate(s: Optional[str], limit: int = 500) -> str:
    if not s:
        return ""
    return s if len(s) <= limit else (s[: limit - 1] + "…")


def _append_row(title: str, header: list[str], row: list[Any]) -> None:
    sh = _sheet()
    ws = _ensure_ws_and_header(sh, title, header)
    ws.append_row(row, value_input_option="USER_ENTERED")


# ===== Public API =============================================================

def log_login_user(
    user: dict,
    provider: str = "google",
    ip: str | None = None,
    user_agent: str | None = None,
    approx: dict | None = None,
) -> None:
    """
    Ghi log đăng nhập (dùng khi đã có dict user từ session/OAuth).
    approx: dữ liệu định vị xấp xỉ theo IP nếu có:
        {"lat":..,"lon":..,"country":..,"state":..,"city":..,"location_source":"ip|ip+approx"}
    """
    sh = _sheet()
    ws = _ensure_ws_and_header(sh, SHEET_LOGINS, LOGINS_HEADER)

    loc_src = None
    if approx:
        loc_src = approx.get("location_source") or "ip"

    row = [
        _now_iso(),
        user.get("email", ""),
        user.get("name", ""),
        provider or "google",
        ip or "",
        _truncate(user_agent),
        (approx or {}).get("lat"),
        (approx or {}).get("lon"),
        None,  # accuracy_m (GPS mới có)
        (approx or {}).get("country"),
        (approx or {}).get("state"),
        (approx or {}).get("city"),
        None, None, None,  # district/ward/address (GPS mới có)
        loc_src,
    ]
    ws.append_row(row, value_input_option="USER_ENTERED")


def log_login(
    email: str,
    name: Optional[str],
    provider: str = "google",
    meta: Optional[dict] = None,
) -> None:
    """
    Tương thích ngược với bản cũ.
    meta có thể chứa: ip, user_agent, lat, lon, accuracy_m, country, state, city, district, ward, address, location_source
    """
    meta = meta or {}
    sh = _sheet()
    ws = _ensure_ws_and_header(sh, SHEET_LOGINS, LOGINS_HEADER)

    row = [
        _now_iso(),
        email or "",
        name or "",
        provider or "google",
        meta.get("ip", "") or "",
        _truncate(meta.get("user_agent")),
        meta.get("lat"),
        meta.get("lon"),
        meta.get("accuracy_m"),
        meta.get("country"),
        meta.get("state"),
        meta.get("city"),
        meta.get("district"),
        meta.get("ward"),
        meta.get("address"),
        meta.get("location_source"),
    ]
    ws.append_row(row, value_input_option="USER_ENTERED")


def log_event(email: Optional[str], feature: str, meta: Optional[dict] = None) -> None:
    meta = meta or {}
    _append_row(
        SHEET_EVENTS,
        EVENTS_HEADER,
        [_now_iso(), email or "anonymous", feature or "", json.dumps(meta, ensure_ascii=False)],
    )


def _find_last_login_row(email: str) -> int | None:
    """Tìm hàng login gần nhất theo email để cập nhật GPS."""
    if not email:
        return None
    ws = _sheet().worksheet(SHEET_LOGINS)
    col = ws.col_values(2)  # cột email
    last = None
    for i, v in enumerate(col[1:], start=2):
        if v.strip().lower() == email.strip().lower():
            last = i
    return last


def log_geo(
    email: str,
    lat: float,
    lon: float,
    accuracy_m: float | None = None,
    address: dict | None = None,
) -> None:
    """
    Cập nhật vị trí GPS chính xác cho LẦN LOGIN GẦN NHẤT của email.
    address (nếu có): {"country","state","city","district","ward","address"}
    """
    if not email:
        return
    sh = _sheet()
    ws = _ensure_ws_and_header(sh, SHEET_LOGINS, LOGINS_HEADER)
    row = _find_last_login_row(email)
    if not row:
        return

    addr = address or {}
    # G..P: lat, lon, accuracy_m, country, state, city, district, ward, address, location_source
    start = "G" + str(row)
    end   = "P" + str(row)
    ws.update(
        f"{start}:{end}",
        [[
            lat, lon, accuracy_m,
            addr.get("country"), addr.get("state"), addr.get("city"),
            addr.get("district"), addr.get("ward"), addr.get("address"),
            "gps"
        ]],
    )

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
import os
import secrets
import httpx

router = APIRouter()


def get_google_oauth_config():
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")
    if not client_id or not client_secret or not redirect_uri:
        raise RuntimeError("Chưa cấu hình GOOGLE_CLIENT_ID/SECRET/REDIRECT_URI")
    return client_id, client_secret, redirect_uri


@router.get("/google/login")
async def google_login(request: Request):
    try:
        client_id, _, redirect_uri = get_google_oauth_config()
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

    state = secrets.token_urlsafe(16)
    request.session["oauth_state"] = state

    base_auth_url = "https://accounts.google.com/o/oauth2/v2/auth"
    scope = "openid email profile"
    params = (
        f"client_id={client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&response_type=code"
        f"&scope={scope.replace(' ', '+')}"
        f"&access_type=online"
        f"&include_granted_scopes=true"
        f"&state={state}"
        f"&prompt=consent"
    )
    return RedirectResponse(url=f"{base_auth_url}?{params}")


@router.get("/google/callback")
async def google_callback(request: Request, code: str = None, state: str = None):
    if code is None or state is None:
        raise HTTPException(status_code=400, detail="Thiếu code hoặc state")

    saved_state = request.session.get("oauth_state")
    if not saved_state or saved_state != state:
        raise HTTPException(status_code=400, detail="State không hợp lệ")

    try:
        client_id, client_secret, redirect_uri = get_google_oauth_config()
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

    token_url = "https://oauth2.googleapis.com/token"

    async with httpx.AsyncClient(timeout=20) as client:
        token_res = await client.post(
            token_url,
            data={
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        if token_res.status_code != 200:
            raise HTTPException(status_code=400, detail=f"Lỗi lấy token: {token_res.text}")

        tokens = token_res.json()
        access_token = tokens.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="Không nhận được access_token")

        userinfo_res = await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if userinfo_res.status_code != 200:
            raise HTTPException(status_code=400, detail="Không lấy được thông tin người dùng")

        userinfo = userinfo_res.json()

    # Lưu thông tin user vào session (tối thiểu)
    request.session["user"] = {
        "sub": userinfo.get("sub"),
        "email": userinfo.get("email"),
        "name": userinfo.get("name"),
        "picture": userinfo.get("picture"),
    }

    # Xóa state sau khi dùng
    if "oauth_state" in request.session:
        del request.session["oauth_state"]

    # Điều hướng về trang chủ hoặc trang profile nếu có
    redirect_to = os.getenv("POST_LOGIN_REDIRECT", "/")
    return RedirectResponse(url=redirect_to)


@router.get("/me")
async def get_me(request: Request):
    user = request.session.get("user")
    if not user:
        return JSONResponse(status_code=401, content={"authenticated": False})
    return {"authenticated": True, "user": user}


@router.post("/logout")
async def logout(request: Request):
    request.session.clear()
    return {"message": "Đã đăng xuất"}



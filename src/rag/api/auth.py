"""Xác thực admin: đăng nhập bằng mật khẩu (argon2) → JWT ngắn hạn; `require_admin` bảo vệ `/api/admin/*`.

JWT: HS256 cố định (không đọc từ .env), có `exp`, `iss`, `aud`; khóa JWT_SECRET lấy từ .env và phải ≥ 32 ký tự.
Đăng nhập luôn băm một mật khẩu giả khi không có tài khoản để thời gian phản hồi không lộ tên đăng nhập tồn tại.
"""
from __future__ import annotations

import logging
import time
from typing import Any

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

from ..config import get_settings
from .rate_limit import default_limit, limiter
from .repository_admin import AdminUser
from .schemas_admin import LoginRequest, MeOut, Role, TokenOut
from .services import Services, get_services

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin")

ALGORITHM = "HS256"
ISSUER = "rag-chatbot"
AUDIENCE = "rag-admin"
MIN_SECRET_CHARS = 32

NOT_CONFIGURED = "Trang quản trị chưa được cấu hình."
BAD_CREDENTIALS = "Sai tên đăng nhập hoặc mật khẩu."
UNAUTHORIZED = "Phiên đăng nhập không hợp lệ hoặc đã hết hạn."

ROLES: tuple[Role, ...] = ("viewer", "editor", "super_admin")  # quyền sau gồm mọi quyền trước
ROLE_LABELS = {"viewer": "Viewer", "editor": "Editor", "super_admin": "Super Admin"}

password_hasher = PasswordHash.recommended()
_DUMMY_HASH = password_hasher.hash("không-phải-mật-khẩu-thật")
_bearer = HTTPBearer(auto_error=False)


def login_limit() -> str:
    return get_settings().rate_limit_login


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def _secret() -> str:
    secret = get_settings().jwt_secret
    if len(secret) < MIN_SECRET_CHARS:
        raise HTTPException(status_code=503, detail=NOT_CONFIGURED)
    return secret


def create_token(username: str, now: float | None = None) -> tuple[str, int]:
    settings = get_settings()
    issued = int(now if now is not None else time.time())
    expires_in = settings.jwt_expire_minutes * 60
    claims = {"sub": username, "iat": issued, "exp": issued + expires_in, "iss": ISSUER, "aud": AUDIENCE}
    return jwt.encode(claims, _secret(), algorithm=ALGORITHM), expires_in


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, _secret(), algorithms=[ALGORITHM], audience=AUDIENCE, issuer=ISSUER,
                      options={"require": ["exp", "iat", "sub"]})


@router.post("/login", response_model=TokenOut)
@limiter.limit(login_limit)
def login(request: Request, body: LoginRequest, svc: Services = Depends(get_services)) -> TokenOut:
    _secret()  # 503 sớm nếu chưa cấu hình, trước khi chạm DB
    user = svc.admin.get_user(body.username) if svc.admin else None
    stored = user.password_hash if user and user.is_active else _DUMMY_HASH
    verified = password_hasher.verify(body.password, stored)
    if not (user and user.is_active and verified):
        logger.warning("Đăng nhập admin thất bại")
        raise HTTPException(status_code=401, detail=BAD_CREDENTIALS)
    svc.admin.touch_login(user.id)
    token, expires_in = create_token(user.username)
    return TokenOut(access_token=token, expires_in=expires_in, username=user.username)


def current_admin(creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
                  svc: Services = Depends(get_services)) -> AdminUser:
    """Dependency: tài khoản đang đăng nhập; 401 nếu thiếu/sai/hết hạn token hoặc tài khoản đã bị khóa.

    Quyền đọc từ DB ở mỗi request, không nằm trong token, nên hạ quyền hay khóa tài khoản có hiệu lực ngay.
    """
    if svc.admin is None:
        raise HTTPException(status_code=503, detail=NOT_CONFIGURED)
    if creds is None:
        raise HTTPException(status_code=401, detail=UNAUTHORIZED, headers={"WWW-Authenticate": "Bearer"})
    try:
        username = str(decode_token(creds.credentials)["sub"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail=UNAUTHORIZED, headers={"WWW-Authenticate": "Bearer"}) from None
    user = svc.admin.get_user(username)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail=UNAUTHORIZED, headers={"WWW-Authenticate": "Bearer"})
    return user


def ensure_role(user: AdminUser, minimum: Role) -> None:
    if ROLES.index(user.role) < ROLES.index(minimum):
        raise HTTPException(status_code=403, detail=f"Thao tác này cần quyền {ROLE_LABELS[minimum]} trở lên.")


def _require(minimum: Role):
    def dependency(user: AdminUser = Depends(current_admin)) -> str:
        ensure_role(user, minimum)
        return user.username
    return dependency


# Dependency trả tên đăng nhập. `require_admin` = đã đăng nhập, quyền nào cũng được (gắn cho cả router).
require_admin = _require("viewer")
require_editor = _require("editor")
require_super_admin = _require("super_admin")


@router.get("/me", response_model=MeOut)
@limiter.limit(default_limit)
def me(request: Request, user: AdminUser = Depends(current_admin)) -> MeOut:
    return MeOut(username=user.username, role=user.role)

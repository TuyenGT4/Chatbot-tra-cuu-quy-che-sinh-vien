"""Giới hạn tần suất bằng slowapi, theo địa chỉ IP của kết nối.

Giới hạn đọc từ Settings mỗi lần kiểm tra (RATE_LIMIT_CHAT cho /api/chat, RATE_LIMIT_DEFAULT cho các route còn lại,
mỗi route gắn decorator riêng; /health không giới hạn). Bộ đếm lưu trong RAM của tiến
trình: đủ cho một worker; chạy nhiều worker/nhiều máy thì cần storage dùng chung (Redis) — để GĐ6 đóng gói.
Không tin tiêu đề X-Forwarded-For (dễ giả mạo); sau reverse proxy cần cấu hình uvicorn --proxy-headers.
"""
from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from ..config import get_settings

RATE_LIMIT_MESSAGE = "Bạn gửi yêu cầu quá nhanh, vui lòng thử lại sau ít phút."


def chat_limit() -> str:
    return get_settings().rate_limit_chat


def default_limit() -> str:
    return get_settings().rate_limit_default


limiter = Limiter(key_func=get_remote_address)


def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse({"detail": RATE_LIMIT_MESSAGE}, status_code=429, headers={"Retry-After": "60"})

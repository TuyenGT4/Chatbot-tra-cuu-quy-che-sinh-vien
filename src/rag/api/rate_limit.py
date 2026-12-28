"""Giới hạn tần suất bằng slowapi, theo địa chỉ IP của kết nối.

Giới hạn đọc từ Settings mỗi lần kiểm tra (RATE_LIMIT_CHAT cho /api/chat, RATE_LIMIT_DEFAULT cho các route còn lại,
mỗi route gắn decorator riêng; /health không giới hạn). Bộ đếm lưu trong RAM của tiến trình; đặt REDIS_URL thì dùng
chung giữa nhiều tiến trình, và tự lùi về RAM khi Redis mất kết nối.
Không tin tiêu đề X-Forwarded-For (dễ giả mạo); sau reverse proxy cần cấu hình uvicorn --proxy-headers.
"""
from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse
from limits.storage import MemoryStorage
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from ..config import get_settings

REDIS_TIMEOUT_S = 1.0
RATE_LIMIT_MESSAGE = "Bạn gửi yêu cầu quá nhanh, vui lòng thử lại sau ít phút."


def chat_limit() -> str:
    return get_settings().rate_limit_chat


def default_limit() -> str:
    return get_settings().rate_limit_default


def build_limiter(redis_url: str) -> Limiter:
    if not redis_url.strip():
        return Limiter(key_func=get_remote_address, storage_uri="memory://")
    return Limiter(key_func=get_remote_address, storage_uri=redis_url.strip(), in_memory_fallback_enabled=True,
                   storage_options={"socket_connect_timeout": REDIS_TIMEOUT_S, "socket_timeout": REDIS_TIMEOUT_S})


def backend_name(lim: Limiter) -> str:
    """'memory', 'redis', hoặc 'memory_fallback' khi có REDIS_URL nhưng Redis đang không trả lời."""
    if isinstance(lim._storage, MemoryStorage):
        return "memory"
    return "memory_fallback" if lim._storage_dead else "redis"


limiter = build_limiter(get_settings().redis_url)
# /api/chat và lượt thử trong Playground dùng chung một bộ đếm, vì cùng tốn hạn mức LLM
chat_rate_limit = limiter.shared_limit(chat_limit, scope="chat")


def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse({"detail": RATE_LIMIT_MESSAGE}, status_code=429, headers={"Retry-After": "60"})

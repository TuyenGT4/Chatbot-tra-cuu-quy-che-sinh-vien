"""Chặn ở các route nạp văn bản TRƯỚC khi FastAPI đọc và phân tích multipart/JSON: thiếu token hoặc thân quá lớn.

FastAPI phân tích thân request trước khi chạy dependency xác thực, nên không chặn ở đây thì người chưa đăng nhập cũng bắt
được máy chủ đọc và ghi tạm hàng chục MB. Quyền và trạng thái tài khoản vẫn do dependency kiểm tra.
"""
from __future__ import annotations

import jwt
from fastapi import HTTPException
from starlette.responses import JSONResponse

from ..ingestion.source import MAX_PDF_BYTES, MB
from .auth import UNAUTHORIZED, decode_token

PREFIX = "/api/admin/ingestion/"
MAX_BODY_BYTES = MAX_PDF_BYTES + MB  # chừa chỗ cho metadata và khung multipart
TOO_LARGE = f"Dữ liệu gửi lên vượt giới hạn (PDF tối đa {MAX_PDF_BYTES // MB} MB)."


def _has_valid_token(headers: dict[bytes, bytes]) -> bool:
    scheme, _, token = headers.get(b"authorization", b"").decode("latin-1").partition(" ")
    try:
        return scheme.lower() == "bearer" and bool(decode_token(token.strip()))
    except jwt.PyJWTError:
        return False
    except HTTPException:  # chưa cấu hình JWT_SECRET: để route trả 503 như các trang quản trị khác
        return True


class UploadLimitMiddleware:
    def __init__(self, app, max_bytes: int = MAX_BODY_BYTES) -> None:
        self.app, self.max_bytes = app, max_bytes

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith(PREFIX):
            await self.app(scope, receive, send)
            return
        headers = dict(scope["headers"])
        if not _has_valid_token(headers):
            await JSONResponse({"detail": UNAUTHORIZED}, status_code=401,
                               headers={"WWW-Authenticate": "Bearer"})(scope, receive, send)
            return
        declared = headers.get(b"content-length", b"")
        if declared.isdigit() and int(declared) > self.max_bytes:
            await JSONResponse({"detail": TOO_LARGE}, status_code=413)(scope, receive, send)
            return
        received = 0

        async def counted_receive():
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > self.max_bytes:  # không khai Content-Length (chunked)
                raise HTTPException(status_code=413, detail=TOO_LARGE)  # FastAPI chuyển tiếp nguyên lỗi này
            return message

        await self.app(scope, counted_receive, send)

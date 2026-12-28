"""Ứng dụng FastAPI: PYTHONPATH=src uv run uvicorn rag.api.main:app --host 0.0.0.0 --port 8000

lifespan khởi tạo MỘT LẦN: pool PostgreSQL, bge-m3 (đã chạy thử), chỉ mục BM25 trong RAM, client LLM, rồi đóng pool
khi tắt. Nhờ đó request đầu tiên không bị cold-start. `create_app(services=...)` cho phép test truyền dịch vụ giả.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from ..config import get_settings
from ..db import close_pool
from . import (
    admin,
    admin_chunks,
    admin_governance,
    admin_ingestion,
    admin_prompts,
    admin_system,
    auth,
    chat,
    documents,
    health,
    session,
)
from .model_worker import EmbedTimeout
from .rate_limit import limiter, rate_limit_handler
from .services import Services, build_services
from .upload_limit import UploadLimitMiddleware


def _embed_timeout_handler(request: Request, exc: EmbedTimeout) -> JSONResponse:
    return JSONResponse({"detail": chat.EMBED_TIMEOUT_MESSAGE}, status_code=504)


def create_app(services: Services | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        owns_services = services is None
        try:
            app.state.services = services if services is not None else await run_in_threadpool(build_services)
            for task in app.state.services.background:
                task.start()
            yield
            for task in app.state.services.background:
                await run_in_threadpool(task.stop)  # job đang nạp dừng ở lô kế tiếp, kho văn bản không đổi
        finally:
            if owns_services:
                await run_in_threadpool(close_pool)

    app = FastAPI(title="Chatbot tra cứu quy chế sinh viên EPU", version="0.5.0", lifespan=lifespan)
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, rate_limit_handler)
    app.add_exception_handler(EmbedTimeout, _embed_timeout_handler)
    app.add_middleware(UploadLimitMiddleware)
    # Cho chat widget (frontend/) gọi API từ origin khác. Không cookie, không header Authorization: API quản trị
    # không mở cho origin khác; admin-frontend gọi qua proxy cùng origin (xem admin-frontend/vite.config.ts).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origin_list,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=["Retry-After"],
    )
    for module in (health, session, documents, chat, auth, admin, admin_chunks, admin_governance, admin_ingestion,
                   admin_prompts, admin_system):
        app.include_router(module.router)
    return app


app = create_app()

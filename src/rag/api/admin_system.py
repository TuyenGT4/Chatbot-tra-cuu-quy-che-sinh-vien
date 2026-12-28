"""Tài khoản quản trị, cấu hình runtime và lượt thử sinh câu trả lời (có gọi LLM, không lưu phiên chat)."""
from __future__ import annotations

import logging
from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg.errors import LockNotAvailable, UniqueViolation

from ..config import get_settings
from ..create_admin import AdminInputError, validate
from ..generation.pipeline import AnswerStatus, sources_as_dicts
from ..generation.prompt_rules import render
from .admin import DB_BUSY, actor_of, enabled
from .admin_ingestion import job_out
from .admin_prompts import reject_unsafe
from .auth import hash_password, require_admin, require_editor, require_super_admin
from .chat import citation_payload
from .chat_gate import busy_error
from .rate_limit import backend_name, chat_rate_limit, default_limit, limiter
from .repository_users import UserRuleError
from .schemas_admin import UserCreateIn, UserOut, UserPatchIn
from .schemas_console import PlaygroundChatIn, PlaygroundChatOut, SystemHealthOut
from .services import Services, get_services

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])


# ---------------- tài khoản ----------------

def _write(call: Callable):
    try:
        return call()
    except UserRuleError as exc:
        status = 403 if exc.code == "not_super_admin" else 409
        raise HTTPException(status, detail={"code": exc.code, "message": exc.message}) from None
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="Tên đăng nhập đã tồn tại.") from None
    except LockNotAvailable:
        raise HTTPException(status_code=409, detail=DB_BUSY) from None


@router.get("/users", response_model=list[UserOut], dependencies=[Depends(require_super_admin)])
@limiter.limit(default_limit)
def list_users(request: Request, svc: Services = Depends(get_services)) -> list[UserOut]:
    return [UserOut(**u) for u in enabled(svc.users).list()]


@router.post("/users", response_model=UserOut, status_code=201)
@limiter.limit(default_limit)
def create_user(request: Request, body: UserCreateIn, admin: str = Depends(require_super_admin),
                svc: Services = Depends(get_services)) -> UserOut:
    repo = enabled(svc.users)
    try:
        validate(body.username, body.password)
    except AdminInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    digest = hash_password(body.password)
    user = _write(lambda: repo.create(body.username, digest, body.role, actor_of(request, admin)))
    logger.info("Admin %s tạo tài khoản %s (%s)", admin, body.username, body.role)
    return UserOut(**user)


@router.patch("/users/{username}", response_model=UserOut)
@limiter.limit(default_limit)
def update_user(request: Request, username: str, body: UserPatchIn, admin: str = Depends(require_super_admin),
                svc: Services = Depends(get_services)) -> UserOut:
    user = _write(lambda: enabled(svc.users).update(username, body.changes(), actor_of(request, admin)))
    if user is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản.")
    logger.info("Admin %s cập nhật tài khoản %s: %s", admin, username, body.changes())
    return UserOut(**user)


# ---------------- runtime ----------------

@router.get("/system/health", response_model=SystemHealthOut)
@limiter.limit(default_limit)
def system_health(request: Request, svc: Services = Depends(get_services)) -> SystemHealthOut:
    job = svc.ingestion.repo.active() if svc.ingestion else None
    return SystemHealthOut(
        rate_limit_backend=backend_name(limiter), bm25_index_version=svc.index_version(),
        bm25_loaded_version=svc.index_loaded_version(), bm25_chunk_count=svc.index_size(),
        embed_timeout_s=get_settings().embed_timeout_s, max_concurrent_chats=svc.chat_gate.limit,
        active_chats=svc.chat_gate.active, prompt_versions=svc.prompts.versions() if svc.prompts else {},
        active_ingestion_job=job_out(job) if job else None)


# ---------------- thử sinh câu trả lời ----------------

@router.post("/playground/chat", response_model=PlaygroundChatOut)
@chat_rate_limit
def playground_chat(request: Request, body: PlaygroundChatIn, admin: str = Depends(require_editor),
                    svc: Services = Depends(get_services)) -> PlaygroundChatOut:
    """Chạy đủ pipeline cho một câu hỏi, tốn một lượt LLM. Không ghi `chat_sessions`/`chat_messages`."""
    draft = body.prompt_override
    if draft is not None:
        reject_unsafe("system_prompt", draft)
    version = svc.prompts.versions().get("system_prompt") if svc.prompts and draft is None else None
    lease = svc.chat_gate.enter()
    if lease is None:
        raise busy_error()
    with lease:
        result = svc.pipeline.answer(body.query, None if draft is None else render("system_prompt", draft))
    if result.status is AnswerStatus.ERROR:
        logger.error("LLM lỗi khi thử trong Playground: %s", "; ".join(result.warnings))
        raise HTTPException(status_code=502, detail=result.answer)
    logger.info("Admin %s thử sinh câu trả lời (%s, bản nháp=%s)", admin, result.status.value, draft is not None)
    return PlaygroundChatOut(
        status=result.status.value, answer=result.answer, sources=sources_as_dicts(result.sources),
        citations=citation_payload(result), warnings=list(result.warnings), provider=result.provider,
        top_score=result.top_score, threshold=result.threshold, retrieved_ids=list(result.retrieved_ids),
        timings_ms=dict(result.timings_ms), prompt_version=version)

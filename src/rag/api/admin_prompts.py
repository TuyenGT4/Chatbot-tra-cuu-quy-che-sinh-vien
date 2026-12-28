"""`/api/admin/prompts`: xem, lưu và quay lại phiên bản prompt. Bật phiên bản nào thì câu hỏi kế tiếp dùng ngay."""
from __future__ import annotations

import logging
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from psycopg.errors import LockNotAvailable

from ..generation.prompt import REFUSAL_MESSAGE, REFUSAL_PLACEHOLDER
from ..generation.prompt_rules import (
    CITATION_MARKER,
    MAX_PROMPT_CHARS,
    PROMPT_KEYS,
    PromptKey,
    check_prompt,
    violations,
)
from .admin import DB_BUSY, actor_of, enabled
from .auth import require_admin, require_super_admin
from .prompt_store import PromptConflict, PromptStore, file_content
from .rate_limit import default_limit, limiter
from .schemas_console import (
    PromptActivatedOut,
    PromptOut,
    PromptRollbackIn,
    PromptSaveIn,
    PromptsOut,
)
from .services import Services, get_services

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])


def reject_unsafe(key: PromptKey, content: str) -> None:
    if broken := violations(key, content):
        raise HTTPException(422, detail={
            "code": "unsafe_prompt", "message": "Prompt chưa đạt luật an toàn: " + "; ".join(r.label for r in broken),
            "rules": [r.code for r in broken]})


def _write(call):
    try:
        return call()
    except PromptConflict as exc:
        raise HTTPException(409, detail={
            "code": "version_conflict", "active_version": exc.active_version,
            "message": f"Phiên bản đang bật đã đổi thành v{exc.active_version}. Hãy tải lại trước khi tiếp tục."
        }) from None
    except LockNotAvailable:
        raise HTTPException(status_code=409, detail=DB_BUSY) from None


def _activated(store: PromptStore, key: PromptKey, version: int, admin: str) -> PromptActivatedOut:
    store.refresh()
    logger.info("Admin %s bật %s v%d", admin, key, version)
    return PromptActivatedOut(prompt_key=key, active_version=version)


@router.get("/prompts", response_model=PromptsOut)
@limiter.limit(default_limit)
def list_prompts(request: Request, svc: Services = Depends(get_services)) -> PromptsOut:
    versions = enabled(svc.prompts).repo.list()
    prompts = []
    for key in PROMPT_KEYS:
        mine = [v for v in versions if v.prompt_key == key]
        active = next((v for v in mine if v.is_active), None)
        prompts.append(PromptOut(
            prompt_key=key, active_version=active and active.version,
            matches_file=active is not None and active.content == file_content(key),
            rules=[{"code": r.code, "label": r.label} for r in check_prompt(key, "")],
            versions=[{k: v for k, v in asdict(p).items() if k not in ("id", "prompt_key")} for p in mine]))
    return PromptsOut(prompts=prompts, refusal_message=REFUSAL_MESSAGE.rstrip("."),
                      refusal_placeholder=REFUSAL_PLACEHOLDER, citation_marker=CITATION_MARKER,
                      max_chars=MAX_PROMPT_CHARS)


@router.post("/prompts/{prompt_key}", response_model=PromptActivatedOut)
@limiter.limit(default_limit)
def save_prompt(request: Request, prompt_key: PromptKey, body: PromptSaveIn,
                admin: str = Depends(require_super_admin), svc: Services = Depends(get_services)) -> PromptActivatedOut:
    store = enabled(svc.prompts)
    reject_unsafe(prompt_key, body.content)
    version = _write(lambda: store.repo.save(prompt_key, body.content, body.change_note, body.expected_active_version,
                                             actor_of(request, admin)))
    return _activated(store, prompt_key, version, admin)


@router.post("/prompts/{prompt_key}/rollback/{version}", response_model=PromptActivatedOut)
@limiter.limit(default_limit)
def rollback_prompt(request: Request, prompt_key: PromptKey, body: PromptRollbackIn,
                    version: int = Path(ge=1, le=2**31 - 1), admin: str = Depends(require_super_admin),
                    svc: Services = Depends(get_services)) -> PromptActivatedOut:
    store = enabled(svc.prompts)
    target = next((v for v in store.repo.list() if (v.prompt_key, v.version) == (prompt_key, version)), None)
    if target is None:
        raise HTTPException(status_code=404, detail="Không có phiên bản này.")
    if target.is_active:
        raise HTTPException(status_code=409, detail="Phiên bản này đang được bật.")
    reject_unsafe(prompt_key, target.content)  # luật có thể đã chặt hơn lúc phiên bản được tạo
    _write(lambda: store.repo.rollback(prompt_key, version, body.expected_active_version, actor_of(request, admin)))
    return _activated(store, prompt_key, version, admin)

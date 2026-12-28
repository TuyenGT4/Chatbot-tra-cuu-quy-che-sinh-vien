"""`/api/admin/chunks`: xem và sửa từng chunk. `chunk_id` chứa `#`, client phải mã hóa thành `%23` trong URL."""
from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from psycopg.errors import LockNotAvailable

from ..config import get_settings
from . import admin_service
from .admin import DB_BUSY, MAX_BIGINT, actor_of, enabled
from .auth import require_admin, require_editor
from .chunk_service import ChunkChange, ChunkError, patch_chunk, search_choice
from .rate_limit import default_limit, limiter
from .reembed import MAX_TOKENS
from .repository_chunks import ChunkFilter
from .schemas_governance import (
    ChunkDetailOut,
    ChunkListOut,
    ChunkPatchIn,
    ChunkPatchOut,
    HieuLuc,
    LoaiNoiDung,
    TriState,
)
from .services import Services, get_services

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])

CHUNK_NOT_FOUND = "Không tìm thấy chunk."
_TRI: dict[str, bool | None] = {"true": True, "false": False, "all": None}


def _http_error(exc: ChunkError) -> HTTPException:
    retry = exc.extra.get("retry_after")
    return HTTPException(exc.status, detail={"code": exc.code, "message": exc.message, **exc.extra},
                         headers={"Retry-After": str(retry)} if retry else None)


def _detail(row: Mapping[str, Any], svc: Services) -> ChunkDetailOut:
    try:
        choice = search_choice(row, get_settings().chunks_path)
    except admin_service.ChunksFileError:  # vẫn xem được chunk; khi lưu admin phải chọn rõ
        choice = None
    max_tokens = svc.reembedder.max_tokens if svc.reembedder else MAX_TOKENS
    return ChunkDetailOut(**{k: v for k, v in row.items() if k not in ("content", "manual_search_flag", "source_search_flag")},
                          text=row["content"], search_choice=choice, max_tokens=max_tokens)


@router.get("/chunks", response_model=ChunkListOut)
@limiter.limit(default_limit)
def list_chunks(
    request: Request,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0, le=MAX_BIGINT),
    doc_id: str | None = Query(None, max_length=200),
    search: str | None = Query(None, max_length=200),
    tim_kiem_mac_dinh: TriState = "all",
    ocr_noisy_table: TriState = "all",
    manual_override: TriState = "all",
    hieu_luc: HieuLuc | None = None,
    loai_noi_dung: LoaiNoiDung | None = None,
    svc: Services = Depends(get_services),
) -> ChunkListOut:
    page = enabled(svc.chunks).search(ChunkFilter(
        limit=limit, offset=offset, doc_id=doc_id, search=search, tim_kiem_mac_dinh=_TRI[tim_kiem_mac_dinh],
        ocr_noisy_table=_TRI[ocr_noisy_table], manual_override=_TRI[manual_override], hieu_luc=hieu_luc,
        loai_noi_dung=loai_noi_dung))
    return ChunkListOut.model_validate({"rows": page.rows, "total": page.total, "counts": page.counts})


@router.get("/chunks/{chunk_id}", response_model=ChunkDetailOut)
@limiter.limit(default_limit)
def get_chunk(request: Request, chunk_id: str, svc: Services = Depends(get_services)) -> ChunkDetailOut:
    row = enabled(svc.chunks).get(chunk_id)
    if row is None:
        raise HTTPException(status_code=404, detail=CHUNK_NOT_FOUND)
    return _detail(row, svc)


@router.patch("/chunks/{chunk_id}", response_model=ChunkPatchOut)
@limiter.limit(default_limit)
def update_chunk(request: Request, chunk_id: str, body: ChunkPatchIn, admin: str = Depends(require_editor),
                 svc: Services = Depends(get_services)) -> ChunkPatchOut:
    repo = enabled(svc.chunks)
    change = ChunkChange(body.updated_at, body.values(), body.verified_against_source, body.allow_over_limit)
    try:
        result = patch_chunk(repo, svc.reembedder, svc.prepare_index, get_settings().chunks_path, chunk_id, change,
                             actor_of(request, admin))
    except ChunkError as exc:
        raise _http_error(exc) from None
    except admin_service.ChunksFileError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from None
    except LockNotAvailable:
        raise HTTPException(status_code=409, detail=DB_BUSY) from None
    if result.changed and svc.playground is not None:
        svc.playground.reset()
    logger.info("Admin %s sửa chunk %s (đổi=%s, nhúng lại=%s)", admin, chunk_id, result.changed, result.reembedded)
    return ChunkPatchOut(chunk=_detail(repo.get(chunk_id), svc), changed=result.changed, reembedded=result.reembedded,
                         bm25_last_synced_at=svc.index_synced_at(), bm25_chunk_count=svc.index_size())

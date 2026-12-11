"""API quản trị tối giản `/api/admin/*` (toàn bộ sau JWT, trừ /login ở auth.py).

Phạm vi theo kế hoạch: xem văn bản + thống kê chunk, bật/tắt hiệu lực, re-index từ chunks.jsonl, xem nhật ký hỏi đáp.
Không có upload/OCR PDF trên giao diện.
"""
from __future__ import annotations

import logging
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ..config import get_settings
from . import admin_service
from .auth import require_admin
from .rate_limit import default_limit, limiter
from .schemas_admin import AdminDocumentOut, DocumentActiveIn, LogOut, ReindexOut
from .services import Services, get_services

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])

DOC_NOT_FOUND = "Không tìm thấy văn bản."
LOG_MAX = 200


def _run(call):
    try:
        return call()
    except admin_service.ChunksFileError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from None


@router.get("/documents", response_model=list[AdminDocumentOut])
@limiter.limit(default_limit)
def list_documents(request: Request, svc: Services = Depends(get_services)) -> list[AdminDocumentOut]:
    return [AdminDocumentOut(**asdict(d)) for d in svc.admin.list_documents()]


@router.patch("/documents/{doc_id}", response_model=ReindexOut)
@limiter.limit(default_limit)
def set_document_active(request: Request, doc_id: str, body: DocumentActiveIn,
                        admin: str = Depends(require_admin), svc: Services = Depends(get_services)) -> ReindexOut:
    report = _run(lambda: admin_service.set_document_active(
        svc.admin, svc.rebuild_index, get_settings().chunks_path, doc_id, body.is_active))
    if report is None:
        raise HTTPException(status_code=404, detail=DOC_NOT_FOUND)
    logger.info("Admin %s đặt văn bản %s is_active=%s (đổi %d chunk)", admin, doc_id, body.is_active, report.changed)
    return ReindexOut(**asdict(report))


@router.post("/reindex", response_model=ReindexOut)
@limiter.limit(default_limit)
def reindex(request: Request, admin: str = Depends(require_admin),
            svc: Services = Depends(get_services)) -> ReindexOut:
    report = _run(lambda: admin_service.reindex(svc.admin, svc.rebuild_index, get_settings().chunks_path))
    logger.info("Admin %s re-index: %s", admin, report)
    return ReindexOut(**asdict(report))


@router.get("/logs", response_model=list[LogOut])
@limiter.limit(default_limit)
def logs(request: Request, limit: int = Query(50, ge=1, le=LOG_MAX),
         svc: Services = Depends(get_services)) -> list[LogOut]:
    return [LogOut(**asdict(e)) for e in svc.admin.recent_logs(limit)]

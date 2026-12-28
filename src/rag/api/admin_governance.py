"""Audit log, xuất mẫu golden set, báo cáo eval và dọn phiên chat dưới `/api/admin`."""
from __future__ import annotations

import logging
from dataclasses import asdict
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from psycopg.errors import LockNotAvailable

from ..config import get_settings
from .admin import DB_BUSY, MAX_BIGINT, actor_of, enabled
from .auth import current_admin, ensure_role, require_admin, require_editor
from .eval_reports import read_reports
from .golden_export import build_golden_item, export_warnings
from .rate_limit import default_limit, limiter
from .repository_admin import AdminUser
from .repository_governance import AuditFilter, CleanupMismatch
from .schemas_governance import (
    AuditListOut,
    CleanupIn,
    CleanupOut,
    EvalReportsOut,
    ExportGoldenIn,
    ExportGoldenOut,
    SessionStatsOut,
)
from .services import Services, get_services

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])


@router.get("/audit-logs", response_model=AuditListOut)
@limiter.limit(default_limit)
def audit_logs(
    request: Request,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0, le=MAX_BIGINT),
    action: str | None = Query(None, max_length=64),
    admin_username: str | None = Query(None, max_length=64),
    target_type: str | None = Query(None, max_length=64),
    target_id: str | None = Query(None, max_length=200),
    date_from: date | None = None,
    date_to: date | None = None,
    svc: Services = Depends(get_services),
) -> AuditListOut:
    rows, total = enabled(svc.governance).audit_logs(AuditFilter(
        limit, offset, action, admin_username, target_type, target_id, date_from, date_to))
    return AuditListOut.model_validate({"rows": rows, "total": total})


@router.post("/flywheel/export-golden", response_model=ExportGoldenOut, dependencies=[Depends(require_editor)])
@limiter.limit(default_limit)
def export_golden(request: Request, body: ExportGoldenIn, svc: Services = Depends(get_services)) -> ExportGoldenOut:
    """Chỉ đọc DB và trả JSON; không ghi vào eval/golden_set_v2.json."""
    repo, ids = enabled(svc.governance), body.ids()
    questions = repo.questions(ids)
    if missing := [i for i in ids if i not in questions]:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy lượt hỏi: {', '.join(map(str, missing))}.")
    refs = repo.chunk_refs(body.expected_chunk_ids)
    if unknown := [c for c in body.expected_chunk_ids if c not in refs]:
        raise HTTPException(status_code=422, detail=f"Không có chunk: {', '.join(unknown)}.")
    items = [build_golden_item(f"msg-{i}", questions[i], body.category, body.expected_chunk_ids, refs, body.notes)
             for i in ids]
    return ExportGoldenOut(items=items, warnings=export_warnings(refs))


@router.get("/eval-reports", response_model=EvalReportsOut)
@limiter.limit(default_limit)
def eval_reports(request: Request) -> EvalReportsOut:
    reports, warning = read_reports(get_settings().eval_reports_dir)
    return EvalReportsOut(available=bool(reports), warning=warning, reports=[asdict(r) for r in reports])


@router.get("/sessions/stats", response_model=SessionStatsOut)
@limiter.limit(default_limit)
def session_stats(request: Request, svc: Services = Depends(get_services)) -> SessionStatsOut:
    return SessionStatsOut.model_validate(enabled(svc.governance).session_stats())


@router.post("/sessions/cleanup", response_model=CleanupOut)
@limiter.limit(default_limit)
def cleanup_sessions(request: Request, body: CleanupIn, user: AdminUser = Depends(current_admin),
                     svc: Services = Depends(get_services)) -> CleanupOut:
    repo, days = enabled(svc.governance), body.older_than_days
    if body.dry_run:
        report = repo.preview_cleanup(days)
    else:
        ensure_role(user, "super_admin")
        try:
            report = repo.cleanup(days, body.expected_sessions, actor_of(request, user.username))
        except CleanupMismatch as exc:
            raise HTTPException(status_code=409, detail=f"Số phiên cần xóa đã đổi thành {exc.actual}. "
                                                        "Hãy chạy thử lại trước khi xóa.") from None
        except LockNotAvailable:
            raise HTTPException(status_code=409, detail=DB_BUSY) from None
        logger.info("Admin %s xóa %d phiên cũ hơn %d ngày", user.username, report.sessions, days)
    return CleanupOut(dry_run=body.dry_run, older_than_days=days, sessions=report.sessions, messages=report.messages)

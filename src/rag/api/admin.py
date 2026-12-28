"""API quản trị `/api/admin/*` (toàn bộ sau JWT, trừ /login ở auth.py).

Sửa chunk nằm ở `admin_chunks.py`; audit log, golden set, báo cáo eval và dọn phiên ở `admin_governance.py`.
Nạp văn bản: `admin_ingestion.py`; prompt: `admin_prompts.py`; tài khoản, runtime, thử sinh câu trả lời: `admin_system.py`.
Phạm vi file này: tổng quan RAG, nhật ký và chi tiết từng lượt hỏi, xem/bật/tắt văn bản, re-index từ chunks.jsonl, playground
chỉ truy xuất.
"""
from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import asdict
from datetime import UTC, date, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response
from psycopg.errors import LockNotAvailable

from ..config import get_settings
from ..generation.threshold import check_threshold
from . import admin_service
from .audit import Actor
from .auth import NOT_CONFIGURED, require_admin, require_editor
from .playground import PlaygroundResult
from .rate_limit import default_limit, limiter
from .repository_ops import SCORE_EDGES, STATUSES, LogFilter, Overview, window_start
from .schemas_admin import AdminDocumentOut, DocumentActiveIn, LogOut, ReindexOut
from .schemas_ops import (
    Days,
    OverviewOut,
    PlaygroundIn,
    PlaygroundOut,
    Status,
    TraceOut,
    WarningFilter,
)
from .services import Services, get_services

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])

DOC_NOT_FOUND = "Không tìm thấy văn bản."
DB_BUSY = "Cơ sở dữ liệu đang bận (có thể đang nạp dữ liệu), vui lòng thử lại sau."
TURN_NOT_FOUND = "Không tìm thấy lượt hỏi."
LOG_MAX = 200
MAX_BIGINT = 2**63 - 1
TOTAL_HEADER = "X-Total-Count"


def _run(call):
    try:
        return call()
    except admin_service.ChunksFileError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from None
    except LockNotAvailable:
        raise HTTPException(status_code=409, detail=DB_BUSY) from None


def actor_of(request: Request, admin: str) -> Actor:
    return Actor(admin, request.client.host if request.client else None)


def enabled(service):
    if service is None:
        raise HTTPException(status_code=503, detail=NOT_CONFIGURED)
    return service


# ---------------- văn bản ----------------

def _reindex_out(svc: Services, report: admin_service.ReindexReport) -> ReindexOut:
    synced_at = svc.index_synced_at()
    return ReindexOut(**asdict(report), bm25_last_synced_at=synced_at,
                      bm25_chunk_count=svc.index_size() if synced_at else None)


@router.get("/documents", response_model=list[AdminDocumentOut])
@limiter.limit(default_limit)
def list_documents(request: Request, svc: Services = Depends(get_services)) -> list[AdminDocumentOut]:
    try:
        eligible = admin_service.eligible_counts(get_settings().chunks_path, svc.admin.manual_flags(),
                                                 svc.admin.source_flags())
    except admin_service.ChunksFileError:  # vẫn xem được danh sách; bật/tắt sẽ tự báo lỗi file
        eligible = None
    out = []
    for d in svc.admin.list_documents():
        row = asdict(d)
        noisy = row.pop("n_noisy")
        out.append(AdminDocumentOut(**row, total_chunks=d.n_chunks, active_chunks=d.n_searchable,
                                    noisy_table_chunks=noisy,
                                    eligible_chunks=None if eligible is None else eligible.get(d.doc_id, 0)))
    return out


@router.patch("/documents/{doc_id}", response_model=ReindexOut, response_model_exclude_none=True)
@limiter.limit(default_limit)
def set_document_active(request: Request, doc_id: str, body: DocumentActiveIn,
                        admin: str = Depends(require_editor), svc: Services = Depends(get_services)) -> ReindexOut:
    report = _run(lambda: admin_service.set_document_active(
        svc.admin, svc.prepare_index, get_settings().chunks_path, doc_id, body.is_active, actor_of(request, admin)))
    if report is None:
        raise HTTPException(status_code=404, detail=DOC_NOT_FOUND)
    logger.info("Admin %s đặt văn bản %s is_active=%s (đổi %d chunk)", admin, doc_id, body.is_active, report.changed)
    return _reindex_out(svc, report)


@router.post("/reindex", response_model=ReindexOut, response_model_exclude_none=True)
@limiter.limit(default_limit)
def reindex(request: Request, admin: str = Depends(require_editor),
            svc: Services = Depends(get_services)) -> ReindexOut:
    report = _run(lambda: admin_service.reindex(svc.admin, svc.prepare_index, get_settings().chunks_path,
                                                actor_of(request, admin)))
    if svc.playground is not None:
        svc.playground.reset()
    logger.info("Admin %s re-index: %s", admin, report)
    return _reindex_out(svc, report)


# ---------------- tổng quan ----------------

def _pct(count: int, total: int) -> float:
    return round(100 * count / total, 1) if total else 0.0


def _overview_payload(data: Overview, svc: Services, days: Days, since: datetime | None,
                      now: datetime) -> dict[str, Any]:
    turns = data.totals["turns"]
    answered_by_llm = sum(p["count"] for p in data.providers)
    fallback = sum(p["count"] for p in data.providers if p["is_fallback"])
    edges = (None, *SCORE_EDGES, None)
    bm25_count = svc.index_size()
    return {
        "window": {"days": days, "start": since, "end": now},
        "totals": data.totals,
        "status": [{"status": s, "count": data.status_counts.get(s, 0),
                    "pct": _pct(data.status_counts.get(s, 0), turns)} for s in STATUSES],
        "warnings": {k: {"count": n, "pct": _pct(n, turns)} for k, n in data.warnings.items()},
        "providers": {"primary": svc.primary_provider, "fallback_count": fallback,
                      "fallback_pct": _pct(fallback, answered_by_llm), "by_provider": data.providers},
        "score_histogram": {
            "threshold": svc.pipeline.threshold, "no_score": data.no_score,
            "buckets": [{"min": low, "max": high, "count": n}
                        for low, high, n in zip(edges, edges[1:], data.score_counts)],
        },
        "latency_ms": data.latency,
        "top_documents": data.top_documents,
        "system": {**data.system, "bm25_chunk_count": bm25_count, "bm25_last_synced_at": svc.index_synced_at(),
                   "bm25_in_sync": bm25_count == data.system["active_chunks_count"]},
    }


@router.get("/overview", response_model=OverviewOut)
@limiter.limit(default_limit)
def overview(request: Request, days: Days = "7", svc: Services = Depends(get_services)) -> OverviewOut:
    now = datetime.now(UTC)
    since = window_start(days, now)
    data = enabled(svc.ops).overview(since, svc.primary_provider)
    return OverviewOut.model_validate(_overview_payload(data, svc, days, since, now))


# ---------------- nhật ký và chi tiết lượt hỏi ----------------

@router.get("/logs", response_model=list[LogOut])
@limiter.limit(default_limit)
def logs(
    request: Request,
    response: Response,
    limit: int = Query(50, ge=1, le=LOG_MAX),
    offset: int = Query(0, ge=0, le=MAX_BIGINT),
    status: Annotated[list[Status] | None, Query()] = None,
    provider: str | None = Query(None, max_length=200),
    has_warning: WarningFilter | None = None,
    min_score: float | None = Query(None, ge=-1, le=1),
    max_score: float | None = Query(None, ge=-1, le=1),
    search: str | None = Query(None, max_length=200),
    date_from: date | None = None,
    date_to: date | None = None,
    svc: Services = Depends(get_services),
) -> list[LogOut]:
    """Thân phản hồi giữ nguyên dạng mảng (Streamlit đang dùng); tổng số dòng khớp bộ lọc ở header X-Total-Count."""
    page = enabled(svc.ops).search_logs(
        LogFilter(limit=limit, offset=offset, statuses=tuple(status or ()), provider=provider,
                  has_warning=has_warning, min_score=min_score, max_score=max_score, search=search,
                  date_from=date_from, date_to=date_to),
        svc.primary_provider)
    response.headers[TOTAL_HEADER] = str(page.total)
    return [LogOut(**asdict(e)) for e in page.rows]


@router.get("/logs/{message_id}", response_model=TraceOut)
@limiter.limit(default_limit)
def log_detail(request: Request, message_id: int = Path(ge=1, le=MAX_BIGINT),
               svc: Services = Depends(get_services)) -> TraceOut:
    detail = enabled(svc.ops).trace(message_id, svc.primary_provider, svc.rewrite_turns)
    if detail is None:
        raise HTTPException(status_code=404, detail=TURN_NOT_FOUND)
    m = detail.message
    trace = m["retrieval_trace"] or {}
    return TraceOut.model_validate({
        **{k: m[k] for k in ("id", "session_id", "created_at", "status", "provider", "is_fallback", "answer")},
        "question": {"content": m["question"], "standalone_question": m["standalone_question"],
                     "rewrite_reason": trace.get("rewrite_reason")},
        "history": detail.history,
        "retrieval": {"recorded": bool(trace), "threshold": trace.get("threshold"), "top_score": m["top_score"],
                      "chunks": detail.chunks},
        "sources": m["sources"] or [], "warnings": m["warnings"] or [], "timings_ms": m["timings_ms"] or {},
        "prompt_versions": trace.get("prompt_versions"),
    })


# ---------------- playground ----------------

def _playground_chunks(result: PlaygroundResult) -> Sequence[dict[str, Any]]:
    out = []
    for rank, c in enumerate(result.chunks, start=1):
        amended_by, doc_active = result.extras.get(c.chunk_id, (None, False))
        out.append({
            "rank": rank, "chunk_id": c.chunk_id, "citation": c.citation, "text": c.content,
            "dense_score": c.dense_score, "dense_rank": c.dense_rank, "dense_backfilled": c.dense_backfilled,
            "bm25_score": c.bm25_score, "bm25_rank": c.bm25_rank, "rrf_score": c.rrf_score,
            **{k: c.metadata[k] for k in ("doc_id", "hieu_luc", "ap_dung", "tim_kiem_mac_dinh", "ocr_noisy_table")},
            "bi_sua_doi_boi": amended_by, "document_active": doc_active,
        })
    return out


@router.post("/playground/retrieve", response_model=PlaygroundOut)
@limiter.limit(default_limit)
def playground_retrieve(request: Request, body: PlaygroundIn, svc: Services = Depends(get_services)) -> PlaygroundOut:
    """Chỉ truy xuất: không gọi LLM, không ghi `chat_sessions`/`chat_messages`."""
    result = enabled(svc.playground).retrieve(body.query, body.top_k, body.include_inactive, body.doc_id)
    decision = check_threshold(result.chunks, body.threshold_preview)
    return PlaygroundOut.model_validate({
        "retrieve_ms": result.retrieve_ms, "top_dense_score": decision.top_score,
        "threshold_preview": body.threshold_preview, "pass_threshold": decision.passed,
        "include_inactive": body.include_inactive, "chunks": _playground_chunks(result),
    })

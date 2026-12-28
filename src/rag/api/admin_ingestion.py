"""`/api/admin/ingestion`: xem trước, tạo và theo dõi job nạp văn bản. Request không bao giờ chạy embedding."""
from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from psycopg.errors import LockNotAvailable, UniqueViolation
from pydantic import ValidationError

from ..ingestion.preview import DocumentMeta, Plan
from ..ingestion.source import MAX_PDF_BYTES, SourceError, SourceText, clean_text, read_upload
from . import admin_service
from .admin import DB_BUSY, MAX_BIGINT, actor_of, enabled
from .auth import require_admin, require_editor
from .ingestion_service import IngestionError
from .rate_limit import default_limit, limiter
from .schemas_console import IngestionMetaIn, JobListOut, JobOut, PreviewOut
from .services import Services, get_services

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/ingestion", dependencies=[Depends(require_admin)])

JOB_NOT_FOUND = "Không tìm thấy job."
JOB_FINISHED = "Job đã kết thúc, không hủy được."
JOB_OPEN = "Văn bản này đang có một job chờ hoặc đang chạy."
ONE_SOURCE = "Gửi đúng một nguồn: file hoặc văn bản dán."
UNPLACED_SHOWN = 200


def job_out(job: Mapping[str, Any]) -> JobOut:
    rest = {k: v for k, v in job.items() if k not in ("payload_summary_json", "result_summary_json")}
    return JobOut(**rest, summary=job["payload_summary_json"], result=job["result_summary_json"])


def _meta(raw: str) -> IngestionMetaIn:
    try:
        return IngestionMetaIn.model_validate_json(raw)
    except ValidationError as exc:
        errors = exc.errors(include_url=False, include_context=False, include_input=False)
        raise HTTPException(422, detail=[{**e, "loc": ["metadata", *e["loc"]]} for e in errors]) from None


def _source(file: UploadFile | None, text: str | None) -> SourceText:
    if (file is None) == (text is None):
        raise HTTPException(422, detail=ONE_SOURCE)
    try:
        if file is None:
            return SourceText(clean_text(text))
        return read_upload(file.filename or "", file.file.read(MAX_PDF_BYTES + 1))
    except SourceError as exc:
        raise HTTPException(413 if exc.too_large else 422, detail=str(exc)) from None


def _parse_input(metadata: str, file: UploadFile | None, text: str | None) -> tuple[DocumentMeta, SourceText]:
    meta = _meta(metadata)
    source = _source(file, text)
    return meta.to_meta(file.filename[:300] if file and file.filename else None), source


def _run(call):
    try:
        return call()
    except IngestionError as exc:
        raise HTTPException(exc.status, detail={"code": exc.code, "message": exc.message}) from None
    except admin_service.ChunksFileError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from None
    except UniqueViolation:
        raise HTTPException(status_code=409, detail={"code": "job_open", "message": JOB_OPEN}) from None
    except LockNotAvailable:
        raise HTTPException(status_code=409, detail=DB_BUSY) from None


def _preview_out(plan: Plan, meta: DocumentMeta, active: bool | None, exists: bool, extra: tuple[str, ...]
                 ) -> PreviewOut:
    chunks = [{**{k: c.data.get(k) for k in ("chunk_id", "citation", "article", "article_title", "khoan",
                                             "loai_noi_dung", "hieu_luc", "bi_sua_doi_boi", "tim_kiem_mac_dinh",
                                             "ocr_noisy_table", "page", "n_tokens", "text")},
               "change": c.change, "old_text": c.old_text, "manual_override": c.manual_override} for c in plan.chunks]
    removed = [{"chunk_id": r["chunk_id"], "citation": r["citation"], "text": r["content"],
                "manual_override": r["manual_override"]} for r in plan.removed]
    return PreviewOut.model_validate({
        "digest": plan.digest, "doc_id": meta.doc_id, "document_exists": exists, "document_active": active,
        "start_part": "decision" if plan.start_part == 1 else "body", "stats": plan.stats(), "diff": plan.counts(),
        "warnings": [*extra, *plan.warnings], "unplaced_lines": list(plan.unplaced_lines[:UNPLACED_SHOWN]),
        "unplaced_count": len(plan.unplaced_lines), "chunks": chunks, "removed": removed})


@router.post("/preview", response_model=PreviewOut, dependencies=[Depends(require_editor)])
@limiter.limit(default_limit)
def preview(request: Request, metadata: Annotated[str, Form()], file: Annotated[UploadFile | None, File()] = None,
            text: Annotated[str | None, Form()] = None, svc: Services = Depends(get_services)) -> PreviewOut:
    """Cắt chunk thử và so với bản trong DB. Không ghi gì."""
    service = enabled(svc.ingestion)
    meta, source = _parse_input(metadata, file, text)
    plan, state = _run(lambda: service.preview(meta, source.text))
    return _preview_out(plan, meta, state.document["is_active"] if state else None, state is not None, source.warnings)


@router.post("/jobs", response_model=JobOut, status_code=202)
@limiter.limit(default_limit)
def create_job(request: Request, metadata: Annotated[str, Form()],
               digest: Annotated[str, Form(pattern="^[0-9a-f]{64}$")],
               overwrite_manual_overrides: Annotated[bool, Form()] = False,
               confirmed_manual_count: Annotated[int | None, Form()] = None,
               file: Annotated[UploadFile | None, File()] = None, text: Annotated[str | None, Form()] = None,
               admin: str = Depends(require_editor), svc: Services = Depends(get_services)) -> JobOut:
    """Gửi lại đúng đầu vào đã xem trước kèm `digest`; khác đi hoặc DB đã đổi thì trả 409."""
    service = enabled(svc.ingestion)
    meta, source = _parse_input(metadata, file, text)
    job = _run(lambda: service.create_job(meta, source.text, digest, overwrite_manual_overrides,
                                          confirmed_manual_count, actor_of(request, admin)))
    logger.info("Admin %s tạo job nạp %s (%s)", admin, job["job_id"], meta.doc_id)
    return job_out(job)


@router.get("/jobs", response_model=JobListOut)
@limiter.limit(default_limit)
def list_jobs(request: Request, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0, le=MAX_BIGINT),
              doc_id: str | None = Query(None, max_length=200), svc: Services = Depends(get_services)) -> JobListOut:
    rows, total = enabled(svc.ingestion).repo.list(limit, offset, doc_id)
    return JobListOut(rows=[job_out(r) for r in rows], total=total)


@router.get("/jobs/{job_id}", response_model=JobOut)
@limiter.limit(default_limit)
def get_job(request: Request, job_id: UUID, svc: Services = Depends(get_services)) -> JobOut:
    job = enabled(svc.ingestion).repo.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=JOB_NOT_FOUND)
    return job_out(job)


@router.post("/jobs/{job_id}/cancel", response_model=JobOut)
@limiter.limit(default_limit)
def cancel_job(request: Request, job_id: UUID, admin: str = Depends(require_editor),
               svc: Services = Depends(get_services)) -> JobOut:
    repo = enabled(svc.ingestion).repo
    job = _run(lambda: repo.cancel(job_id, actor_of(request, admin)))
    if job is None:
        known = repo.get(job_id) is not None
        raise HTTPException(status_code=409 if known else 404, detail=JOB_FINISHED if known else JOB_NOT_FOUND)
    return job_out(job)

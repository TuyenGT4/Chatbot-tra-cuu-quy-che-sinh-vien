"""GET /api/documents: các văn bản quy chế đang áp dụng (còn ít nhất một chunk tìm kiếm mặc định)."""
from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, Request

from .rate_limit import default_limit, limiter
from .schemas import DocumentOut
from .services import Services, get_services

router = APIRouter(prefix="/api")


@router.get("/documents", response_model=list[DocumentOut])
@limiter.limit(default_limit)
def list_documents(request: Request, svc: Services = Depends(get_services)) -> list[DocumentOut]:
    return [DocumentOut(**asdict(d)) for d in svc.repo.list_documents()]

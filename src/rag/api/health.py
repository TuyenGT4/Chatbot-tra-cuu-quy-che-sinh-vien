"""GET /health: kiểm tra DB (rag.db.healthcheck) và kích thước chỉ mục BM25. Không bị giới hạn tần suất."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from .schemas import HealthOut
from .services import Services, get_services

router = APIRouter()


@router.get("/health", response_model=HealthOut)
def health(response: Response, svc: Services = Depends(get_services)) -> HealthOut:
    db = bool(svc.db_ok())
    if not db:
        response.status_code = 503
    return HealthOut(status="ok" if db else "degraded", db=db, bm25_chunks=svc.index_size() if db else None)

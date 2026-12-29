"""POST /api/sessions: tạo phiên mới; GET /api/sessions/{id}: lấy lịch sử hội thoại của phiên.

Phiên ẩn danh: UUID ngẫu nhiên là mã truy cập duy nhất (không đoán được); không có đăng nhập ở phía sinh viên.
"""
from __future__ import annotations

from dataclasses import asdict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request

from .rate_limit import default_limit, limiter
from .repository import ASSISTANT_ERROR, STOPPED_MESSAGE, MessageRecord
from .schemas import MessageOut, SessionDetail, SessionOut, public_status
from .services import Services, get_services

router = APIRouter(prefix="/api")

SESSION_NOT_FOUND = "Không tìm thấy phiên hội thoại"
STATUS_STOPPED = "stopped"  # chỉ có ở API này, DB lưu `error` kèm STOPPED_MESSAGE


def _message_out(m: MessageRecord) -> MessageOut:
    stopped = m.status == ASSISTANT_ERROR and m.content == STOPPED_MESSAGE
    return MessageOut(**{**asdict(m), "status": STATUS_STOPPED if stopped else public_status(m.status)})


@router.post("/sessions", response_model=SessionOut, status_code=201)
@limiter.limit(default_limit)
def create_session(request: Request, svc: Services = Depends(get_services)) -> SessionOut:
    rec = svc.repo.create_session()
    return SessionOut(session_id=UUID(rec.id), created_at=rec.created_at)


@router.get("/sessions/{session_id}", response_model=SessionDetail)
@limiter.limit(default_limit)
def get_session(request: Request, session_id: UUID, svc: Services = Depends(get_services)) -> SessionDetail:
    rec = svc.repo.get_session(str(session_id))
    if rec is None:
        raise HTTPException(status_code=404, detail=SESSION_NOT_FOUND)
    messages = [_message_out(m) for m in svc.repo.session_messages(rec.id)]
    return SessionDetail(session_id=UUID(rec.id), created_at=rec.created_at, messages=messages)

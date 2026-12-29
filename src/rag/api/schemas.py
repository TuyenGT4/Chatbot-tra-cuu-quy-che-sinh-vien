"""Mô hình request/response của API."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from ..config import get_settings


def check_question(value: str) -> str:
    """Quy tắc chung cho câu hỏi người dùng gõ (chat và playground quản trị)."""
    if "\x00" in value:  # PostgreSQL không lưu được NUL trong TEXT
        raise ValueError("Câu hỏi chứa ký tự không hợp lệ")
    value = value.strip()
    if not value:
        raise ValueError("Câu hỏi không được để trống")
    limit = get_settings().chat_max_chars
    if len(value) > limit:
        raise ValueError(f"Câu hỏi dài quá {limit} ký tự")
    return value


class ChatRequest(BaseModel):
    message: str
    session_id: UUID | None = Field(None, description="Bỏ trống để tạo phiên mới")

    @field_validator("message")
    @classmethod
    def _check_message(cls, value: str) -> str:
        return check_question(value)


class SessionOut(BaseModel):
    session_id: UUID
    created_at: datetime


_PUBLIC_REFUSED = "refused"
_INTERNAL_REFUSALS = ("refused_threshold", "refused_llm")


def public_status(status: str | None) -> str | None:
    """Trạng thái trả cho sinh viên: không cho biết lớp nào đã từ chối. DB và API quản trị vẫn dùng giá trị gốc."""
    return _PUBLIC_REFUSED if status in _INTERNAL_REFUSALS else status


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    status: str | None = None
    sources: list[dict[str, Any]] | None = None
    warnings: list[str] | None = None
    created_at: datetime


class SessionDetail(SessionOut):
    messages: list[MessageOut]


class DocumentOut(BaseModel):
    doc_id: str
    so_hieu: str | None
    doc_title: str | None
    chu_de: str | None
    ap_dung: str | None
    effective_date: date | None
    n_chunks: int


class HealthOut(BaseModel):
    status: str
    db: bool
    bm25_chunks: int | None = None

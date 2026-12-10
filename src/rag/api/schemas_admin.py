"""Mô hình request/response của API quản trị."""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    username: str


class AdminDocumentOut(BaseModel):
    doc_id: str
    so_hieu: str | None
    doc_title: str | None
    ap_dung: str | None
    effective_date: date | None
    is_active: bool
    n_chunks: int
    n_searchable: int


class DocumentActiveIn(BaseModel):
    is_active: bool


class ReindexOut(BaseModel):
    file_chunks: int
    missing_in_db: int
    changed: int
    searchable: int


class LogOut(BaseModel):
    id: int
    created_at: datetime
    question: str | None
    status: str | None
    top_score: float | None
    provider: str | None

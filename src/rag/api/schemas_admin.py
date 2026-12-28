"""Mô hình request/response của API quản trị."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Role = Literal["viewer", "editor", "super_admin"]


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    username: str


class MeOut(BaseModel):
    username: str
    role: Role


class UserOut(BaseModel):
    username: str
    role: Role
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None


class UserCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(max_length=64)
    password: str = Field(max_length=256)
    role: Role


class UserPatchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Role | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def _something_to_change(self) -> UserPatchIn:
        if not self.changes():
            raise ValueError("Gửi role hoặc is_active cần đổi")
        return self

    def changes(self) -> dict[str, str | bool]:
        return self.model_dump(exclude_none=True)


class AdminDocumentOut(BaseModel):
    doc_id: str
    so_hieu: str | None
    doc_title: str | None
    ap_dung: str | None
    effective_date: date | None
    is_active: bool
    n_chunks: int
    n_searchable: int
    total_chunks: int
    active_chunks: int
    noisy_table_chunks: int
    eligible_chunks: int | None  # số chunk tìm được nếu bật văn bản; None khi không đọc được chunks.jsonl
    managed_by: Literal["file", "console"] = "file"


class DocumentActiveIn(BaseModel):
    is_active: bool


class ReindexOut(BaseModel):
    file_chunks: int
    missing_in_db: int
    changed: int
    searchable: int
    bm25_last_synced_at: datetime | None = None
    bm25_chunk_count: int | None = None


class LogOut(BaseModel):
    id: int
    created_at: datetime
    question: str | None
    status: str | None
    top_score: float | None
    provider: str | None
    session_id: str | None = None
    rewritten: bool = False
    is_fallback: bool = False
    wall_ms: float | None = None
    warning_codes: list[str] = []

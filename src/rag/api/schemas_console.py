"""Mô hình request/response: nạp văn bản, prompt có phiên bản, sức khỏe hệ thống, thử sinh câu trả lời."""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ..generation.citation import normalize_so_hieu
from ..generation.prompt_rules import MAX_PROMPT_CHARS, PromptKey
from ..ingestion.preview import DocumentMeta
from .schemas import check_question
from .schemas_governance import HieuLuc

DOC_ID_RE = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*")
_HEADER_UNSAFE_RE = re.compile(r"[\[\]|\n\r\x00]")  # các ký tự phân cách của dòng tiêu đề chunk và của trích dẫn
JobStatus = Literal["queued", "running", "succeeded", "failed", "cancelled"]


# ---------------- nạp văn bản ----------------

class IngestionMetaIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    doc_id: str = Field(min_length=3, max_length=80)
    so_hieu: str = Field(min_length=3, max_length=60)
    doc_title: str = Field(min_length=3, max_length=400)
    chu_de: str | None = Field(None, max_length=100)
    doi_tuong: str | None = Field(None, max_length=200)
    ap_dung: str | None = Field(None, max_length=300)
    effective_date: date | None = None
    ngay_ban_hanh: date | None = None
    hieu_luc: HieuLuc = "con_hieu_luc"
    bi_sua_doi_boi: str | None = Field(None, max_length=100)
    source_file: str | None = Field(None, max_length=300)
    start_part: Literal["auto", "decision", "body"] = "auto"

    @field_validator("doc_id")
    @classmethod
    def _slug(cls, value: str) -> str:
        if not DOC_ID_RE.fullmatch(value):
            raise ValueError("Mã văn bản chỉ gồm chữ thường không dấu, số và dấu gạch dưới, ví dụ mock_2026_vi_du")
        return value

    @field_validator("so_hieu", "bi_sua_doi_boi")
    @classmethod
    def _so_hieu(cls, value: str | None) -> str | None:
        if not value:
            return None
        if _HEADER_UNSAFE_RE.search(value) or normalize_so_hieu(value) is None:
            raise ValueError("Số hiệu phải có dạng <số>/<loại>-<cơ quan> thì trích dẫn mới kiểm tra được")
        return value

    @field_validator("doc_title", "chu_de", "doi_tuong", "ap_dung", "source_file")
    @classmethod
    def _one_line(cls, value: str | None) -> str | None:
        if value and _HEADER_UNSAFE_RE.search(value):
            raise ValueError("Không được chứa dấu ngoặc vuông, dấu | hoặc xuống dòng")
        return value or None

    @model_validator(mode="after")
    def _amended_by(self) -> IngestionMetaIn:
        if (self.hieu_luc == "bi_sua_doi") != bool(self.bi_sua_doi_boi):
            raise ValueError("Ghi số hiệu văn bản sửa đổi khi và chỉ khi văn bản đã bị sửa đổi")
        return self

    def to_meta(self, filename: str | None) -> DocumentMeta:
        return DocumentMeta(**{**self.model_dump(), "source_file": self.source_file or filename})


class PreviewChunkOut(BaseModel):
    chunk_id: str
    change: Literal["added", "changed", "unchanged", "kept_manual"]
    citation: str
    article: str | None
    article_title: str | None
    khoan: str | None
    loai_noi_dung: str
    hieu_luc: str
    bi_sua_doi_boi: str | None
    tim_kiem_mac_dinh: bool
    ocr_noisy_table: bool
    page: str | None
    n_tokens: int
    text: str
    old_text: str | None
    manual_override: bool


class RemovedChunkOut(BaseModel):
    chunk_id: str
    citation: str
    text: str
    manual_override: bool


class TokenStats(BaseModel):
    min: int
    p50: int
    p95: int
    max: int


class PreviewStats(BaseModel):
    total: int
    searchable: int
    over_limit: int
    max_tokens: int
    tokens: TokenStats


class DiffCounts(BaseModel):
    added: int
    changed: int
    unchanged: int
    kept_manual: int
    removed: int
    manual_removed: int
    manual_override: int


class PreviewOut(BaseModel):
    digest: str
    doc_id: str
    document_exists: bool
    document_active: bool | None
    start_part: Literal["decision", "body"]
    stats: PreviewStats
    diff: DiffCounts
    warnings: list[str]
    unplaced_lines: list[str]
    unplaced_count: int
    chunks: list[PreviewChunkOut]
    removed: list[RemovedChunkOut]


class JobOut(BaseModel):
    job_id: UUID
    doc_id: str
    status: JobStatus
    progress_current: int
    progress_total: int
    cancel_requested: bool
    summary: dict[str, Any]
    result: dict[str, Any] | None
    error_message: str | None
    created_by: str
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class JobListOut(BaseModel):
    rows: list[JobOut]
    total: int


# ---------------- prompt ----------------

class PromptVersionOut(BaseModel):
    version: int
    content: str
    change_note: str
    is_active: bool
    created_by: str
    created_at: datetime


class PromptRuleOut(BaseModel):
    code: str
    label: str


class PromptOut(BaseModel):
    prompt_key: PromptKey
    active_version: int | None
    matches_file: bool  # bản đang bật giống file trong prompts/ (bản CLI và bộ đánh giá dùng)
    rules: list[PromptRuleOut]
    versions: list[PromptVersionOut]


class PromptsOut(BaseModel):
    prompts: list[PromptOut]
    refusal_message: str
    refusal_placeholder: str
    citation_marker: str
    max_chars: int


class PromptSaveIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(max_length=MAX_PROMPT_CHARS * 2)  # quá MAX_PROMPT_CHARS thì luật "length" báo lỗi rõ hơn
    change_note: str = Field(max_length=500)
    expected_active_version: int = Field(ge=1)

    @field_validator("content")
    @classmethod
    def _no_nul(cls, value: str) -> str:
        if "\x00" in value:
            raise ValueError("Nội dung chứa ký tự không hợp lệ")
        return value.replace("\r\n", "\n").strip()

    @field_validator("change_note")
    @classmethod
    def _note(cls, value: str) -> str:
        if not value.strip() or "\x00" in value:
            raise ValueError("Cần ghi chú lý do thay đổi")
        return value.strip()


class PromptRollbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_active_version: int = Field(ge=1)


class PromptActivatedOut(BaseModel):
    prompt_key: PromptKey
    active_version: int


# ---------------- sức khỏe hệ thống, thử sinh câu trả lời ----------------

class SystemHealthOut(BaseModel):
    rate_limit_backend: Literal["memory", "redis", "memory_fallback"]
    bm25_index_version: int | None       # trong DB
    bm25_loaded_version: int | None      # tiến trình API này đang dùng
    bm25_chunk_count: int | None
    embed_timeout_s: float
    max_concurrent_chats: int
    active_chats: int
    prompt_versions: dict[str, int]
    active_ingestion_job: JobOut | None


class PlaygroundChatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    prompt_override: str | None = Field(None, max_length=MAX_PROMPT_CHARS * 2)

    @field_validator("query")
    @classmethod
    def _check_query(cls, value: str) -> str:
        return check_question(value)


class PlaygroundChatOut(BaseModel):
    status: str
    answer: str
    sources: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    warnings: list[str]
    provider: str | None
    top_score: float | None
    threshold: float
    retrieved_ids: list[str]
    timings_ms: dict[str, float]
    prompt_version: int | None  # None = dùng bản nháp gửi kèm

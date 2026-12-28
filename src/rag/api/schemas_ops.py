"""Mô hình request/response cho tổng quan, chi tiết lượt hỏi và playground của trang quản trị."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from ..generation.threshold import DEFAULT_SIMILARITY_THRESHOLD
from .schemas import check_question

Days = Literal["1", "7", "30", "all"]
Status = Literal["answered", "refused_threshold", "refused_llm", "unverified", "error"]
WarningFilter = Literal["ocr_noisy_table", "unverified", "any"]
MAX_TOP_K = 20


# ---------------- tổng quan ----------------

class WindowOut(BaseModel):
    days: Days
    start: datetime | None = Field(serialization_alias="from")
    end: datetime = Field(serialization_alias="to")


class TotalsOut(BaseModel):
    turns: int
    sessions: int
    unanswered_questions: int


class CountPct(BaseModel):
    count: int
    pct: float


class StatusCount(CountPct):
    status: str


class ProviderCount(BaseModel):
    provider: str
    count: int
    is_fallback: bool


class ProvidersOut(BaseModel):
    primary: str | None
    fallback_count: int
    fallback_pct: float
    by_provider: list[ProviderCount]


class ScoreBucket(BaseModel):
    min: float | None
    max: float | None
    count: int


class HistogramOut(BaseModel):
    threshold: float
    no_score: int
    buckets: list[ScoreBucket]


class LatencyOut(BaseModel):
    n: int
    p50: float | None
    p95: float | None


class TopDocument(BaseModel):
    doc_id: str
    so_hieu: str | None
    doc_title: str | None
    turns: int


class SystemOut(BaseModel):
    active_documents_count: int
    total_documents_count: int
    active_chunks_count: int
    total_chunks_count: int
    bm25_chunk_count: int | None
    bm25_last_synced_at: datetime | None
    bm25_in_sync: bool


class OverviewOut(BaseModel):
    window: WindowOut
    totals: TotalsOut
    status: list[StatusCount]
    warnings: dict[str, CountPct]
    providers: ProvidersOut
    score_histogram: HistogramOut
    latency_ms: dict[str, LatencyOut]
    top_documents: list[TopDocument]
    system: SystemOut


# ---------------- chi tiết một lượt ----------------

class ScoredChunk(BaseModel):
    rank: int
    chunk_id: str
    doc_id: str
    citation: str | None
    dense_score: float | None
    dense_rank: int | None
    dense_backfilled: bool | None
    bm25_score: float | None
    bm25_rank: int | None
    rrf_score: float | None
    ocr_noisy_table: bool
    text: str | None


class TraceChunk(ScoredChunk):
    cited: bool


class TraceQuestion(BaseModel):
    content: str | None
    standalone_question: str | None
    rewrite_reason: str | None


class HistoryTurn(BaseModel):
    question: str
    answer: str
    status: str | None
    created_at: datetime


class TraceRetrieval(BaseModel):
    recorded: bool
    threshold: float | None
    top_score: float | None
    chunks: list[TraceChunk]


class TraceOut(BaseModel):
    id: int
    session_id: str
    created_at: datetime
    status: str | None
    provider: str | None
    is_fallback: bool
    question: TraceQuestion
    history: list[HistoryTurn]
    retrieval: TraceRetrieval
    sources: list[dict[str, Any]]
    answer: str
    warnings: list[str]
    timings_ms: dict[str, float]
    prompt_versions: dict[str, int] | None = None  # None = lượt cũ, hoặc prompt lấy từ file


# ---------------- playground ----------------

class PlaygroundIn(BaseModel):
    query: str
    top_k: int = Field(5, ge=1, le=MAX_TOP_K)
    include_inactive: bool = False
    doc_id: str | None = Field(None, max_length=200)
    threshold_preview: float = Field(DEFAULT_SIMILARITY_THRESHOLD, ge=0, le=1)

    @field_validator("query")
    @classmethod
    def _check_query(cls, value: str) -> str:
        return check_question(value)


class PlaygroundChunk(ScoredChunk):
    hieu_luc: str | None
    bi_sua_doi_boi: str | None
    ap_dung: str | None
    tim_kiem_mac_dinh: bool
    document_active: bool


class PlaygroundOut(BaseModel):
    retrieve_ms: float
    top_dense_score: float | None
    threshold_preview: float
    pass_threshold: bool
    include_inactive: bool
    chunks: list[PlaygroundChunk]

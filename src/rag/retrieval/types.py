"""Kiểu dữ liệu bất biến dùng chung cho các bước truy xuất."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any


@dataclass(frozen=True)
class Candidate:
    """Một ứng viên từ một nhánh (dense hoặc BM25); rank bắt đầu từ 1."""

    chunk_id: str
    score: float
    rank: int


@dataclass(frozen=True)
class FusedResult:
    """Kết quả sau RRF. dense_score/bm25_score = None nếu chunk không có ở nhánh đó."""

    chunk_id: str
    rrf_score: float
    dense_score: float | None
    bm25_score: float | None
    dense_rank: int | None
    bm25_rank: int | None


@dataclass(frozen=True)
class RetrievedChunk:
    """Kết quả cuối cùng trả cho GĐ3: điểm số + metadata trích dẫn (chỉ đọc).

    dense_score luôn có giá trị (đã tính bù cho chunk chỉ lên từ BM25);
    dense_backfilled = True đánh dấu trường hợp tính bù đó.
    """

    chunk_id: str
    rrf_score: float
    dense_score: float
    bm25_score: float | None
    dense_rank: int | None
    bm25_rank: int | None
    dense_backfilled: bool
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    @property
    def content(self) -> str:
        return self.metadata.get("content", "")

    @property
    def citation(self) -> str:
        return self.metadata.get("citation", "")

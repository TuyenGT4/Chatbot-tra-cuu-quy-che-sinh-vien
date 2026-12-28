"""Nhánh sparse: BM25 (rank-bm25) với chỉ mục trong bộ nhớ.

Chỉ mục dựng từ các chunk `tim_kiem_mac_dinh = TRUE` đọc trong DB; lọc tùy chọn
(doc_id/chu_de/ap_dung) áp bằng `RetrievalFilter.matches` trước khi xếp hạng.
Gọi `load_bm25_index` lại để dựng lại chỉ mục sau khi dữ liệu thay đổi (GĐ5 admin).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from types import MappingProxyType
from typing import Any

from rank_bm25 import BM25Okapi

from .tokenizer import tokenize
from .types import Candidate
from .validity_filter import DEFAULT_FILTER, RetrievalFilter

BM25_CANDIDATES = 20
TOKEN_CACHE_SIZE = 2048  # số chunk giữ sẵn kết quả tách từ, đủ cho kho hiện tại (531)
_FILTER_COLUMNS = ("doc_id", "chu_de", "ap_dung", "tim_kiem_mac_dinh")

_LOAD_SQL = """
SELECT chunk_id, doc_id, chu_de, ap_dung, tim_kiem_mac_dinh, so_hieu, article_title, content
FROM chunks WHERE tim_kiem_mac_dinh = TRUE ORDER BY chunk_id
"""


def index_text(row: Mapping[str, Any]) -> str:
    """Văn bản đưa vào BM25: số hiệu + tên điều + nội dung (giúp khớp truy vấn theo số QĐ/tên điều)."""
    parts = (row.get("so_hieu"), row.get("article_title"), row.get("content"))
    return "\n".join(p for p in parts if p)


@lru_cache(maxsize=TOKEN_CACHE_SIZE)
def _chunk_tokens(tokenizer: Callable[[str], list[str]], text: str) -> tuple[str, ...]:
    """Tách từ chiếm gần hết thời gian dựng chỉ mục và giữ GIL; nhớ lại nên sửa một chunk không làm chậm `/api/chat`."""
    return tuple(tokenizer(text))


@dataclass(frozen=True)
class BM25Index:
    chunk_ids: tuple[str, ...]
    metas: tuple[Mapping[str, Any], ...]
    bm25: BM25Okapi | None
    tokenizer: Callable[[str], list[str]]

    @classmethod
    def build(cls, rows: Sequence[Mapping[str, Any]], tokenizer: Callable[[str], list[str]] = tokenize) -> BM25Index:
        if not rows:
            raise ValueError("Không có chunk nào để dựng chỉ mục BM25")
        corpus = [_chunk_tokens(tokenizer, index_text(r)) for r in rows]
        metas = tuple(MappingProxyType({k: r.get(k) for k in _FILTER_COLUMNS}) for r in rows)
        return cls(tuple(r["chunk_id"] for r in rows), metas, BM25Okapi(corpus), tokenizer)

    @classmethod
    def empty(cls, tokenizer: Callable[[str], list[str]] = tokenize) -> BM25Index:
        """Chỉ mục rỗng (admin tắt hết văn bản): mọi truy vấn BM25 trả [] thay vì lỗi."""
        return cls((), (), None, tokenizer)

    def __len__(self) -> int:
        return len(self.chunk_ids)

    def search(self, query: str, flt: RetrievalFilter = DEFAULT_FILTER, limit: int = BM25_CANDIDATES) -> list[Candidate]:
        """Top-`limit` chunk có điểm BM25 > 0 trong tập thỏa bộ lọc."""
        terms = self.tokenizer(query)
        if not terms or self.bm25 is None:
            return []
        scores = self.bm25.get_scores(terms)
        ranked = sorted(
            (i for i, s in enumerate(scores) if s > 0 and flt.matches(self.metas[i])),
            key=lambda i: (-scores[i], self.chunk_ids[i]),
        )[:limit]
        return [Candidate(self.chunk_ids[i], float(scores[i]), rank) for rank, i in enumerate(ranked, start=1)]


def load_bm25_index(conn, tokenizer: Callable[[str], list[str]] = tokenize) -> BM25Index:
    """Đọc các chunk hợp lệ từ DB và dựng (hoặc dựng lại) chỉ mục BM25."""
    cur = conn.execute(_LOAD_SQL)
    cols = [d.name for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    return BM25Index.build(rows, tokenizer) if rows else BM25Index.empty(tokenizer)

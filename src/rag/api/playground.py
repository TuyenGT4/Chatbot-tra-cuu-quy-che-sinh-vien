"""Playground chỉ truy xuất cho trang quản trị: KHÔNG gọi LLM, KHÔNG ghi vào phiên chat.

- Mặc định: gọi thẳng `HybridRetriever.retrieve`, nên kết quả giống hệt bước truy xuất của `/api/chat`.
- `include_inactive`: lõi truy xuất luôn loại chunk ẩn (bộ lọc, chỉ mục BM25, `finalize`), nên ở đây ghép lại các
  hàm có sẵn với bộ lọc riêng và một chỉ mục BM25 riêng cho toàn bộ chunk. Điểm BM25 vì thế lệch nhẹ so với chat.
  Chỉ mục này dựng ở lần gọi đầu tiên, không dựng lúc khởi động, và bị xóa khi admin re-index.
"""
from __future__ import annotations

import threading
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from ..retrieval.bm25_search import BM25Index
from ..retrieval.retriever import META_COLUMNS, HybridRetriever, fetch_details
from ..retrieval.rrf import rrf_fuse
from ..retrieval.types import RetrievedChunk
from ..retrieval.validity_filter import RetrievalFilter
from ..retrieval.vector_search import vector_search

_ALL_CHUNKS_SQL = """
SELECT chunk_id, doc_id, chu_de, ap_dung, tim_kiem_mac_dinh, so_hieu, article_title, content
FROM chunks ORDER BY chunk_id
"""
_EXTRA_SQL = """
SELECT c.chunk_id, c.bi_sua_doi_boi, d.is_active
FROM chunks c JOIN documents d USING (doc_id) WHERE c.chunk_id = ANY(%s)
"""


@dataclass(frozen=True)
class AllChunksFilter:
    """Cùng giao diện với RetrievalFilter nhưng KHÔNG lọc `tim_kiem_mac_dinh`; chỉ dùng để gỡ lỗi."""

    doc_ids: tuple[str, ...] = ()

    def to_sql(self) -> tuple[str, list[Any]]:
        return ("doc_id = ANY(%s)", [list(self.doc_ids)]) if self.doc_ids else ("TRUE", [])

    def matches(self, meta: Mapping[str, Any]) -> bool:
        return not self.doc_ids or meta.get("doc_id") in self.doc_ids


@dataclass(frozen=True)
class PlaygroundResult:
    chunks: Sequence[RetrievedChunk]
    extras: Mapping[str, tuple[str | None, bool]]  # chunk_id -> (bi_sua_doi_boi, văn bản đang bật)
    retrieve_ms: float


class Playground:
    def __init__(self, retriever: HybridRetriever) -> None:
        self._retriever = retriever
        self._full_index: BM25Index | None = None
        self._lock = threading.Lock()

    def reset(self) -> None:
        """Bỏ chỉ mục toàn bộ chunk; lần gọi `include_inactive` kế tiếp sẽ dựng lại từ DB."""
        with self._lock:
            self._full_index = None

    def _index(self) -> BM25Index:
        with self._lock:  # lượt gọi đồng thời chờ ở đây thay vì cùng dựng
            if self._full_index is None:
                with self._retriever.pool.connection() as conn:
                    cur = conn.execute(_ALL_CHUNKS_SQL)
                    cols = [d.name for d in cur.description]
                    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
                self._full_index = BM25Index.build(rows) if rows else BM25Index.empty()
            return self._full_index

    def retrieve(self, query: str, top_k: int, include_inactive: bool, doc_id: str | None) -> PlaygroundResult:
        doc_ids = (doc_id,) if doc_id else ()
        index = self._index() if include_inactive else None  # không tính thời gian dựng chỉ mục vào retrieve_ms
        started = time.perf_counter()
        if index is None:
            chunks = self._retriever.retrieve(query, top_k, RetrievalFilter(doc_ids=doc_ids))
        else:
            chunks = self._retrieve_all(index, query, top_k, AllChunksFilter(doc_ids))
        elapsed = round((time.perf_counter() - started) * 1000, 1)
        with self._retriever.pool.connection() as conn:
            rows = conn.execute(_EXTRA_SQL, [[c.chunk_id for c in chunks]]).fetchall()
        return PlaygroundResult(chunks, {r[0]: (r[1], r[2]) for r in rows}, elapsed)

    def _retrieve_all(self, index: BM25Index, query: str, top_k: int, flt: AllChunksFilter) -> list[RetrievedChunk]:
        r = self._retriever
        qvec = r.embedder.encode([query])[0]
        sparse = index.search(query, flt, r.bm25_candidates)
        with r.pool.connection() as conn:
            fused = rrf_fuse(vector_search(conn, qvec, flt, r.dense_candidates), sparse, r.rrf_k)[:top_k]
            details = fetch_details(conn, qvec, [f.chunk_id for f in fused])
        out = []
        for f in fused:
            row = details.get(f.chunk_id)
            if row is None:  # chunk vừa bị xóa khỏi DB
                continue
            backfilled = f.dense_score is None
            out.append(RetrievedChunk(
                chunk_id=f.chunk_id, rrf_score=f.rrf_score,
                dense_score=float(row["dense_cosine"]) if backfilled else f.dense_score,
                bm25_score=f.bm25_score, dense_rank=f.dense_rank, bm25_rank=f.bm25_rank,
                dense_backfilled=backfilled, metadata=MappingProxyType({k: row[k] for k in META_COLUMNS}),
            ))
        return out

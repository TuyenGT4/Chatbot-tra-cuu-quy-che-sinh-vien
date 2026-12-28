"""Ghép các bước truy xuất: lọc hiệu lực → vector + BM25 → RRF → top-k → tính bù dense_score + metadata.

Chế độ `mode`: "hybrid" (mặc định), "dense" hoặc "bm25" (để so sánh khi đánh giá).
Ở mọi chế độ, dense_score của top-k đều là cosine thật (tính bù nếu chunk không có ở nhánh dense),
để threshold.py (GĐ3) không bị None và không từ chối nhầm câu khớp từ khóa (B+, số hiệu QĐ...).
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from types import MappingProxyType
from typing import Any, Literal

from ..embedder import Embedder
from .bm25_search import BM25_CANDIDATES, BM25Index, load_bm25_index
from .rrf import RRF_K, rrf_fuse
from .types import FusedResult, RetrievedChunk
from .validity_filter import DEFAULT_FILTER, RetrievalFilter
from .vector_search import DENSE_CANDIDATES, to_query_vector, vector_search

Mode = Literal["hybrid", "dense", "bm25"]

# Metadata trả kèm mỗi kết quả (luôn có ap_dung). Không lấy cột embedding.
META_COLUMNS = (
    "chunk_id", "doc_id", "so_hieu", "doc_title", "chu_de", "hieu_luc", "ap_dung", "effective_date",
    "article", "article_title", "khoan", "page", "citation", "content", "loai_noi_dung",
    "tim_kiem_mac_dinh", "ocr_noisy_table",
)
_DETAIL_SQL = (
    f"SELECT {', '.join(META_COLUMNS)}, 1 - (embedding <=> %s) AS dense_cosine "
    "FROM chunks WHERE chunk_id = ANY(%s)"
)


def fetch_details(conn, query_vec: Sequence[float], chunk_ids: Sequence[str]) -> dict[str, dict[str, Any]]:
    """1 truy vấn: metadata + cosine similarity thật của các chunk_id với câu hỏi."""
    if not chunk_ids:
        return {}
    cur = conn.execute(_DETAIL_SQL, [to_query_vector(query_vec), list(chunk_ids)])
    cols = [d.name for d in cur.description]
    return {row[0]: dict(zip(cols, row)) for row in cur.fetchall()}


def finalize(fused: Sequence[FusedResult], details: dict[str, dict[str, Any]]) -> list[RetrievedChunk]:
    """Gắn metadata và tính bù dense_score (chỉ khi nhánh dense không có chunk đó)."""
    out = []
    for r in fused:
        row = details.get(r.chunk_id)
        if row is None:  # chunk đã bị xóa giữa chừng: bỏ qua thay vì trả dữ liệu thiếu
            continue
        if not row["tim_kiem_mac_dinh"]:
            # DB là nguồn sự thật (RULES.md §2): chỉ mục BM25 trong RAM có thể còn cũ ngay sau khi admin tắt văn bản
            # (hoặc khi dựng lại chỉ mục lỗi), nên không bao giờ trả chunk đã bị loại khỏi tìm kiếm mặc định.
            continue
        backfilled = r.dense_score is None
        dense = float(row["dense_cosine"]) if backfilled else r.dense_score
        meta = MappingProxyType({k: row[k] for k in META_COLUMNS})
        out.append(
            RetrievedChunk(
                chunk_id=r.chunk_id, rrf_score=r.rrf_score, dense_score=dense, bm25_score=r.bm25_score,
                dense_rank=r.dense_rank, bm25_rank=r.bm25_rank, dense_backfilled=backfilled, metadata=meta,
            )
        )
    return out


class HybridRetriever:
    def __init__(
        self,
        pool,
        embedder: Embedder,
        bm25_index: BM25Index | None = None,
        top_k: int = 5,
        dense_candidates: int = DENSE_CANDIDATES,
        bm25_candidates: int = BM25_CANDIDATES,
        rrf_k: int = RRF_K,
    ) -> None:
        self.pool = pool
        self.embedder = embedder
        self._bm25 = bm25_index
        self.top_k = top_k
        self.dense_candidates = dense_candidates
        self.bm25_candidates = bm25_candidates
        self.rrf_k = rrf_k

    @property
    def bm25_index(self) -> BM25Index:
        if self._bm25 is None:
            self.rebuild_bm25_index()
        return self._bm25

    def rebuild_bm25_index(self) -> None:
        """Dựng lại chỉ mục BM25 từ DB (gọi sau khi admin cập nhật văn bản)."""
        with self.pool.connection() as conn:
            self.install_bm25_index(load_bm25_index(conn))

    def install_bm25_index(self, index: BM25Index) -> None:
        """Thay chỉ mục bằng một phép gán: truy vấn đang chạy thấy chỉ mục cũ hoặc mới, không bao giờ dở dang."""
        self._bm25 = index

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        flt: RetrievalFilter = DEFAULT_FILTER,
        mode: Mode = "hybrid",
    ) -> list[RetrievedChunk]:
        query = (query or "").strip()
        if not query:
            return []
        k = top_k or self.top_k
        qvec = self.embedder.encode([query])[0]
        sparse = self.bm25_index.search(query, flt, self.bm25_candidates) if mode != "dense" else []
        with self.pool.connection() as conn:
            dense = vector_search(conn, qvec, flt, self.dense_candidates) if mode != "bm25" else []
            top = rrf_fuse(dense, sparse, self.rrf_k)[:k]
            details = fetch_details(conn, qvec, [r.chunk_id for r in top])
        return finalize(top, details)


def with_metadata(chunk: RetrievedChunk, **extra: Any) -> RetrievedChunk:
    """Tạo bản sao có thêm metadata (không sửa đối tượng gốc)."""
    return replace(chunk, metadata=MappingProxyType({**chunk.metadata, **extra}))

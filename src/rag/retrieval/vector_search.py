"""Nhánh dense: tìm theo cosine trên pgvector, quét CHÍNH XÁC trong tập đã lọc.

Lý do không dùng index HNSW: HNSW lọc WHERE *sau* khi quét đồ thị nên có thể trả thiếu
ứng viên. Tập hợp lệ chỉ ~336 chunk, nên CTE `AS MATERIALIZED` (ngăn planner dùng index)
cho kết quả chính xác, luôn đủ `limit` ứng viên mà vẫn chỉ vài ms.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from .types import Candidate
from .validity_filter import DEFAULT_FILTER, RetrievalFilter

DENSE_CANDIDATES = 20

_SEARCH_SQL = """
WITH cand AS MATERIALIZED (
    SELECT chunk_id, embedding FROM chunks WHERE {where}
)
SELECT chunk_id, 1 - (embedding <=> %s) AS score
FROM cand
ORDER BY embedding <=> %s, chunk_id
LIMIT %s
"""


def to_query_vector(vec: Sequence[float]) -> np.ndarray:
    return np.asarray(vec, dtype=np.float32)


def vector_search(
    conn,
    query_vec: Sequence[float],
    flt: RetrievalFilter = DEFAULT_FILTER,
    limit: int = DENSE_CANDIDATES,
) -> list[Candidate]:
    """Top-`limit` chunk theo cosine similarity (1 - khoảng cách) trong tập đã lọc."""
    where, params = flt.to_sql()
    q = to_query_vector(query_vec)
    rows = conn.execute(_SEARCH_SQL.format(where=where), [*params, q, q, limit]).fetchall()
    return [Candidate(chunk_id=cid, score=float(score), rank=i) for i, (cid, score) in enumerate(rows, start=1)]

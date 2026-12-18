"""Reciprocal Rank Fusion: điểm = Σ 1 / (k + rank) qua các nhánh.

Giữ nguyên dense_score / bm25_score gốc; chunk vắng ở nhánh nào thì điểm nhánh đó = None
(KHÔNG gán 0 — retriever sẽ tính bù dense_score thật cho top-k cuối cùng).
"""
from __future__ import annotations

from collections.abc import Sequence

from .types import Candidate, FusedResult

RRF_K = 60


def rrf_fuse(dense: Sequence[Candidate], sparse: Sequence[Candidate], k: int = RRF_K) -> list[FusedResult]:
    if k <= 0:
        raise ValueError("k của RRF phải > 0")
    by_dense = {c.chunk_id: c for c in dense}
    by_sparse = {c.chunk_id: c for c in sparse}
    fused = []
    for cid in by_dense.keys() | by_sparse.keys():
        d, s = by_dense.get(cid), by_sparse.get(cid)
        score = (1.0 / (k + d.rank) if d else 0.0) + (1.0 / (k + s.rank) if s else 0.0)
        fused.append(
            FusedResult(
                chunk_id=cid,
                rrf_score=score,
                dense_score=d.score if d else None,
                bm25_score=s.score if s else None,
                dense_rank=d.rank if d else None,
                bm25_rank=s.rank if s else None,
            )
        )
    # Hòa điểm: ưu tiên chunk có dense_score cao hơn, rồi chunk_id để ổn định.
    fused.sort(key=lambda r: (-r.rrf_score, -(r.dense_score if r.dense_score is not None else -1.0), r.chunk_id))
    return fused

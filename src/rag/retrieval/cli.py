"""Gõ thử truy xuất: PYTHONPATH=src uv run python -m rag.retrieval.cli "câu hỏi" [--top-k 5] [--mode hybrid]"""
from __future__ import annotations

import argparse


def format_result(i: int, r) -> str:
    dense = f"{r.dense_score:.3f}" + (" (bù)" if r.dense_backfilled else "")
    bm25 = f"{r.bm25_score:.2f}" if r.bm25_score is not None else "—"
    snippet = " ".join(r.content.split())[:160]
    return (
        f"{i}. {r.citation}\n   rrf={r.rrf_score:.4f} dense={dense} bm25={bm25} "
        f"hạng(d/b)={r.dense_rank}/{r.bm25_rank} ap_dung={r.metadata.get('ap_dung')}\n   {snippet}…"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Thử truy xuất hybrid")
    ap.add_argument("query")
    ap.add_argument("--top-k", type=int, default=None)
    ap.add_argument("--mode", choices=["hybrid", "dense", "bm25"], default="hybrid")
    args = ap.parse_args()

    from ..config import get_settings
    from ..db import close_pool, get_pool
    from ..embedder import BgeM3Embedder
    from .retriever import HybridRetriever

    s = get_settings()
    retriever = HybridRetriever(
        get_pool(), BgeM3Embedder(s.embedding_model, s.embedding_dim, s.embedding_batch_size), top_k=s.retrieval_top_k
    )
    try:
        for i, r in enumerate(retriever.retrieve(args.query, args.top_k, mode=args.mode), start=1):
            print(format_result(i, r))
    finally:
        close_pool()


if __name__ == "__main__":
    main()

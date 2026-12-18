"""Nạp `chunks.jsonl` vào PostgreSQL/pgvector bằng vector GIẢ deterministic, CHỈ dùng cho CI.

Vì sao: các test DB (`pytest -m db`) kiểm tra schema, truy vấn SQL/pgvector, lọc hiệu lực, BM25 từ DB và API;
không test nào đo chất lượng ngữ nghĩa. Nạp bge-m3 thật trong CI tốn ~2,3 GB tải về và nhiều phút CPU. Chất lượng
truy xuất thật của bge-m3 được đo riêng bằng bộ eval (`eval/run_eval.py`, `docs/eval_retrieval*.md`).

KHÔNG dùng cho dữ liệu thật: vector ở đây không mang ngữ nghĩa. Script tái sử dụng `rag.ingest.ingest`, nên không
sửa `src/rag/ingest.py`.

Chạy:  PYTHONPATH=src uv run python scripts/ci_seed_db.py [--chunks dataset_processed/chunks.jsonl]
Cần biến môi trường POSTGRES_* (xem rag.config.Settings) và PostgreSQL đã cài extension pgvector.
"""
from __future__ import annotations

import argparse
import hashlib
import math
import random
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from rag.config import get_settings  # noqa: E402
from rag.ingest import ingest, iter_chunks  # noqa: E402


def fake_unit_vector(text: str, dim: int) -> list[float]:
    """Vector chuẩn hóa (độ dài 1) xác định hoàn toàn bởi `text`: cùng văn bản -> cùng vector, mọi lần chạy."""
    seed = int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")
    rng = random.Random(seed)
    vec = [rng.gauss(0.0, 1.0) for _ in range(dim)]
    norm = math.sqrt(sum(x * x for x in vec))
    return [x / norm for x in vec]


class FakeDeterministicEmbedder:
    """Thỏa Protocol `rag.embedder.Embedder` (thuộc tính `dim` + `encode`) mà không cần tải model."""

    def __init__(self, dim: int) -> None:
        self.dim = dim

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        return [fake_unit_vector(t, self.dim) for t in texts]


def main() -> None:
    ap = argparse.ArgumentParser(description="Nạp chunks.jsonl vào PostgreSQL với vector giả (chỉ CI)")
    ap.add_argument("--chunks", default=str(ROOT / "dataset_processed" / "chunks.jsonl"))
    ap.add_argument("--schema", default=str(ROOT / "db" / "schema.sql"))
    args = ap.parse_args()

    import psycopg
    from pgvector.psycopg import register_vector

    s = get_settings()
    schema_sql = Path(args.schema).read_text(encoding="utf-8")
    with psycopg.connect(s.dsn) as conn:
        conn.execute(schema_sql)  # tạo extension + bảng (idempotent)
        conn.commit()
        register_vector(conn)
        n = ingest(conn, iter_chunks(args.chunks), FakeDeterministicEmbedder(s.embedding_dim), s.embedding_batch_size)
        # Chạy lại schema (idempotent) để bảng `documents` được đồng bộ từ `chunks` vừa nạp.
        conn.execute(schema_sql)
        conn.commit()
        docs = conn.execute("SELECT count(*) FROM documents").fetchone()[0]
    print(f"Đã nạp {n} chunk (vector GIẢ, chỉ cho CI) và {docs} văn bản vào '{s.postgres_db}'.")


if __name__ == "__main__":
    main()

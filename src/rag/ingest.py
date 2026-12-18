"""Nạp chunks.jsonl vào PostgreSQL/pgvector: sinh embedding bge-m3 rồi upsert theo chunk_id.

Tách phần logic thuần (chunk_to_row, build_records) khỏi I/O DB để test không cần model/DB.
Chạy:  uv run python -m rag.ingest --chunks dataset_processed/chunks.jsonl --apply-schema
"""
from __future__ import annotations

import argparse
import json
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path

from .config import get_settings
from .embedder import Embedder

# Thứ tự cột phải khớp SQL bên dưới. 'content' <= trường 'text' của chunk.
COLUMNS = [
    "chunk_id", "doc_id", "so_hieu", "doc_title", "nam", "chu_de", "doi_tuong",
    "hieu_luc", "bi_sua_doi_boi", "ngay_ban_hanh", "effective_date", "ap_dung", "phan",
    "chuong", "muc", "article", "article_title", "khoan", "part_label", "page",
    "page_start", "page_end", "citation", "content", "n_chars", "n_tokens",
    "char_start", "char_end", "loai_noi_dung", "tim_kiem_mac_dinh",
    "ocr_corrected", "ocr_noisy_table", "ocr_fixes", "embedding",
]

_UPDATE = ", ".join(f"{c} = EXCLUDED.{c}" for c in COLUMNS if c != "chunk_id")
INSERT_SQL = (
    f"INSERT INTO chunks ({', '.join(COLUMNS)}) VALUES ({', '.join(['%s'] * len(COLUMNS))}) "
    f"ON CONFLICT (chunk_id) DO UPDATE SET {_UPDATE}, updated_at = now()"
)


def iter_chunks(path: str | Path) -> Iterator[dict]:
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def chunk_to_row(chunk: dict, embedding: Sequence[float]) -> tuple:
    """Ánh xạ 1 chunk + vector của nó thành tuple tham số theo đúng thứ tự COLUMNS."""
    def g(key):
        return chunk.get(key)

    values = {
        "chunk_id": chunk["chunk_id"],
        "doc_id": chunk["doc_id"],
        "so_hieu": g("so_hieu"),
        "doc_title": g("doc_title"),
        "nam": g("nam"),
        "chu_de": g("chu_de"),
        "doi_tuong": g("doi_tuong"),
        "hieu_luc": g("hieu_luc"),
        "bi_sua_doi_boi": g("bi_sua_doi_boi"),
        "ngay_ban_hanh": g("ngay_ban_hanh") or None,
        "effective_date": g("effective_date") or None,
        "ap_dung": g("ap_dung"),
        "phan": g("phan"),
        "chuong": g("chuong"),
        "muc": g("muc"),
        "article": g("article"),
        "article_title": g("article_title"),
        "khoan": g("khoan"),
        "part_label": g("part_label"),
        "page": g("page"),
        "page_start": g("page_start"),
        "page_end": g("page_end"),
        "citation": chunk["citation"],
        "content": chunk["text"],
        "n_chars": g("n_chars"),
        "n_tokens": g("n_tokens"),
        "char_start": g("char_start"),
        "char_end": g("char_end"),
        "loai_noi_dung": g("loai_noi_dung"),
        "tim_kiem_mac_dinh": bool(g("tim_kiem_mac_dinh")),
        "ocr_corrected": bool(g("ocr_corrected")),
        "ocr_noisy_table": bool(g("ocr_noisy_table")),
        "ocr_fixes": int(g("ocr_fixes") or 0),
        "embedding": list(embedding),
    }
    return tuple(values[c] for c in COLUMNS)


def _batched(items: Iterable[dict], size: int) -> Iterator[list[dict]]:
    buf: list[dict] = []
    for it in items:
        buf.append(it)
        if len(buf) >= size:
            yield buf
            buf = []
    if buf:
        yield buf


def build_records(chunks: Sequence[dict], embedder: Embedder) -> list[tuple]:
    """Sinh vector cho 1 lô chunk rồi trả list tuple sẵn sàng insert (không chạm DB)."""
    vecs = embedder.encode([c["text"] for c in chunks])
    if len(vecs) != len(chunks):
        raise ValueError(f"Số vector ({len(vecs)}) khác số chunk ({len(chunks)})")
    return [chunk_to_row(c, v) for c, v in zip(chunks, vecs)]


def ingest(conn, chunks: Iterable[dict], embedder: Embedder, batch_size: int = 16) -> int:
    """Nạp toàn bộ chunk vào DB theo lô; trả tổng số dòng đã upsert."""
    total = 0
    with conn.cursor() as cur:
        for batch in _batched(chunks, batch_size):
            rows = build_records(batch, embedder)
            cur.executemany(INSERT_SQL, rows)
            total += len(rows)
    conn.commit()
    return total


def main() -> None:
    ap = argparse.ArgumentParser(description="Nạp chunks.jsonl vào PostgreSQL/pgvector")
    ap.add_argument("--chunks", default="dataset_processed/chunks.jsonl")
    ap.add_argument("--apply-schema", action="store_true", help="Chạy db/schema.sql trước khi nạp")
    ap.add_argument("--schema", default="db/schema.sql")
    args = ap.parse_args()

    import psycopg
    from pgvector.psycopg import register_vector

    from .embedder import BgeM3Embedder

    s = get_settings()
    embedder = BgeM3Embedder(s.embedding_model, s.embedding_dim, s.embedding_batch_size)
    with psycopg.connect(s.dsn) as conn:
        if args.apply_schema:
            conn.execute(Path(args.schema).read_text(encoding="utf-8"))
            conn.commit()
        register_vector(conn)
        n = ingest(conn, iter_chunks(args.chunks), embedder, s.embedding_batch_size)
    print(f"Đã nạp/cập nhật {n} chunk vào '{s.postgres_db}'.")


if __name__ == "__main__":
    main()

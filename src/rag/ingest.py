"""Nạp chunks.jsonl vào PostgreSQL/pgvector: sinh embedding bge-m3 rồi upsert theo chunk_id.

Tách phần logic thuần (chunk_to_row, build_records) khỏi I/O DB để test không cần model/DB.
Chạy:  uv run python -m rag.ingest --chunks dataset_processed/chunks.jsonl --apply-schema
"""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path

from .config import get_settings
from .embedder import Embedder

# Thứ tự cột phải khớp SQL bên dưới; tập cột phải khớp bảng `chunks` (xem column_mismatch). 'content' <= trường 'text' của chunk.
COLUMNS = [
    "chunk_id", "doc_id", "so_hieu", "doc_title", "nam", "chu_de", "doi_tuong",
    "hieu_luc", "bi_sua_doi_boi", "ngay_ban_hanh", "effective_date", "ap_dung", "phan",
    "chuong", "muc", "article", "article_title", "khoan", "part_label", "page",
    "page_start", "page_end", "citation", "content", "n_chars", "n_tokens",
    "char_start", "char_end", "loai_noi_dung", "tim_kiem_mac_dinh",
    "ocr_corrected", "ocr_noisy_table", "ocr_fixes", "embedding",
]

_UPDATE = ", ".join(f"{c} = EXCLUDED.{c}" for c in COLUMNS if c != "chunk_id")
_UPSERT = (
    f"INSERT INTO chunks ({', '.join(COLUMNS)}) VALUES ({', '.join(['%s'] * len(COLUMNS))}) "
    f"ON CONFLICT (chunk_id) DO UPDATE SET {_UPDATE}, updated_at = now()"
)
KEEP_MANUAL = " WHERE NOT chunks.manual_override"  # bản sửa tay của admin không bị file ghi đè
INSERT_SQL = _UPSERT + KEEP_MANUAL
FORCE_INSERT_SQL = _UPSERT + ", manual_override = FALSE, manual_search_flag = NULL, updated_by = NULL"
# Cột chỉ có trong DB (DB hoặc trang quản trị tự ghi), không lấy từ chunks.jsonl
DB_ONLY_COLUMNS = frozenset({"updated_at", "manual_override", "manual_search_flag", "updated_by", "source_search_flag"})
MANUAL_IDS_SQL = "SELECT chunk_id FROM chunks WHERE manual_override"
# Văn bản admin đã nạp lại qua trang quản trị: chunks.jsonl không còn là nguồn của nó
CONSOLE_DOCS_SQL = "SELECT doc_id FROM documents WHERE managed_by = 'console'"
# Giữ lại bản sửa tay sắp bị --force-override ghi đè, để còn tra lại được
AUDIT_FORCE_SQL = """
INSERT INTO admin_audit_logs (admin_username, action, target_type, target_id, before_json, after_json)
SELECT 'cli', 'chunk.force_override', 'chunk', chunk_id, to_jsonb(chunks) - 'embedding',
       '{"manual_override": false, "source": "chunks.jsonl"}'::jsonb
FROM chunks WHERE manual_override AND chunk_id = ANY(%s)
"""
# Bản sửa tay của văn bản do trang quản trị quản lý mà file không có: sắp bị --force-override xóa
AUDIT_RECLAIM_SQL = """
INSERT INTO admin_audit_logs (admin_username, action, target_type, target_id, before_json, after_json)
SELECT 'cli', 'document.force_override', 'document', d.doc_id,
       to_jsonb(d) || jsonb_build_object('deleted_chunks', COALESCE((
           SELECT jsonb_agg(to_jsonb(c) - 'embedding') FROM chunks c
           WHERE c.doc_id = d.doc_id AND NOT c.chunk_id = ANY(%s)), '[]'::jsonb)),
       '{"managed_by": "file", "source": "chunks.jsonl"}'::jsonb
FROM documents d WHERE d.doc_id = ANY(%s)
"""
RECLAIM_DOCUMENT_SQL = """
UPDATE documents SET managed_by = 'file', source_file = NULL, so_hieu = %s, doc_title = %s, chu_de = %s, ap_dung = %s,
       effective_date = %s, updated_at = now() WHERE doc_id = %s
"""
BUMP_INDEX_SQL = "UPDATE system_metadata SET value = value + 1, updated_at = now() WHERE key = 'bm25_index_version'"
REQUIRED_KEYS = ("chunk_id", "doc_id", "citation", "text")  # ứng với các cột NOT NULL không có mặc định

# Tạo dòng `documents` cho văn bản mới; dòng đã có (kể cả admin đã sửa) giữ nguyên.
SYNC_DOCUMENTS_SQL = """
INSERT INTO documents (doc_id, so_hieu, doc_title, chu_de, ap_dung, effective_date, is_active)
SELECT doc_id, max(so_hieu), max(doc_title), max(chu_de), max(ap_dung), max(effective_date),
       bool_or(tim_kiem_mac_dinh)
FROM chunks
GROUP BY doc_id
ON CONFLICT (doc_id) DO NOTHING
"""
# Upsert ghi lại cờ gốc từ file, nên phải ẩn lại chunk của văn bản admin đã tắt (cùng nguyên tắc với admin_service).
KEEP_INACTIVE_SQL = """
UPDATE chunks c SET tim_kiem_mac_dinh = FALSE
FROM documents d WHERE d.doc_id = c.doc_id AND NOT d.is_active AND c.tim_kiem_mac_dinh
"""
# Chunk của văn bản do file quản lý mà file mới không còn: tắt tìm kiếm, không xóa. Tham số: (doc_id có trong file,
# chunk_id có trong file). Văn bản không có trong file lần này thì không đụng tới.
AUDIT_RETIRE_SQL = """
INSERT INTO admin_audit_logs (admin_username, action, target_type, target_id, before_json, after_json)
SELECT 'cli', 'chunk.ingest_search_off', 'chunk', c.chunk_id, to_jsonb(c) - 'embedding',
       to_jsonb(c) - 'embedding' || '{"tim_kiem_mac_dinh": false, "manual_search_flag": false}'::jsonb
FROM chunks c, documents d WHERE d.doc_id = c.doc_id AND d.managed_by = 'file' AND c.doc_id = ANY(%s)
     AND NOT c.chunk_id = ANY(%s) AND c.manual_override AND (c.tim_kiem_mac_dinh OR c.manual_search_flag)
"""
RETIRE_SQL = """
UPDATE chunks c SET tim_kiem_mac_dinh = FALSE, updated_at = now(),
       manual_search_flag = CASE WHEN c.manual_override THEN FALSE END
FROM documents d WHERE d.doc_id = c.doc_id AND d.managed_by = 'file' AND c.doc_id = ANY(%s)
     AND NOT c.chunk_id = ANY(%s) AND (c.tim_kiem_mac_dinh OR c.manual_search_flag)
"""


class ChunkDataError(ValueError):
    """Dữ liệu trong chunks.jsonl thiếu hoặc trùng khóa bắt buộc."""


def require_keys(chunk: dict) -> None:
    if missing := [k for k in REQUIRED_KEYS if not chunk.get(k)]:
        raise ChunkDataError(f"Chunk {chunk.get('chunk_id') or '(không có chunk_id)'} thiếu hoặc rỗng khóa bắt buộc: "
                             f"{', '.join(missing)}")


def validate_chunks(chunks: Sequence[dict]) -> None:
    """Kiểm tra cả file trước khi nạp model, để không tốn vài phút embedding rồi mới lỗi."""
    if not chunks:
        raise ChunkDataError("File chunks không có dòng nào")
    seen: set[str] = set()
    for c in chunks:
        require_keys(c)
        if c["chunk_id"] in seen:
            raise ChunkDataError(f"Trùng chunk_id: {c['chunk_id']}")
        seen.add(c["chunk_id"])


def column_mismatch(conn) -> str | None:
    """Mô tả chênh lệch giữa COLUMNS và bảng `chunks` trong DB; None nếu khớp."""
    rows = conn.execute("SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = current_schema() AND table_name = 'chunks'").fetchall()
    in_db = {r[0] for r in rows}
    if not in_db:
        return "chưa có bảng chunks (chạy: python -m rag.migrate up)"
    missing, extra = set(COLUMNS) - in_db, in_db - set(COLUMNS) - DB_ONLY_COLUMNS
    if not missing and not extra:
        return None
    return f"COLUMNS lệch với bảng chunks: thiếu trong DB {sorted(missing)}, thiếu trong COLUMNS {sorted(extra)}"


def iter_chunks(path: str | Path) -> Iterator[dict]:
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def chunk_to_row(chunk: dict, embedding: Sequence[float]) -> tuple:
    """Ánh xạ 1 chunk + vector của nó thành tuple tham số theo đúng thứ tự COLUMNS."""
    require_keys(chunk)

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
    for c in chunks:
        require_keys(c)
    vecs = embedder.encode([c["text"] for c in chunks])
    if len(vecs) != len(chunks):
        raise ValueError(f"Số vector ({len(vecs)}) khác số chunk ({len(chunks)})")
    return [chunk_to_row(c, v) for c, v in zip(chunks, vecs)]


def ingest(conn, chunks: Iterable[dict], embedder: Embedder, batch_size: int = 16,
           force_override: bool = False, commit: bool = True) -> int:
    """Nạp chunk theo lô rồi đồng bộ `documents`, tất cả trong một giao dịch; trả số dòng đã upsert.

    Chunk admin đã sửa tay được bỏ qua (không nhúng lại, không ghi đè), trừ khi `force_override`.
    Chunk cũ của các văn bản trong `chunks` mà lần này không còn thì bị tắt tìm kiếm, nên phải truyền đủ chunk của
    mỗi văn bản trong một lần gọi. `commit=False` khi người gọi còn ghi thêm vào cùng giao dịch.
    """
    chunks = list(chunks)
    in_file = [sorted({c["doc_id"] for c in chunks}), [c["chunk_id"] for c in chunks]]
    total = 0
    upsert = FORCE_INSERT_SQL if force_override else INSERT_SQL
    with conn.cursor() as cur:
        manual: set[str] = set()
        if not force_override:
            cur.execute(MANUAL_IDS_SQL)
            manual = {row[0] for row in cur.fetchall()}
        for batch in _batched((c for c in chunks if c.get("chunk_id") not in manual), batch_size):
            rows = build_records(batch, embedder)
            if force_override:
                cur.execute(AUDIT_FORCE_SQL, [[c["chunk_id"] for c in batch]])
            cur.executemany(upsert, rows)
            total += len(rows)
        cur.execute(SYNC_DOCUMENTS_SQL)
        cur.execute(AUDIT_RETIRE_SQL, in_file)
        cur.execute(RETIRE_SQL, in_file)
        cur.execute(KEEP_INACTIVE_SQL)
    if commit:
        conn.commit()
    return total


def console_docs(conn) -> set[str]:
    return {r[0] for r in conn.execute(CONSOLE_DOCS_SQL).fetchall()}


def reclaim_documents(conn, chunks: Sequence[dict]) -> list[str]:
    """--force-override: trả văn bản có trong file về lại cho chunks.jsonl quản lý. Chưa commit, người gọi commit cùng lượt nạp."""
    first = {c["doc_id"]: c for c in reversed(chunks)}
    docs = sorted(console_docs(conn) & first.keys())
    if docs:
        ids = [c["chunk_id"] for c in chunks]
        conn.execute(AUDIT_RECLAIM_SQL, [ids, docs])
        conn.execute("DELETE FROM chunks WHERE doc_id = ANY(%s) AND NOT chunk_id = ANY(%s)", [docs, ids])
        conn.execute("UPDATE chunks SET source_search_flag = NULL WHERE doc_id = ANY(%s)", [docs])
        for doc_id in docs:
            c = first[doc_id]
            conn.execute(RECLAIM_DOCUMENT_SQL, [*(c.get(k) or None for k in (
                "so_hieu", "doc_title", "chu_de", "ap_dung", "effective_date")), doc_id])
    return docs


def main() -> None:
    ap = argparse.ArgumentParser(description="Nạp chunks.jsonl vào PostgreSQL/pgvector")
    ap.add_argument("--chunks", default="dataset_processed/chunks.jsonl")
    ap.add_argument("--apply-schema", action="store_true", help="Áp các migration còn thiếu trước khi nạp")
    ap.add_argument("--force-override", action="store_true",
                    help="Ghi đè cả chunk admin đã sửa tay và văn bản nạp qua trang quản trị (bản cũ lưu vào "
                         "admin_audit_logs)")
    args = ap.parse_args()

    import psycopg
    from pgvector.psycopg import register_vector

    from .db_check import check_db, print_report
    from .embedder import BgeM3Embedder
    from .migrate import MigrationError, apply_migrations

    s = get_settings()
    try:
        chunks = list(iter_chunks(args.chunks))
        validate_chunks(chunks)
        with psycopg.connect(s.dsn) as conn:
            if args.apply_schema:
                apply_migrations(conn)
            if mismatch := column_mismatch(conn):
                sys.exit(f"Dừng, chưa nạp gì: {mismatch}")
    except (ValueError, OSError, MigrationError, psycopg.Error) as exc:
        sys.exit(f"Dừng, chưa nạp gì: {exc}")

    embedder = BgeM3Embedder(s.embedding_model, s.embedding_dim, s.embedding_batch_size)
    with psycopg.connect(s.dsn) as conn:
        register_vector(conn)
        if args.force_override:
            skipped: set[str] = set()
            reclaim_documents(conn, chunks)
        else:
            skipped = console_docs(conn)
        wanted = [c for c in chunks if c["doc_id"] not in skipped]
        n = ingest(conn, wanted, embedder, s.embedding_batch_size, args.force_override, commit=False)
        conn.execute(BUMP_INDEX_SQL)
        conn.commit()
        report = check_db(conn, {c["chunk_id"] for c in chunks})
    print(f"Đã nạp/cập nhật {n} chunk vào '{s.postgres_db}'.")
    if in_file := sorted(skipped & {c["doc_id"] for c in chunks}):
        print(f"Bỏ qua văn bản do trang quản trị quản lý (ghi đè bằng --force-override): {', '.join(in_file)}.")
    if kept := len(wanted) - n:
        print(f"Giữ nguyên {kept} chunk admin đã sửa tay (ghi đè bằng --force-override).")
    print_report(report)
    if report.errors:
        sys.exit(1)
    print("API đang chạy tự dựng lại chỉ mục BM25 trong khoảng 30 giây.")


if __name__ == "__main__":
    main()

"""Kiểm tra toàn vẹn kho chunk sau khi nạp hoặc sau khi restore. Chỉ đọc, không cần model.

Chạy:  PYTHONPATH=src uv run python -m rag.db_check [--chunks dataset_processed/chunks.jsonl]
Mã thoát 1 nếu có lỗi; cảnh báo không làm thất bại.
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Collection
from dataclasses import dataclass

from .config import get_settings
from .ingest import column_mismatch, console_docs, iter_chunks

_COUNTS_SQL = """
SELECT count(*), count(*) FILTER (WHERE tim_kiem_mac_dinh), count(*) FILTER (WHERE embedding IS NULL),
       (SELECT count(*) FROM documents), count(*) FILTER (WHERE manual_override)
FROM chunks
"""
_ORPHAN_SQL = """
SELECT DISTINCT c.doc_id FROM chunks c
WHERE NOT EXISTS (SELECT 1 FROM documents d WHERE d.doc_id = c.doc_id) ORDER BY 1
"""
_EMPTY_DOCS_SQL = """
SELECT d.doc_id FROM documents d
WHERE NOT EXISTS (SELECT 1 FROM chunks c WHERE c.doc_id = d.doc_id) ORDER BY 1
"""
_EXPOSED_SQL = """
SELECT count(*) FROM chunks c JOIN documents d ON d.doc_id = c.doc_id
WHERE c.tim_kiem_mac_dinh AND NOT d.is_active
"""


@dataclass(frozen=True)
class CheckReport:
    chunks: int
    searchable: int
    null_embeddings: int
    documents: int
    orphan_doc_ids: tuple[str, ...] = ()   # có trong chunks, thiếu trong documents
    empty_doc_ids: tuple[str, ...] = ()    # có trong documents, không có chunk nào
    exposed_chunks: int = 0                # chunk vẫn tìm được dù văn bản đã tắt
    missing_chunk_ids: tuple[str, ...] = ()  # có trong file, thiếu trong DB
    stale_chunk_ids: tuple[str, ...] = ()    # có trong DB, không còn trong file
    manual_overrides: int = 0              # chunk admin đã sửa tay, rag.ingest không ghi đè

    @property
    def errors(self) -> list[str]:
        out = []
        if self.chunks == 0:
            out.append("bảng chunks trống")
        if self.null_embeddings:
            out.append(f"{self.null_embeddings} chunk có embedding NULL")
        if self.orphan_doc_ids:
            out.append(f"doc_id thiếu trong documents: {', '.join(self.orphan_doc_ids)}")
        if self.exposed_chunks:
            out.append(f"{self.exposed_chunks} chunk của văn bản đã tắt vẫn có tim_kiem_mac_dinh = TRUE")
        if self.missing_chunk_ids:
            out.append(f"{len(self.missing_chunk_ids)} chunk trong file chưa có trong DB, vd {self.missing_chunk_ids[0]}")
        return out

    @property
    def warnings(self) -> list[str]:
        out = []
        if self.empty_doc_ids:
            out.append(f"văn bản không có chunk nào: {', '.join(self.empty_doc_ids)}")
        if self.stale_chunk_ids:
            out.append(f"{len(self.stale_chunk_ids)} chunk trong DB không còn trong file, vd {self.stale_chunk_ids[0]}")
        return out


def check_db(conn, expected_ids: Collection[str] | None = None) -> CheckReport:
    """Đếm và đối chiếu; `expected_ids` là chunk_id trong file nguồn (bỏ qua phần so với file nếu None)."""
    chunks, searchable, null_embeddings, documents, manual = conn.execute(_COUNTS_SQL).fetchone()
    missing: tuple[str, ...] = ()
    stale: tuple[str, ...] = ()
    if expected_ids is not None:
        console = console_docs(conn)  # nguồn của các văn bản này là trang quản trị, không phải file

        def from_file(ids) -> set[str]:
            return {i for i in ids if i.partition("#")[0] not in console}
        in_db = from_file(r[0] for r in conn.execute("SELECT chunk_id FROM chunks").fetchall())
        expected = from_file(expected_ids)
        missing, stale = tuple(sorted(expected - in_db)), tuple(sorted(in_db - expected))
    return CheckReport(
        chunks=chunks, searchable=searchable, null_embeddings=null_embeddings, documents=documents,
        orphan_doc_ids=tuple(r[0] for r in conn.execute(_ORPHAN_SQL).fetchall()),
        empty_doc_ids=tuple(r[0] for r in conn.execute(_EMPTY_DOCS_SQL).fetchall()),
        exposed_chunks=conn.execute(_EXPOSED_SQL).fetchone()[0],
        missing_chunk_ids=missing, stale_chunk_ids=stale, manual_overrides=manual,
    )


def print_report(report: CheckReport) -> None:
    print(f"chunks={report.chunks} (tìm kiếm mặc định {report.searchable}), documents={report.documents}, "
          f"embedding NULL={report.null_embeddings}, sửa tay={report.manual_overrides}")
    for w in report.warnings:
        print(f"CẢNH BÁO: {w}")
    for e in report.errors:
        print(f"LỖI: {e}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Kiểm tra toàn vẹn chunks/documents (chỉ đọc)")
    ap.add_argument("--chunks", help="Đối chiếu thêm với file chunks.jsonl này")
    args = ap.parse_args()

    import psycopg

    from .migrate import MigrationError, applied_versions, load_migrations, pending_migrations

    s = get_settings()
    expected = {c["chunk_id"] for c in iter_chunks(args.chunks)} if args.chunks else None
    try:
        with psycopg.connect(s.dsn) as conn:
            conn.read_only = True
            if pending := pending_migrations(load_migrations(), applied_versions(conn)):
                sys.exit(f"LỖI: '{s.postgres_db}' chưa áp migration {', '.join(m.name for m in pending)}")
            mismatch = column_mismatch(conn)
            report = check_db(conn, expected)
    except (MigrationError, psycopg.Error) as exc:
        sys.exit(f"Không kiểm tra được '{s.postgres_db}': {exc}")
    print_report(report)
    if mismatch:
        print(f"LỖI: {mismatch}")
    if report.errors or mismatch:
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()

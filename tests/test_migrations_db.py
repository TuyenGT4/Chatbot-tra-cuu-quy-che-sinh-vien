"""Integration test cho migration, ràng buộc và ingest (marker `db`).

Mỗi test chạy trên một database TẠM tự tạo rồi tự xóa trên cùng server; không đọc hay ghi DB của ứng dụng.
Vector và nội dung đều là [MOCK].
"""
import os
import sys
import uuid

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from rag.config import get_settings  # noqa: E402
from rag.db_check import check_db  # noqa: E402
from rag.ingest import COLUMNS, INSERT_SQL, KEEP_MANUAL, chunk_to_row, column_mismatch, ingest  # noqa: E402
from rag.migrate import MIGRATIONS_DIR, applied_versions, apply_migrations, load_migrations  # noqa: E402


def _db_available() -> bool:
    import psycopg

    try:
        with psycopg.connect(get_settings().dsn, connect_timeout=2):
            return True
    except Exception:
        return False


pytestmark = [pytest.mark.db, pytest.mark.skipif(not _db_available(), reason="PostgreSQL không chạy")]


@pytest.fixture
def conn():
    import psycopg
    from psycopg import sql
    from psycopg.conninfo import make_conninfo

    name = f"rag_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(get_settings().dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            with psycopg.connect(make_conninfo(get_settings().dsn, dbname=name)) as c:
                yield c
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


@pytest.fixture
def migrated(conn):
    from pgvector.psycopg import register_vector

    apply_migrations(conn)
    register_vector(conn)
    conn.commit()
    return conn


class FakeEmbedder:
    dim = 1024

    def encode(self, texts):
        return [[1.0] + [0.0] * (self.dim - 1) for _ in texts]


def mock_chunk(cid="mock_a#1", **over):
    return {"chunk_id": cid, "doc_id": cid.split("#")[0], "citation": "[MOCK]", "text": "[MOCK] nội dung",
            "n_chars": 15, "n_tokens": 5, "page_start": 1, "page_end": 2, "tim_kiem_mac_dinh": True, **over}


def test_migrations_apply_once_and_record_checksums(conn):
    names = [m.name for m in load_migrations()]
    assert apply_migrations(conn) == names
    assert apply_migrations(conn) == []
    assert applied_versions(conn) == {m.version: m.checksum for m in load_migrations()}


def test_failed_migration_rolls_back_everything(conn, tmp_path):
    import psycopg

    (tmp_path / "0001_ok.sql").write_text("CREATE TABLE mock_ok (id int);")
    (tmp_path / "0002_bad.sql").write_text("SELECT khong_ton_tai();")
    with pytest.raises(psycopg.Error):
        apply_migrations(conn, tmp_path)
    assert conn.execute("SELECT to_regclass('mock_ok'), to_regclass('schema_migrations')").fetchone() == (None, None)


def test_upgrade_from_pre_migration_database_keeps_data(conn):
    """DB cũ: có bảng và chunk, chưa có schema_migrations, documents còn thiếu dòng."""
    from pgvector.psycopg import register_vector

    conn.execute((MIGRATIONS_DIR / "0001_baseline.sql").read_text(encoding="utf-8"))
    register_vector(conn)
    # Bảng cũ chưa có cột manual_override nên bỏ điều kiện của ingest hiện tại
    conn.execute(INSERT_SQL.removesuffix(KEEP_MANUAL), chunk_to_row(mock_chunk(), FakeEmbedder().encode(["x"])[0]))
    conn.commit()
    row_sql = f"SELECT {', '.join(COLUMNS)}, updated_at FROM chunks"
    before = conn.execute(row_sql).fetchall()
    conn.commit()

    apply_migrations(conn)

    after = conn.execute(row_sql).fetchall()
    assert [[str(v) for v in row] for row in after] == [[str(v) for v in row] for row in before]
    assert conn.execute("SELECT manual_override, manual_search_flag FROM chunks").fetchall() == [(False, None)]
    assert conn.execute("SELECT doc_id, is_active FROM documents").fetchall() == [("mock_a", True)]


def test_columns_match_migrated_table(migrated):
    assert column_mismatch(migrated) is None
    migrated.execute("ALTER TABLE chunks ADD COLUMN mock_moi TEXT")
    assert "mock_moi" in column_mismatch(migrated)


@pytest.mark.parametrize("over, constraint", [
    ({"n_chars": -1}, "chunks_n_chars_nonneg"),
    ({"n_tokens": -1}, "chunks_n_tokens_nonneg"),
    ({"ocr_fixes": -1}, "chunks_ocr_fixes_nonneg"),
    ({"page_start": 3, "page_end": 2}, "chunks_page_range"),
])
def test_check_constraints_reject_bad_values(migrated, over, constraint):
    import psycopg

    with pytest.raises(psycopg.errors.CheckViolation) as exc:
        ingest(migrated, [mock_chunk(**over)], FakeEmbedder())
    assert exc.value.diag.constraint_name == constraint


def test_check_constraints_allow_nulls(migrated):
    chunk = mock_chunk(n_chars=None, n_tokens=None, page_start=None)
    assert ingest(migrated, [chunk], FakeEmbedder()) == 1


def test_foreign_key_rejects_chunk_without_document_at_commit(migrated):
    import psycopg

    migrated.execute(INSERT_SQL, chunk_to_row(mock_chunk(), FakeEmbedder().encode(["x"])[0]))
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        migrated.commit()


def test_ingest_syncs_documents_and_keeps_admin_choice(migrated):
    chunks = [mock_chunk("mock_a#1"), mock_chunk("mock_b#1"), mock_chunk("mock_b#2", tim_kiem_mac_dinh=False)]
    ids = {c["chunk_id"] for c in chunks}
    ingest(migrated, chunks, FakeEmbedder(), batch_size=2)
    first = check_db(migrated, ids)
    assert (first.chunks, first.searchable, first.documents, first.errors, first.warnings) == (3, 2, 2, [], [])

    # Admin tắt mock_a rồi nạp lại: văn bản vẫn bị ẩn
    migrated.execute("UPDATE documents SET is_active = FALSE WHERE doc_id = 'mock_a'")
    ingest(migrated, chunks, FakeEmbedder())
    again = check_db(migrated, ids)
    assert again.errors == [] and again.searchable == 1


def test_check_db_reports_exposed_missing_and_stale(migrated):
    ingest(migrated, [mock_chunk()], FakeEmbedder())
    migrated.execute("UPDATE documents SET is_active = FALSE")
    migrated.execute("INSERT INTO documents (doc_id) VALUES ('mock_rong')")
    report = check_db(migrated, {"mock_a#khac"})
    assert report.exposed_chunks == 1 and report.empty_doc_ids == ("mock_rong",)
    assert report.missing_chunk_ids == ("mock_a#khac",) and report.stale_chunk_ids == ("mock_a#1",)


def test_partial_indexes_cover_every_filter_column(migrated):
    defs = " ".join(r[0] for r in migrated.execute(
        "SELECT indexdef FROM pg_indexes WHERE tablename = 'chunks' AND indexdef LIKE '%WHERE tim_kiem_mac_dinh'"))
    assert all(f"({col})" in defs for col in ("doc_id", "chu_de", "ap_dung"))

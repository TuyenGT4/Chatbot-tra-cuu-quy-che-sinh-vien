"""Unit test cho src/rag/ingest.py (nạp chunk -> pgvector). Dùng embedder/cursor giả, không cần DB/model.

Chỉ dùng chunk giả lập [MOCK], không chứa nội dung quy chế thật (RULES.md §1).
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from rag.ingest import (  # noqa: E402
    AUDIT_FORCE_SQL,
    AUDIT_RETIRE_SQL,
    COLUMNS,
    FORCE_INSERT_SQL,
    INSERT_SQL,
    KEEP_INACTIVE_SQL,
    MANUAL_IDS_SQL,
    RETIRE_SQL,
    SYNC_DOCUMENTS_SQL,
    build_records,
    chunk_to_row,
    ingest,
)


def mock_chunk(cid="1835_2024_quy_che_dao_tao#vb-d1", **over):
    base = {
        "chunk_id": cid,
        "doc_id": "1835_2024_quy_che_dao_tao",
        "so_hieu": "[MOCK]/QĐ",
        "doc_title": "[MOCK] văn bản",
        "nam": 2024,
        "chu_de": "dao_tao",
        "doi_tuong": "sinh_vien",
        "hieu_luc": "con_hieu_luc",
        "bi_sua_doi_boi": None,
        "ngay_ban_hanh": "2024-10-22",
        "effective_date": None,
        "phan": "van_ban_kem_theo",
        "chuong": "I",
        "muc": None,
        "article": "Điều 1",
        "article_title": "[MOCK]",
        "khoan": None,
        "part_label": None,
        "page": "3",
        "page_start": 3,
        "page_end": 3,
        "citation": "[[MOCK]/QĐ - Điều 1]",
        "text": "[MOCK] nội dung điều 1.",
        "n_chars": 22,
        "n_tokens": 10,
        "char_start": 0,
        "char_end": 22,
        "loai_noi_dung": "noi_dung",
        "tim_kiem_mac_dinh": True,
        "ocr_corrected": False,
        "ocr_noisy_table": False,
        "ocr_fixes": 0,
    }
    base.update(over)
    return base


class FakeEmbedder:
    dim = 1024

    def __init__(self):
        self.calls = []

    def encode(self, texts):
        self.calls.append(list(texts))
        return [[0.01 * (i + 1)] * self.dim for i in range(len(texts))]


class FakeCursor:
    def __init__(self, manual=()):
        self.rows = []
        self.executed = []
        self.manual = manual

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def executemany(self, sql, rows):
        self.sql = sql
        self.rows.extend(rows)

    def execute(self, sql, params=None):
        self.executed.append(sql)

    def fetchall(self):
        return [(cid,) for cid in self.manual]


class FakeConn:
    def __init__(self, manual=()):
        self.cur = FakeCursor(manual)
        self.committed = 0

    def cursor(self):
        return self.cur

    def commit(self):
        self.committed += 1


def test_insert_sql_has_one_placeholder_per_column_and_upsert():
    assert INSERT_SQL.count("%s") == len(COLUMNS)
    assert "ON CONFLICT (chunk_id) DO UPDATE" in INSERT_SQL
    assert "embedding" in COLUMNS and COLUMNS[-1] == "embedding"


def test_chunk_to_row_maps_text_to_content_and_matches_column_order():
    vec = [0.5] * 1024
    row = chunk_to_row(mock_chunk(), vec)
    assert len(row) == len(COLUMNS)
    col = dict(zip(COLUMNS, row))
    assert col["content"] == "[MOCK] nội dung điều 1."   # 'text' -> 'content'
    assert col["chunk_id"] == "1835_2024_quy_che_dao_tao#vb-d1"
    assert col["embedding"] == vec
    assert col["tim_kiem_mac_dinh"] is True


def test_chunk_to_row_empty_dates_become_none_and_flags_bool():
    row = chunk_to_row(mock_chunk(ngay_ban_hanh="", effective_date=None, ocr_noisy_table=1), [0.0] * 1024)
    col = dict(zip(COLUMNS, row))
    assert col["ngay_ban_hanh"] is None
    assert col["effective_date"] is None
    assert col["ocr_noisy_table"] is True
    assert col["ocr_fixes"] == 0


def test_build_records_calls_embedder_once_with_all_texts():
    emb = FakeEmbedder()
    chunks = [mock_chunk(cid=f"d#{i}", text=f"[MOCK] câu {i}.") for i in range(3)]
    rows = build_records(chunks, emb)
    assert len(rows) == 3
    assert emb.calls == [["[MOCK] câu 0.", "[MOCK] câu 1.", "[MOCK] câu 2."]]


def test_build_records_raises_on_length_mismatch():
    class Bad(FakeEmbedder):
        def encode(self, texts):
            return [[0.0] * self.dim]  # thiếu vector

    with pytest.raises(ValueError):
        build_records([mock_chunk(cid="a"), mock_chunk(cid="b")], Bad())


def test_ingest_upserts_all_rows_in_batches_and_commits():
    conn = FakeConn()
    chunks = [mock_chunk(cid=f"d#{i}") for i in range(5)]
    n = ingest(conn, iter(chunks), FakeEmbedder(), batch_size=2)
    assert n == 5
    assert len(conn.cur.rows) == 5
    assert conn.committed == 1
    assert conn.cur.executed == [MANUAL_IDS_SQL, SYNC_DOCUMENTS_SQL, AUDIT_RETIRE_SQL, RETIRE_SQL, KEEP_INACTIVE_SQL]


def test_ingest_skips_manual_chunks_without_embedding_them():
    conn, emb = FakeConn(manual=["d#1"]), FakeEmbedder()
    n = ingest(conn, [mock_chunk(cid=f"d#{i}", text=f"[MOCK] câu {i}.") for i in range(3)], emb)
    assert n == 2 and [r[0] for r in conn.cur.rows] == ["d#0", "d#2"]
    assert emb.calls == [["[MOCK] câu 0.", "[MOCK] câu 2."]]
    assert conn.cur.sql == INSERT_SQL and "WHERE NOT chunks.manual_override" in INSERT_SQL


def test_force_override_writes_every_chunk_and_audits_first():
    conn = FakeConn(manual=["d#1"])
    assert ingest(conn, [mock_chunk(cid=f"d#{i}") for i in range(3)], FakeEmbedder(), force_override=True) == 3
    assert conn.cur.sql == FORCE_INSERT_SQL and "manual_override = FALSE" in FORCE_INSERT_SQL
    assert conn.cur.executed[0] == AUDIT_FORCE_SQL

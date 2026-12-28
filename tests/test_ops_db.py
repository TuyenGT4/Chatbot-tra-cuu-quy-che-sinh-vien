"""Integration test cho migration 0005, thống kê/nhật ký và playground trên database TẠM (marker `db`).

Dùng fixture của test_migrations_db: không đọc hay ghi DB của ứng dụng. Dữ liệu là [MOCK].
"""
import os
import sys
from contextlib import contextmanager
from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.dirname(__file__))

from test_migrations_db import (  # noqa: E402,F401  (fixture `conn`, `migrated` dùng chung)
    FakeEmbedder,
    conn,
    migrated,
    mock_chunk,
    pytestmark,
)

from rag.api.admin_service import set_document_active  # noqa: E402
from rag.api.audit import Actor  # noqa: E402
from rag.api.playground import Playground  # noqa: E402
from rag.api.repository import PgChatRepository  # noqa: E402
from rag.api.repository_admin import PgAdminRepository  # noqa: E402
from rag.api.repository_ops import LogFilter, PgOpsRepository  # noqa: E402
from rag.ingest import ingest  # noqa: E402
from rag.retrieval.retriever import HybridRetriever  # noqa: E402

PRIMARY = "fake:chinh"


@pytest.fixture
def pool(migrated):
    chunks = [mock_chunk("mock_a#1", text="[MOCK] alpha beta"), mock_chunk("mock_b#1", text="[MOCK] gamma"),
              mock_chunk("mock_b#2", text="[MOCK] alpha an", tim_kiem_mac_dinh=False, ocr_noisy_table=True)]
    ingest(migrated, chunks, FakeEmbedder())
    migrated.commit()

    @contextmanager
    def connection():
        with migrated.transaction():
            yield migrated
    return SimpleNamespace(connection=connection)


def _trace(primary=PRIMARY):
    return {"threshold": 0.5, "rewrite_reason": "ok", "primary_provider": primary, "chunks": [
        {"chunk_id": "mock_a#1", "dense_score": 0.7, "dense_rank": 1, "dense_backfilled": False,
         "bm25_score": None, "bm25_rank": None, "rrf_score": 0.01}]}


@pytest.fixture
def turns(pool):
    """Bốn lượt trong hai phiên + một câu hỏi không có câu trả lời. Trả dict tên -> id tin nhắn assistant."""
    chat = PgChatRepository(pool)
    s1, s2 = chat.create_session().id, chat.create_session().id

    def turn(session, question, status, standalone=None, **extra):
        chat.add_message(session, "user", question, standalone_question=standalone)
        return chat.add_message(session, "assistant", f"[MOCK] đáp {question}", status=status, **extra)

    def src(cid, noisy=False):
        return [{"chunk_id": cid, "citation": "[MOCK]", "ocr_noisy_table": noisy}]
    ids = {
        "ok": turn(s1, "[MOCK] học bổng 50%", "answered", sources=src("mock_a#1"), warnings=[], top_score=0.55,
                   provider=PRIMARY, retrieval_trace=_trace(),
                   timings_ms={"rewrite": 0.0, "retrieve": 10, "ttft": 100, "wall": 200}),
        "noisy": turn(s1, "[MOCK] còn cái đó", "answered", "[MOCK] câu độc lập", sources=src("mock_b#2", True),
                      warnings=["[MOCK] nhiễu"], top_score=0.70, provider="fake:phu",
                      timings_ms={"rewrite": 50, "retrieve": 30, "ttft": 300, "wall": 400}),
        "refused": turn(s2, "[MOCK] ngoài phạm vi", "refused_threshold", sources=[], warnings=[], top_score=0.45,
                        timings_ms={"rewrite": 0.0, "retrieve": 20, "wall": 20}),
        "error": turn(s2, "[MOCK] lỗi", "error", top_score=0.50, timings_ms={"rewrite": 0, "retrieve": 40, "wall": 9999}),
    }
    chat.add_message(s2, "user", "[MOCK] không ai trả lời")
    return ids


def test_migration_0005_adds_nullable_column_and_partial_index(migrated):
    col = migrated.execute("SELECT data_type, is_nullable FROM information_schema.columns "
                           "WHERE table_name = 'chat_messages' AND column_name = 'retrieval_trace'").fetchone()
    assert col == ("jsonb", "YES")
    index = migrated.execute("SELECT indexdef FROM pg_indexes "
                             "WHERE indexname = 'chat_messages_assistant_created_idx'").fetchone()[0]
    assert "(created_at)" in index and "assistant" in index


def test_overview_counts(pool, turns):
    o = PgOpsRepository(pool).overview(None, PRIMARY)
    assert o.totals == {"turns": 4, "sessions": 2, "unanswered_questions": 1}
    assert o.status_counts == {"answered": 2, "refused_threshold": 1, "error": 1}
    assert o.warnings == {"ocr_noisy_table": 1, "unverified": 0}
    assert [(p["provider"], p["is_fallback"]) for p in o.providers] == [(PRIMARY, False), ("fake:phu", True)]
    assert list(o.score_counts) == [0, 1, 1, 1, 1] and o.no_score == 0  # 0,50 và 0,55 thuộc khoảng bên phải
    assert o.latency["rewrite"] == {"n": 1, "p50": 50, "p95": 50}  # bỏ các lượt không viết lại
    assert o.latency["wall"]["n"] == 3 and o.latency["wall"]["p50"] == 200  # bỏ lượt lỗi
    assert {d["doc_id"]: d["turns"] for d in o.top_documents} == {"mock_a": 1, "mock_b": 1}
    assert o.system == {"active_documents_count": 2, "total_documents_count": 2, "active_chunks_count": 2,
                        "total_chunks_count": 3}
    empty = PgOpsRepository(pool).overview(datetime(2999, 1, 1, tzinfo=UTC), PRIMARY)
    assert empty.totals["turns"] == 0 and empty.latency["wall"]["p50"] is None


@pytest.mark.parametrize("flt,expected", [
    (LogFilter(), ["error", "refused", "noisy", "ok"]),
    (LogFilter(limit=1, offset=1), ["refused"]),
    (LogFilter(statuses=("answered", "error")), ["error", "noisy", "ok"]),
    (LogFilter(provider="fake:phu"), ["noisy"]),
    (LogFilter(has_warning="ocr_noisy_table"), ["noisy"]),
    (LogFilter(has_warning="unverified"), []),
    (LogFilter(has_warning="any"), ["noisy"]),
    (LogFilter(min_score=0.45, max_score=0.55), ["error", "refused", "ok"]),
    (LogFilter(search="HỌC bổng"), ["ok"]),
    (LogFilter(search="câu độc lập"), ["noisy"]),
    (LogFilter(search="50%"), ["ok"]),
    (LogFilter(search="0_"), []),
    (LogFilter(date_from=date(2000, 1, 1), date_to=date(2000, 1, 2)), []),
    (LogFilter(date_from=date(2000, 1, 1)), ["error", "refused", "noisy", "ok"]),
])
def test_log_filters(pool, turns, flt, expected):
    page = PgOpsRepository(pool).search_logs(flt, PRIMARY)
    names = {v: k for k, v in turns.items()}
    assert [names[r.id] for r in page.rows] == expected
    assert page.total == (4 if flt.offset else len(expected))


def test_log_dates_follow_vietnam_time(migrated, pool, turns):
    # 18:30 UTC ngày 1 = 01:30 ngày 2 ở Việt Nam
    migrated.execute("UPDATE chat_messages SET created_at = '2026-03-01 18:30+00' WHERE id = %s", [turns["ok"]])
    repo = PgOpsRepository(pool)
    day = lambda d: [r.id for r in repo.search_logs(LogFilter(date_from=d, date_to=d), PRIMARY).rows]  # noqa: E731
    assert day(date(2026, 3, 2)) == [turns["ok"]] and day(date(2026, 3, 1)) == []


def test_log_row_and_trace_detail(pool, turns):
    repo = PgOpsRepository(pool)
    row = repo.search_logs(LogFilter(provider="fake:phu"), PRIMARY).rows[0]
    assert row.rewritten and row.is_fallback and row.wall_ms == 400 and row.warning_codes == ("ocr_noisy_table",)

    recorded = repo.trace(turns["ok"], "fake:da-doi-model", 3)
    assert recorded.message["is_fallback"] is False  # so với provider chính lúc đó, không phải hiện tại
    assert recorded.chunks[0]["text"] == "[MOCK] alpha beta" and recorded.chunks[0]["cited"] is True
    assert list(recorded.history) == []

    legacy = repo.trace(turns["noisy"], PRIMARY, 3)
    assert legacy.message["standalone_question"] == "[MOCK] câu độc lập"
    assert legacy.chunks[0]["dense_score"] is None and legacy.chunks[0]["ocr_noisy_table"] is True
    assert [h["question"] for h in legacy.history] == ["[MOCK] học bổng 50%"]
    assert repo.trace(10**9, PRIMARY, 3) is None


def test_playground_finds_hidden_chunks_only_when_asked(pool):
    retriever = HybridRetriever(pool, FakeEmbedder())
    pg = Playground(retriever)
    normal = pg.retrieve("alpha", 5, False, None)
    assert {c.chunk_id for c in normal.chunks} == {"mock_a#1", "mock_b#1"}
    everything = pg.retrieve("alpha", 5, True, None)
    assert {c.chunk_id for c in everything.chunks} == {"mock_a#1", "mock_b#1", "mock_b#2"}
    only_b = pg.retrieve("alpha", 5, True, "mock_b")
    assert {c.chunk_id for c in only_b.chunks} == {"mock_b#1", "mock_b#2"}
    assert only_b.extras["mock_b#2"] == (None, True)
    assert len(retriever.bm25_index) == 2  # chỉ mục của chat không bị đụng tới


def test_failed_bm25_rebuild_leaves_database_unchanged(migrated, pool, tmp_path):
    path = tmp_path / "chunks.jsonl"
    path.write_text('{"chunk_id": "mock_b#1", "doc_id": "mock_b", "citation": "[MOCK]", "text": "[MOCK]", '
                    '"tim_kiem_mac_dinh": true}\n{"chunk_id": "mock_b#2", "doc_id": "mock_b", "citation": "[MOCK]", '
                    '"text": "[MOCK]", "tim_kiem_mac_dinh": false}\n', encoding="utf-8")
    repo = PgAdminRepository(pool)
    with pytest.raises(ZeroDivisionError):
        set_document_active(repo, lambda conn: 1 / 0, path, "mock_b", False, Actor("admin"))
    with repo.transaction() as tx:
        assert tx.search_flags() == {"mock_a#1": True, "mock_b#1": True, "mock_b#2": False}
        assert tx.inactive_doc_ids() == set()
    assert migrated.execute("SELECT count(*) FROM admin_audit_logs").fetchone() == (0,)
    noisy = {d.doc_id: d.n_noisy for d in repo.list_documents()}
    assert noisy == {"mock_a": 0, "mock_b": 1}

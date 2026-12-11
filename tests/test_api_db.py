"""Integration test GĐ4 trên PostgreSQL thật (marker `db`, tự skip nếu không kết nối được).

Kiểm tra PgChatRepository và schema (chạy lặp được, không đụng bảng `chunks`). Mọi dữ liệu tạo ra là [MOCK]
và bị xóa cuối test (xóa phiên kéo theo tin nhắn nhờ ON DELETE CASCADE).
"""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from rag import db  # noqa: E402
from rag.api.repository import PgChatRepository, pair_turns  # noqa: E402


def _db_available() -> bool:
    import psycopg

    from rag.config import get_settings

    try:
        with psycopg.connect(get_settings().dsn, connect_timeout=2):
            return True
    except Exception:
        return False


pytestmark = [pytest.mark.db, pytest.mark.skipif(not _db_available(), reason="PostgreSQL không chạy")]

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


@pytest.fixture(scope="module")
def pool():
    p = db.get_pool()
    yield p
    db.close_pool()


@pytest.fixture
def repo(pool):
    return PgChatRepository(pool)


@pytest.fixture
def session(repo, pool):
    rec = repo.create_session()
    yield rec
    with pool.connection() as conn:
        conn.execute("DELETE FROM chat_sessions WHERE id = %s", [rec.id])


def test_schema_can_be_applied_twice_without_touching_chunks(pool):
    sql = SCHEMA.read_text(encoding="utf-8")
    with pool.connection() as conn:
        before = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
        conn.execute(sql)
        conn.execute(sql)
        after = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
        tables = {r[0] for r in conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'").fetchall()}
    assert before == after
    assert {"chunks", "documents", "chat_sessions", "chat_messages", "admin_users"} <= tables


def test_session_roundtrip_and_unknown_session(repo, session):
    assert repo.get_session(session.id).id == session.id
    assert repo.get_session("00000000-0000-4000-8000-000000000000") is None


def test_messages_roundtrip_with_json_and_order(repo, session):
    repo.add_message(session.id, "user", "[MOCK] câu 1", standalone_question="[MOCK] độc lập")
    sources = [{"chunk_id": "mock#1", "citation": "[901/QĐ-MOCK - Điều 1]", "page": "1"}]
    mid = repo.add_message(session.id, "assistant", "[MOCK] đáp 1", status="answered", sources=sources,
                           warnings=["[MOCK] cảnh báo"], top_score=0.71, provider="fake:a",
                           timings_ms={"total": 12.5})
    repo.add_message(session.id, "user", "[MOCK] câu 2")
    msgs = repo.session_messages(session.id)
    assert [m.role for m in msgs] == ["user", "assistant", "user"]
    assert msgs[1].id == mid and msgs[1].status == "answered"
    assert msgs[1].sources == sources and msgs[1].warnings == ["[MOCK] cảnh báo"]
    assert [m.content for m in repo.recent_messages(session.id, 2)] == ["[MOCK] đáp 1", "[MOCK] câu 2"]
    assert [(t.question, t.answer) for t in pair_turns(msgs, 3)] == [("[MOCK] câu 1", "[MOCK] đáp 1")]


def test_count_messages_counts_only_the_given_session(repo, session):
    other = repo.create_session()
    repo.add_message(session.id, "user", "[MOCK] a")
    repo.add_message(session.id, "assistant", "[MOCK] b")
    repo.add_message(other.id, "user", "[MOCK] c")
    assert repo.count_messages(session.id) == 2 and repo.count_messages(other.id) == 1


def test_add_message_updates_last_active_and_cascade_delete(repo, pool, session):
    with pool.connection() as conn:
        before = conn.execute("SELECT last_active_at FROM chat_sessions WHERE id = %s", [session.id]).fetchone()[0]
    repo.add_message(session.id, "user", "[MOCK] q")
    with pool.connection() as conn:
        after = conn.execute("SELECT last_active_at FROM chat_sessions WHERE id = %s", [session.id]).fetchone()[0]
        assert after >= before
        conn.execute("DELETE FROM chat_sessions WHERE id = %s", [session.id])
        left = conn.execute("SELECT count(*) FROM chat_messages WHERE session_id = %s", [session.id]).fetchone()[0]
    assert left == 0


def test_invalid_role_rejected_by_check_constraint(repo, session):
    import psycopg

    with pytest.raises(psycopg.errors.CheckViolation):
        repo.add_message(session.id, "system", "[MOCK] x")


def test_list_documents_only_active_documents_with_searchable_chunks(repo, pool):
    docs = repo.list_documents()
    assert docs and all(d.n_chunks > 0 for d in docs)
    with pool.connection() as conn:
        searchable = {r[0] for r in conn.execute(
            "SELECT DISTINCT doc_id FROM chunks WHERE tim_kiem_mac_dinh").fetchall()}
    assert {d.doc_id for d in docs} <= searchable

"""Integration test Phase 2 trên database TẠM (marker `db`): migration 0006, sửa chunk qua API, audit, dọn phiên.

Dùng fixture của test_migrations_db: không đọc hay ghi DB của ứng dụng. Dữ liệu là [MOCK].
"""
import json
import os
import sys
import threading
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import make_services  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from test_admin import PASSWORD_HASH, TEST_SECRET, auth_headers  # noqa: E402
from test_migrations_db import (  # noqa: E402,F401  (fixture `conn`, `migrated` dùng chung)
    FakeEmbedder,
    conn,
    migrated,
    mock_chunk,
    pytestmark,
)

from rag.api.main import create_app  # noqa: E402
from rag.api.rate_limit import limiter  # noqa: E402
from rag.api.reembed import Reembedder  # noqa: E402
from rag.api.repository import PgChatRepository  # noqa: E402
from rag.api.repository_admin import PgAdminRepository  # noqa: E402
from rag.api.repository_chunks import PgChunkRepository  # noqa: E402
from rag.api.repository_governance import PgGovernanceRepository  # noqa: E402
from rag.api.services import SyncedIndex  # noqa: E402
from rag.config import get_settings  # noqa: E402
from rag.db_check import check_db  # noqa: E402
from rag.ingest import ingest  # noqa: E402
from rag.retrieval.bm25_search import load_bm25_index  # noqa: E402

HEAD = "[MOCK] tiêu đề"
A1, B1, B2 = "mock_a#1", "mock_b#1", "mock_b#2"


def chunk(cid, body, **over):
    return mock_chunk(cid, text=f"{HEAD}\n{body}", n_chars=len(body), hieu_luc="con_hieu_luc",
                      loai_noi_dung="noi_dung", **over)


CHUNKS = [chunk(A1, "[MOCK] alpha beta"), chunk(B1, "[MOCK] gamma"),
          chunk(B2, "[MOCK] delta", tim_kiem_mac_dinh=False, ocr_noisy_table=True)]


class TokenEmbedder(FakeEmbedder):
    def __init__(self):
        self.gate = None

    def count_tokens(self, text):
        if self.gate:
            self.gate.wait(5)
        return len(text.split())

    def encode(self, texts):
        return [[0.0, 1.0] + [0.0] * (self.dim - 2) for _ in texts]


@pytest.fixture
def api(migrated, tmp_path, monkeypatch):  # noqa: F811
    ingest(migrated, CHUNKS, FakeEmbedder())
    path = tmp_path / "chunks.jsonl"
    path.write_text("\n".join(json.dumps(c) for c in CHUNKS), encoding="utf-8")

    @contextmanager
    def connection():
        with migrated.transaction():
            yield migrated
    pool = SimpleNamespace(connection=connection)
    monkeypatch.setenv("JWT_SECRET", TEST_SECRET)
    monkeypatch.setenv("CHUNKS_PATH", str(path))
    get_settings.cache_clear()
    limiter.reset()
    svc, *_ = make_services()
    svc.admin = PgAdminRepository(pool)
    svc.admin.create_user("admin", PASSWORD_HASH, "super_admin")
    svc.chunks, svc.governance = PgChunkRepository(pool), PgGovernanceRepository(pool)
    embedder = TokenEmbedder()
    svc.reembedder = Reembedder(embedder, timeout_s=5, max_tokens=12)
    installed = []
    index = SyncedIndex(load_bm25_index, installed.append)
    svc.prepare_index = index.prepare
    with TestClient(create_app(svc)) as client:
        headers = auth_headers(client)

        def call(method, path, **json_body):
            return client.request(method, f"/api/admin/{path}", headers=headers, json=json_body or None)

        def patch(cid, **body):
            url = f"chunks/{cid.replace('#', '%23')}"
            if "updated_at" not in body:
                body["updated_at"] = call("GET", url).json()["updated_at"]
            return call("PATCH", url, **body)
        yield SimpleNamespace(call=call, patch=patch, db=migrated, svc=svc, embedder=embedder, installed=installed,
                              pool=pool)
    get_settings.cache_clear()
    limiter.reset()


def state(db, cid):
    return db.execute("SELECT content, tim_kiem_mac_dinh, manual_override, manual_search_flag, updated_by, n_tokens, "
                      "n_chars, embedding::text FROM chunks WHERE chunk_id = %s", [cid]).fetchone()


def audits(db):
    return db.execute("SELECT admin_username, action, target_id, before_json, after_json FROM admin_audit_logs "
                      "ORDER BY id").fetchall()


# ---------------- migration 0006 ----------------

def test_audit_log_is_append_only(api):
    import psycopg

    api.patch(A1, ocr_noisy_table=True)
    for sql in ("UPDATE admin_audit_logs SET action = 'x'", "DELETE FROM admin_audit_logs",
                "TRUNCATE admin_audit_logs"):
        with pytest.raises(psycopg.errors.RaiseException), api.db.transaction():
            api.db.execute(sql)
    assert len(audits(api.db)) == 1


def test_manual_columns_must_agree(api):
    import psycopg

    with pytest.raises(psycopg.errors.CheckViolation), api.db.transaction():
        api.db.execute("UPDATE chunks SET manual_override = TRUE WHERE chunk_id = %s", [A1])


# ---------------- sửa chunk ----------------

def test_edit_text_reembeds_audits_and_swaps_bm25(api):
    resp = api.patch(A1, text=f"{HEAD}\n[MOCK] omega", verified_against_source=True)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["changed"] and body["reembedded"] and body["chunk"]["manual_override"]
    content, searchable, manual, flag, by, n_tokens, n_chars, vector = state(api.db, A1)
    assert content == f"{HEAD}\n[MOCK] omega" and (searchable, manual, flag, by) == (True, True, True, "admin")
    assert n_tokens == len(content.split()) and n_chars == len("[MOCK] omega") and vector.startswith("[0,1,")
    user, action, target, before, after = audits(api.db)[0]
    assert (user, action, target) == ("admin", "chunk.update", A1)
    assert before["content"].endswith("alpha beta") and after["content"].endswith("omega")
    assert after["verified_against_source"] is True and "embedding" not in before and "embedding" not in after
    index = api.installed[-1]  # chỉ mục mới dựng từ chính giao dịch vừa sửa
    assert "omega" in index.bm25.doc_freqs[index.chunk_ids.index(A1)]


def test_text_edit_requires_source_confirmation_and_respects_token_limit(api):
    resp = api.patch(A1, text=f"{HEAD}\n[MOCK] omega")
    assert resp.status_code == 422 and resp.json()["detail"]["code"] == "source_check_required"
    long_text = f"{HEAD}\n{'a ' * 20}"
    resp = api.patch(A1, text=long_text, verified_against_source=True)
    assert resp.json()["detail"] | {"message": ""} == {
        "code": "over_token_limit", "message": "", "n_tokens": 23, "max_tokens": 12}
    assert audits(api.db) == [] and api.installed == []
    assert api.patch(A1, text=long_text, verified_against_source=True, allow_over_limit=True).status_code == 200


def test_reembed_timeout_is_504_and_changes_nothing(api):
    before = state(api.db, A1)
    api.svc.reembedder = Reembedder(api.embedder, timeout_s=0.05, max_tokens=12)
    api.embedder.gate = threading.Event()
    edit = {"text": f"{HEAD}\n[MOCK] omega", "verified_against_source": True}
    assert api.patch(A1, **edit).status_code == 504
    busy = api.patch(A1, **edit)
    api.embedder.gate.set()
    assert busy.status_code == 409 and busy.json()["detail"]["code"] == "reembed_busy" and busy.headers["Retry-After"]
    assert state(api.db, A1) == before and audits(api.db) == [] and api.installed == []


def test_admin_lock_is_free_while_embedding(api):
    from rag.api.admin_service import ADMIN_LOCK

    seen = []
    original = api.embedder.encode
    api.embedder.encode = lambda texts: seen.append(ADMIN_LOCK.locked()) or original(texts)
    assert api.patch(A1, text=f"{HEAD}\n[MOCK] omega", verified_against_source=True).status_code == 200
    assert seen == [False]


def test_stale_version_is_409(api):
    old = api.call("GET", "chunks/mock_a%231").json()["updated_at"]
    assert api.patch(A1, ocr_noisy_table=True).status_code == 200
    resp = api.patch(A1, ocr_noisy_table=False, updated_at=old)
    assert resp.status_code == 409 and resp.json()["detail"]["code"] == "version_conflict"


def test_change_made_while_embedding_is_detected(api):
    original = api.embedder.encode

    def encode(texts):
        api.db.execute("UPDATE chunks SET updated_at = clock_timestamp() WHERE chunk_id = %s", [A1])
        api.db.commit()
        return original(texts)
    api.embedder.encode = encode
    resp = api.patch(A1, text=f"{HEAD}\n[MOCK] omega", verified_against_source=True)
    assert resp.status_code == 409 and state(api.db, A1)[2] is False and audits(api.db) == []


def test_bm25_failure_rolls_back_chunk_and_audit(api):
    before = state(api.db, A1)
    api.svc.prepare_index = lambda _: 1 / 0
    with pytest.raises(ZeroDivisionError):
        api.patch(A1, tim_kiem_mac_dinh=False)
    assert state(api.db, A1) == before and audits(api.db) == []


def test_no_change_writes_nothing(api):
    assert api.patch(A1, tim_kiem_mac_dinh=True).json()["changed"] is False
    assert state(api.db, A1)[2] is False and audits(api.db) == []


def test_unknown_chunk_is_404(api):
    assert api.call("GET", "chunks/mock_a%23khong-co").status_code == 404
    assert api.patch("mock_a#khong-co", updated_at="2026-01-01T00:00:00Z").status_code == 404


# ---------------- cờ tìm kiếm khi văn bản đang tắt ----------------

def test_editing_metadata_of_inactive_document_keeps_original_search_flag(api):
    """Văn bản tắt làm cờ trong DB thành FALSE; sửa trường khác không được biến FALSE đó thành lựa chọn của admin."""
    api.call("PATCH", "documents/mock_b", is_active=False)
    assert state(api.db, B1)[1] is False
    assert api.patch(B1, ap_dung="[MOCK] khóa").status_code == 200
    assert api.patch(B2, ap_dung="[MOCK] khóa").status_code == 200
    assert state(api.db, B1)[1:4] == (False, True, True)  # vẫn ẩn, nhưng nhớ là được tìm khi bật lại
    assert state(api.db, B2)[1:4] == (False, True, False)
    api.call("PATCH", "documents/mock_b", is_active=True)
    assert state(api.db, B1)[1] is True and state(api.db, B2)[1] is False


def test_manual_choice_survives_toggle_and_reindex(api):
    api.patch(A1, tim_kiem_mac_dinh=False)
    api.call("PATCH", "documents/mock_a", is_active=False)
    api.call("PATCH", "documents/mock_a", is_active=True)
    api.call("POST", "reindex")
    assert state(api.db, A1)[1] is False
    assert [a[1] for a in audits(api.db)] == ["chunk.update", "document.set_active", "document.set_active",
                                              "index.reindex"]


def test_disable_document_hides_orphan_chunk(api):
    ingest(api.db, [*CHUNKS, chunk("mock_a#cu", "[MOCK] bản cũ")], FakeEmbedder())  # chunks.jsonl không có mock_a#cu
    assert state(api.db, "mock_a#cu")[1] is True
    assert api.call("PATCH", "documents/mock_a", is_active=False).status_code == 200
    assert state(api.db, "mock_a#cu")[1] is False and check_db(api.db).exposed_chunks == 0
    assert audits(api.db)[-1][4]["tim_kiem_mac_dinh"] == {A1: False, "mock_a#cu": False}


# ---------------- ingest không ghi đè ----------------

def test_ingest_keeps_manual_edit_and_force_override_audits_it(api):
    api.patch(A1, text=f"{HEAD}\n[MOCK] omega", verified_against_source=True)
    edited = state(api.db, A1)
    assert ingest(api.db, CHUNKS, FakeEmbedder()) == 2
    assert state(api.db, A1) == edited and check_db(api.db).manual_overrides == 1
    assert ingest(api.db, CHUNKS, FakeEmbedder(), force_override=True) == 3
    content, _, manual, flag, by, *_ = state(api.db, A1)
    assert content.endswith("alpha beta") and (manual, flag, by) == (False, None, None)
    user, action, target, before, _ = audits(api.db)[-1]
    assert (user, action, target) == ("cli", "chunk.force_override", A1) and before["content"].endswith("omega")


# ---------------- danh sách, audit log ----------------

def test_list_chunks_filters_and_counts(api):
    api.patch(A1, ocr_noisy_table=True)
    body = api.call("GET", "chunks?doc_id=mock_b&tim_kiem_mac_dinh=true").json()
    assert [r["chunk_id"] for r in body["rows"]] == [B1] and body["total"] == 1
    assert body["counts"] == {"all": 2, "searchable": 1, "noisy": 1, "amended": 0, "manual": 0}
    assert [r["chunk_id"] for r in api.call("GET", "chunks?manual_override=true").json()["rows"]] == [A1]
    assert api.call("GET", "chunks?search=DELTA").json()["total"] == 1
    assert api.call("GET", "chunks?search=%25").json()["total"] == 0  # % là ký tự thường


def test_audit_endpoint_filters(api):
    api.patch(A1, ocr_noisy_table=True)
    api.call("POST", "reindex")
    assert api.call("GET", "audit-logs").json()["total"] == 2
    rows = api.call("GET", "audit-logs?action=chunk.update&target_type=chunk&admin_username=admin").json()["rows"]
    assert [r["target_id"] for r in rows] == [A1] and rows[0]["after_json"]["ocr_noisy_table"] is True
    assert api.call("GET", "audit-logs?date_from=2999-01-01").json() == {"rows": [], "total": 0}


# ---------------- golden set, dọn phiên ----------------

@pytest.fixture
def chat(api):
    repo = PgChatRepository(api.pool)
    old, new = repo.create_session().id, repo.create_session().id
    repo.add_message(old, "user", "[MOCK] còn cái đó?", standalone_question="[MOCK] câu độc lập?")
    answer = repo.add_message(old, "assistant", "[MOCK] đáp", status="answered")
    repo.add_message(new, "user", "[MOCK] mới")
    api.db.execute("UPDATE chat_sessions SET last_active_at = now() - interval '100 days' WHERE id = %s", [old])
    api.db.commit()
    return SimpleNamespace(old=old, new=new, answer=answer)


def test_export_golden_uses_standalone_question(api, chat):
    body = api.call("POST", "flywheel/export-golden", message_id=chat.answer, expected_chunk_ids=[A1, B2],
                    category="tinh_huong").json()
    item = body["items"][0]
    assert item["id"] == f"msg-{chat.answer}" and item["question"] == "[MOCK] câu độc lập?"
    assert item["expected_chunk_ids"] == [A1, B2] and item["doc_id"] == "mock_a" and B2 in body["warnings"][0]
    assert api.call("POST", "flywheel/export-golden", message_id=chat.answer, expected_chunk_ids=["không-có"],
                    category="tinh_huong").status_code == 422
    assert api.call("POST", "flywheel/export-golden", message_id=10**9, category="ngoai_pham_vi").status_code == 404


def test_cleanup_dry_run_then_delete(api, chat):
    def sessions():
        return {str(r[0]) for r in api.db.execute("SELECT id FROM chat_sessions").fetchall()}
    stats = api.call("GET", "sessions/stats").json()
    assert (stats["total_sessions"], stats["total_messages"], stats["older_than_90_days"]) == (2, 3, 1)
    preview = api.call("POST", "sessions/cleanup", older_than_days=90).json()
    assert (preview["dry_run"], preview["sessions"], preview["messages"]) == (True, 1, 2)
    assert len(sessions()) == 2 and audits(api.db) == []
    assert api.call("POST", "sessions/cleanup", dry_run=False, expected_sessions=2).status_code == 409
    assert len(sessions()) == 2
    done = api.call("POST", "sessions/cleanup", dry_run=False, expected_sessions=1).json()
    assert (done["dry_run"], done["sessions"], done["messages"]) == (False, 1, 2) and sessions() == {chat.new}
    _, action, target, before, after = audits(api.db)[0]
    assert (action, target, before) == ("sessions.cleanup", None, {"sessions": 1, "messages": 2})
    assert str(chat.old) not in json.dumps([before, after])

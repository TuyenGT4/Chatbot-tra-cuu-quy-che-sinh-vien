"""Phase 3 trên database TẠM (marker `db`): migration 0007, nạp văn bản, prompt, tài khoản, phiên bản BM25.

Dùng fixture của test_migrations_db: không đọc hay ghi DB của ứng dụng. Embedder, LLM và nội dung đều là [MOCK].
"""
import json
import os
import shutil
import sys
import time
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import make_services  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from test_admin import PASSWORD_HASH, TEST_PASSWORD, TEST_SECRET, login  # noqa: E402
from test_migrations_db import (  # noqa: E402,F401  (fixture `conn`, `migrated` dùng chung)
    FakeEmbedder,
    conn,
    migrated,
    pytestmark,
)

from rag.api.background import IngestionWorker  # noqa: E402
from rag.api.ingestion_service import STOPPED, IngestionService  # noqa: E402
from rag.api.main import create_app  # noqa: E402
from rag.api.model_worker import ModelWorker, Priority  # noqa: E402
from rag.api.prompt_store import PgPromptRepository, PromptStore  # noqa: E402
from rag.api.rate_limit import limiter  # noqa: E402
from rag.api.reembed import Reembedder  # noqa: E402
from rag.api.repository_admin import PgAdminRepository  # noqa: E402
from rag.api.repository_chunks import PgChunkRepository  # noqa: E402
from rag.api.repository_governance import PgGovernanceRepository  # noqa: E402
from rag.api.repository_ingestion import PgIngestionRepository  # noqa: E402
from rag.api.repository_users import PgUserRepository  # noqa: E402
from rag.api.services import SyncedIndex, bump_index_version, read_index_version  # noqa: E402
from rag.config import get_settings  # noqa: E402
from rag.db_check import check_db  # noqa: E402
from rag.generation.citation import verify_citations  # noqa: E402
from rag.generation.pipeline import RAGPipeline, sources_as_dicts  # noqa: E402
from rag.generation.prompt import DEFAULT_PROMPT_PATH  # noqa: E402
from rag.ingest import console_docs, ingest, reclaim_documents  # noqa: E402
from rag.ingestion.preview import DocumentMeta, build_plan  # noqa: E402
from rag.migrate import MIGRATIONS_DIR, apply_migrations  # noqa: E402
from rag.retrieval.bm25_search import load_bm25_index  # noqa: E402

DOC = "mock_a"
A1, A2, A3 = f"{DOC}#vb-d1", f"{DOC}#vb-d2", f"{DOC}#vb-d3"
TEXT = "\n".join(["Điều 1. MOCK một", "Nội dung alpha.", "Điều 2. MOCK hai", "Nội dung beta.",
                  "Điều 3. MOCK ba", "Nội dung gamma."])
META = {"doc_id": DOC, "so_hieu": "901/QĐ-MOCK", "doc_title": "MOCK văn bản A"}


class Model:
    """Vector phụ thuộc nội dung để biết chunk nào được nhúng lại; `on_encode` cho test can thiệp giữa các lô."""

    dim = 1024

    def __init__(self):
        self.encoded = []
        self.on_encode = lambda: None

    def encode(self, texts):
        self.on_encode()
        self.encoded.extend(texts)
        return [[1.0, float(len(t))] + [0.0] * (self.dim - 2) for t in texts]

    def count_tokens(self, text):
        return len(text.split())


def file_chunks():
    """chunks.jsonl giả: đúng kết quả cắt của TEXT, thêm số trang."""
    plan = build_plan(DocumentMeta(**META), TEXT, None, Model().count_tokens)
    return [{**c.data, "page": "1", "page_start": 1, "page_end": 1} for c in plan.chunks]


@pytest.fixture
def api(migrated, tmp_path, monkeypatch):  # noqa: F811
    chunks = file_chunks()
    ingest(migrated, chunks, FakeEmbedder())
    path = tmp_path / "chunks.jsonl"
    path.write_text("\n".join(json.dumps(c) for c in chunks), encoding="utf-8")

    @contextmanager
    def connection():
        with migrated.transaction():
            yield migrated
    pool = SimpleNamespace(connection=connection)
    monkeypatch.setenv("JWT_SECRET", TEST_SECRET)
    monkeypatch.setenv("CHUNKS_PATH", str(path))
    monkeypatch.setenv("RATE_LIMIT_DEFAULT", "10000/minute")
    get_settings.cache_clear()
    limiter.reset()
    svc, _, provider, *_ = make_services()
    svc.admin, svc.users = PgAdminRepository(pool), PgUserRepository(pool)
    for name, role in (("admin", "super_admin"), ("bientap", "editor"), ("xem", "viewer")):
        svc.admin.create_user(name, PASSWORD_HASH, role)
    svc.chunks, svc.governance = PgChunkRepository(pool), PgGovernanceRepository(pool)
    model = Model()
    worker = ModelWorker(model)
    installed = []
    index = SyncedIndex(load_bm25_index, installed.append, bump_index_version)
    svc.prepare_index = index.prepare
    svc.index_version = lambda: read_index_version(migrated)
    svc.index_loaded_version = lambda: index.version
    svc.reembedder = Reembedder(worker.view(Priority.EDIT), timeout_s=5)
    svc.prompts = PromptStore(PgPromptRepository(pool))
    svc.prompts.start()
    svc.ingestion = IngestionService(PgIngestionRepository(pool), worker.view(Priority.EDIT),
                                     worker.view(Priority.INGESTION), index.prepare,
                                     lambda: get_settings().chunks_path, batch_size=1)
    with TestClient(create_app(svc)) as client:
        tokens = {u: login(client, TEST_PASSWORD, u).json()["access_token"] for u in ("admin", "bientap", "xem")}

        def call(method, url, user="admin", **kw):
            return client.request(method, f"/api/admin/{url}", headers={"Authorization": f"Bearer {tokens[user]}"}, **kw)

        def preview(text=TEXT, user="bientap", **meta):
            return call("POST", "ingestion/preview", user, data={"metadata": json.dumps({**META, **meta})},
                        files={"file": ("mock.txt", text.encode())})

        def submit(text=TEXT, digest=None, data=None, **meta):
            digest = digest or preview(text, **meta).json()["digest"]
            return call("POST", "ingestion/jobs", "bientap",
                        data={"metadata": json.dumps({**META, **meta}), "digest": digest, **(data or {})},
                        files={"file": ("mock.txt", text.encode())})

        def run(text=TEXT, **kw):
            resp = submit(text, **kw)
            assert resp.status_code == 202, resp.text
            assert svc.ingestion.run_next() is True
            return call("GET", f"ingestion/jobs/{resp.json()['job_id']}").json()

        def edit(cid, **body):
            url = f"chunks/{cid.replace('#', '%23')}"
            return call("PATCH", url, json={"updated_at": call("GET", url).json()["updated_at"], **body})
        yield SimpleNamespace(client=client, call=call, preview=preview, submit=submit, run=run, edit=edit, db=migrated,
                              svc=svc, model=model, installed=installed, index=index, pool=pool, provider=provider,
                              chunks=chunks)
    get_settings.cache_clear()
    limiter.reset()


def flags(db, doc=DOC):
    return dict(db.execute("SELECT chunk_id, tim_kiem_mac_dinh FROM chunks WHERE doc_id = %s", [doc]).fetchall())


def dump(db):
    """Toàn bộ kho văn bản, để khẳng định không có gì đổi."""
    return (db.execute("SELECT c::text FROM chunks c ORDER BY chunk_id").fetchall(),
            db.execute("SELECT d::text FROM documents d ORDER BY doc_id").fetchall(), read_index_version(db))


def audits(db, action=None):
    rows = db.execute("SELECT admin_username, action, target_id, before_json, after_json FROM admin_audit_logs "
                      "ORDER BY id").fetchall()
    return [r for r in rows if action in (None, r[1])]


# ---------------- migration 0007 ----------------

def test_migration_backfills_existing_accounts_and_documents(conn, tmp_path):  # noqa: F811
    import psycopg

    for f in MIGRATIONS_DIR.glob("000[1-6]_*.sql"):
        shutil.copy(f, tmp_path)
    apply_migrations(conn, tmp_path)
    conn.execute("INSERT INTO admin_users (username, password_hash) VALUES ('cu', 'x')")
    conn.execute("INSERT INTO documents (doc_id) VALUES ('mock_cu')")
    conn.commit()
    apply_migrations(conn)
    conn.execute("INSERT INTO admin_users (username, password_hash) VALUES ('moi', 'x')")
    assert dict(conn.execute("SELECT username, role FROM admin_users").fetchall()) == {"cu": "super_admin", "moi": "viewer"}
    assert conn.execute("SELECT managed_by FROM documents").fetchall() == [("file",)] and read_index_version(conn) == 1
    conn.commit()
    for sql in ("UPDATE admin_users SET role = 'root'",
                "INSERT INTO ingestion_jobs (doc_id, payload_json, payload_summary_json, created_by, progress_current) "
                "VALUES ('d', '{}', '{}', 'x', 1)"):
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute(sql)
    job = "INSERT INTO ingestion_jobs (doc_id, status, payload_json, payload_summary_json, created_by) VALUES (%s, %s, '{}', '{}', 'x')"
    conn.execute(job, ["d1", "running"])
    for params in (["d2", "running"], ["d1", "queued"]):  # một job chạy; một job mở cho mỗi văn bản
        with pytest.raises(psycopg.errors.UniqueViolation), conn.transaction():
            conn.execute(job, params)


# ---------------- xem trước ----------------

def test_preview_reports_diff_and_writes_nothing(api):
    before = dump(api.db)
    body = api.preview(TEXT.replace("beta", "omega")).json()
    assert body["diff"] == {"added": 0, "changed": 1, "unchanged": 2, "kept_manual": 0, "removed": 0,
                            "manual_removed": 0, "manual_override": 0}
    assert body["document_exists"] is True and body["start_part"] == "body" and body["stats"]["total"] == 3
    changed = next(c for c in body["chunks"] if c["change"] == "changed")
    assert "beta" in changed["old_text"] and "omega" in changed["text"] and changed["page"] is None
    assert any("chunks.jsonl" in w for w in body["warnings"])
    assert dump(api.db) == before and api.model.encoded == [] and audits(api.db, "ingestion.create") == []
    assert api.preview(user="xem").status_code == 403


def test_preview_rejects_bad_input(api):
    for bad in ({"doc_id": "Có Dấu"}, {"so_hieu": "không số"}, {"doc_title": "a | b [c]"}, {"hieu_luc": "bi_sua_doi"},
                {"la": 1}):
        resp = api.preview(**bad)
        assert resp.status_code == 422 and resp.json()["detail"][0]["loc"][0] == "metadata", bad
    assert api.preview("không có tiêu đề").json()["detail"]["code"] == "invalid"
    meta = {"metadata": json.dumps(META)}
    assert api.call("POST", "ingestion/preview", data=meta).status_code == 422
    assert api.call("POST", "ingestion/preview", data={**meta, "text": TEXT}).status_code == 200
    big = api.call("POST", "ingestion/preview", data=meta, files={"file": ("a.txt", b"a" * (2 * 1024 * 1024 + 1))})
    assert big.status_code == 413


def test_preview_warns_about_duplicate_so_hieu(api):
    assert any("901/QĐ-MOCK" in w and DOC in w for w in api.preview(doc_id="mock_khac").json()["warnings"])


# ---------------- vòng đời job ----------------

def test_new_document_is_ingested_switched_off(api):
    resp = api.submit(doc_id="mock_moi", so_hieu="905/QĐ-MOCK")
    job = resp.json()
    assert resp.status_code == 202 and job["status"] == "queued" and job["progress_total"] == 3
    assert flags(api.db, "mock_moi") == {} and api.model.encoded == []  # request không nhúng gì
    seen = []
    api.model.on_encode = lambda: seen.append(api.svc.ingestion.repo.get(job["job_id"]))
    api.svc.ingestion.run_next()
    assert [(j["status"], j["progress_current"]) for j in seen] == [("running", 0), ("running", 1), ("running", 2)]
    done = api.call("GET", f"ingestion/jobs/{job['job_id']}", "xem").json()
    assert done["status"] == "succeeded" and done["progress_current"] == 3 and done["result"]["embedded"] == 3
    assert "payload" not in json.dumps(done)
    assert set(flags(api.db, "mock_moi").values()) == {False}
    assert api.db.execute("SELECT is_active, managed_by, source_file FROM documents WHERE doc_id = 'mock_moi'"
                          ).fetchone() == (False, "console", "mock.txt")
    assert [a[:3] for a in audits(api.db)][-2:] == [("bientap", "ingestion.create", "mock_moi"),
                                                   ("bientap", "document.ingest", "mock_moi")]
    api.call("PATCH", "documents/mock_moi", json={"is_active": True})
    assert set(flags(api.db, "mock_moi").values()) == {True} and "mock_moi#vb-d1" in api.installed[-1].chunk_ids
    assert api.call("POST", "reindex").json()["changed"] == 0
    listed = {d["doc_id"]: d for d in api.call("GET", "documents").json()}
    assert listed["mock_moi"]["managed_by"] == "console" and listed["mock_moi"]["eligible_chunks"] == 3
    assert check_db(api.db, {c["chunk_id"] for c in api.chunks}).errors == []


def test_update_reuses_vectors_and_replaces_chunks(api):
    old = dict(api.db.execute("SELECT chunk_id, embedding::text FROM chunks").fetchall())
    text = TEXT.replace("beta", "omega").split("Điều 3.")[0]
    version = read_index_version(api.db)
    job = api.run(text)
    assert job["status"] == "succeeded" and job["result"]["deleted"] == 1
    assert len(api.model.encoded) == 1 and "omega" in api.model.encoded[0]
    new = dict(api.db.execute("SELECT chunk_id, embedding::text FROM chunks").fetchall())
    assert set(new) == {A1, A2} and new[A1] == old[A1] and new[A2] != old[A2]
    assert flags(api.db) == {A1: True, A2: True}  # văn bản đang bật thì vẫn bật
    assert set(api.installed[-1].chunk_ids) == {A1, A2} and read_index_version(api.db) == version + 1
    # Re-index không được kéo lại chunk của file cũ, cũng không báo thiếu
    assert api.call("POST", "reindex").json()["missing_in_db"] == 0 and flags(api.db) == {A1: True, A2: True}


def test_dropped_manual_chunk_is_kept_but_never_searchable_again(api):
    """Chunk sửa tay không còn trong bản mới: giữ nội dung, tắt tìm kiếm; re-index, tắt/bật văn bản không bật lại."""
    assert api.edit(A3, ap_dung="MOCK khóa").status_code == 200
    preview = api.preview(TEXT.split("Điều 3.")[0]).json()
    assert preview["diff"]["manual_removed"] == 1
    job = api.run(TEXT.split("Điều 3.")[0])
    assert job["result"]["manual_switched_off"] == 1 and job["result"]["deleted"] == 0

    def row():
        return api.db.execute("SELECT manual_override, manual_search_flag, tim_kiem_mac_dinh, content FROM chunks "
                              "WHERE chunk_id = %s", [A3]).fetchone()
    assert row()[:3] == (True, False, False) and "gamma" in row()[3]
    api.call("POST", "reindex")
    for active in (False, True):
        api.call("PATCH", f"documents/{DOC}", json={"is_active": active})
    assert row()[:3] == (True, False, False) and flags(api.db)[A1] is True
    assert A3 not in api.installed[-1].chunk_ids
    entry = audits(api.db, "chunk.ingest_search_off")[0]
    assert entry[2] == A3 and entry[3]["manual_search_flag"] is True and entry[4]["manual_search_flag"] is False


def test_manual_edit_is_kept_by_default(api):
    body = api.db.execute("SELECT content FROM chunks WHERE chunk_id = %s", [A1]).fetchone()[0]
    api.edit(A1, text=body.replace("alpha", "sửa tay"), verified_against_source=True)
    job = api.run(TEXT.replace("alpha", "bản mới"))
    assert job["result"]["manual_kept"] == 1 and job["result"]["manual_overwritten"] == 0
    content, manual = api.db.execute("SELECT content, manual_override FROM chunks WHERE chunk_id = %s", [A1]).fetchone()
    assert "sửa tay" in content and manual is True and flags(api.db)[A1] is True


def test_overwriting_manual_edits_needs_confirmation_and_is_audited(api):
    api.edit(A1, ap_dung="MOCK khóa")
    api.edit(A3, ap_dung="MOCK khóa")
    text = TEXT.split("Điều 3.")[0]
    for count in (None, 1):
        data = {"overwrite_manual_overrides": "true"} | ({"confirmed_manual_count": count} if count else {})
        resp = api.submit(text, data=data)
        assert resp.status_code == 422 and resp.json()["detail"]["code"] == "confirm_overwrite"
    job = api.run(text, data={"overwrite_manual_overrides": "true", "confirmed_manual_count": 2})
    assert job["result"]["manual_overwritten"] == 2
    assert api.db.execute("SELECT chunk_id, manual_override, ap_dung FROM chunks ORDER BY 1").fetchall() == [
        (A1, False, None), (A2, False, None)]
    kept = audits(api.db, "chunk.ingest_override")
    assert {e[2] for e in kept} == {A1, A3} and all(e[3]["ap_dung"] == "MOCK khóa" for e in kept)


def test_cancel_queued_and_running_jobs_leave_no_trace_in_chunks(api):
    before = dump(api.db)
    job_id = api.submit(TEXT.replace("Nội dung", "Bản mới")).json()["job_id"]
    assert api.submit().json()["detail"]["code"] == "job_open"
    assert api.call("POST", f"ingestion/jobs/{job_id}/cancel", "bientap").json()["status"] == "cancelled"
    assert api.svc.ingestion.run_next() is False
    assert api.call("POST", f"ingestion/jobs/{job_id}/cancel").status_code == 409

    job_id = api.submit(TEXT.replace("Nội dung", "Bản mới")).json()["job_id"]

    def cancel_during_second_batch():
        if len(api.model.encoded) == 1:
            assert api.call("POST", f"ingestion/jobs/{job_id}/cancel").json()["cancel_requested"] is True
    api.model.on_encode = cancel_during_second_batch
    api.svc.ingestion.run_next()
    job = api.call("GET", f"ingestion/jobs/{job_id}").json()
    assert job["status"] == "cancelled" and job["result"] is None and len(api.model.encoded) == 2
    assert dump(api.db) == before and api.installed == []
    assert api.call("GET", "ingestion/jobs", "xem").json()["total"] == 2


def test_failures_keep_everything_and_worker_continues(api):
    before = dump(api.db)

    def boom():
        raise RuntimeError("[MOCK] bí mật nội bộ")
    api.model.on_encode = boom
    job = api.run(TEXT.replace("beta", "omega"))
    assert job["status"] == "failed" and "bí mật" not in job["error_message"] and dump(api.db) == before
    api.model.on_encode = lambda: None
    # Lỗi ở bước ghi cuối: hoàn tác cả chunk, audit lẫn phiên bản chỉ mục
    api.svc.ingestion._prepare_index = lambda _: boom()
    n_audits = len(audits(api.db, "document.ingest"))
    assert api.run(TEXT.replace("beta", "omega"))["status"] == "failed"
    assert dump(api.db) == before and len(audits(api.db, "document.ingest")) == n_audits
    api.svc.ingestion._prepare_index = api.index.prepare
    assert api.run(TEXT.replace("beta", "omega"))["status"] == "succeeded"


def test_stale_preview_is_rejected_at_submit_and_at_run(api):
    text = TEXT.replace("beta", "omega")
    digest = api.preview(text).json()["digest"]
    assert api.submit(text + " khác", digest=digest).status_code == 409
    job_id = api.submit(text, digest=digest).json()["job_id"]
    api.edit(A1, ap_dung="MOCK khóa")
    api.svc.ingestion.run_next()
    job = api.call("GET", f"ingestion/jobs/{job_id}").json()
    assert job["status"] == "failed" and "xem trước lại" in job["error_message"]
    assert api.submit(text, digest=digest).json()["detail"]["code"] == "stale_preview"
    # Sửa chunk đúng lúc đang nhúng: phát hiện ở giao dịch cuối
    api.model.on_encode = lambda: api.edit(A1, ap_dung="MOCK khóa 2")
    assert api.run(text)["status"] == "failed"
    assert "beta" in api.db.execute("SELECT content FROM chunks WHERE chunk_id = %s", [A2]).fetchone()[0]


def test_worker_thread_recovers_and_runs_queue(api):
    import psycopg
    from pgvector.psycopg import register_vector
    from psycopg.conninfo import make_conninfo
    from psycopg_pool import ConnectionPool

    dead = api.submit().json()["job_id"]
    api.db.execute("UPDATE ingestion_jobs SET status = 'running'")
    api.db.commit()
    queued = api.submit(doc_id="mock_moi", so_hieu="905/QĐ-MOCK").json()["job_id"]
    api.db.commit()
    dsn = make_conninfo(get_settings().dsn, dbname=api.db.info.dbname)
    with ConnectionPool(dsn, min_size=1, max_size=3, configure=register_vector) as pool:
        service = api.svc.ingestion
        service.repo = PgIngestionRepository(pool)
        worker = IngestionWorker(service, lambda: psycopg.connect(dsn, autocommit=True), interval_s=0.05)
        worker.start()
        deadline = time.monotonic() + 10
        while service.repo.active() and time.monotonic() < deadline:
            time.sleep(0.05)
        worker.stop()
        jobs = {str(j["job_id"]): j for j in service.repo.list(10, 0)[0]}
    assert jobs[dead]["status"] == "failed" and jobs[dead]["error_message"] == STOPPED
    assert jobs[queued]["status"] == "succeeded"


def test_missing_page_is_clean_in_citations_and_sources(api):
    api.run(TEXT.replace("beta", "omega"))
    row = api.db.execute("SELECT chunk_id, citation, so_hieu, article, content, page, page_start, page_end FROM chunks "
                         "WHERE chunk_id = %s", [A2]).fetchone()
    assert row[5:] == (None, None, None)
    meta = dict(zip(("chunk_id", "citation", "so_hieu", "article", "content", "page"), row)) | {"ocr_noisy_table": True}
    report = verify_citations(f"MOCK {row[1]}", [meta])
    assert sources_as_dicts(report.sources)[0]["page"] == "" and report.ocr_noisy_pages == ("901/QĐ-MOCK - Điều 2",)


# ---------------- rag.ingest và văn bản do trang quản trị quản lý ----------------

def test_file_ingest_leaves_console_documents_alone_until_forced(api):
    api.run(TEXT.replace("beta", "omega").split("Điều 3.")[0] + "Điều 3. MOCK ba mới\nNội dung delta.\nĐiều 4. MOCK bốn\nThêm.")
    assert console_docs(api.db) == {DOC}
    assert check_db(api.db, {c["chunk_id"] for c in api.chunks}).warnings == []
    assert reclaim_documents(api.db, api.chunks) == [DOC]
    ingest(api.db, api.chunks, FakeEmbedder(), force_override=True)
    assert set(flags(api.db)) == {A1, A2, A3} and console_docs(api.db) == set()
    assert api.db.execute("SELECT count(source_search_flag) FROM chunks").fetchone() == (0,)
    before = audits(api.db, "document.force_override")[0][3]
    assert [c["chunk_id"] for c in before["deleted_chunks"]] == [f"{DOC}#vb-d4"]


# ---------------- prompt ----------------

def prompt_state(api, key="system_prompt"):
    return next(p for p in api.call("GET", "prompts", "xem").json()["prompts"] if p["prompt_key"] == key)


def test_prompts_are_seeded_once_from_files(api):
    p = prompt_state(api)
    assert (p["active_version"], p["matches_file"], len(p["versions"])) == (1, True, 1)
    api.svc.prompts.start()
    assert len(prompt_state(api, "query_rewrite")["versions"]) == 1 and len(audits(api.db, "prompt.seed")) == 2


def test_save_activate_and_rollback_prompt(api):
    content = DEFAULT_PROMPT_PATH.read_text(encoding="utf-8").strip() + "\n[MOCK] thêm một dòng"
    body = {"content": content, "change_note": "MOCK thử", "expected_active_version": 1}
    assert api.call("POST", "prompts/system_prompt", "bientap", json=body).status_code == 403
    assert api.call("POST", "prompts/system_prompt", json={**body, "change_note": " "}).status_code == 422
    unsafe = api.call("POST", "prompts/system_prompt", json={**body, "content": "MOCK"})
    assert unsafe.status_code == 422 and unsafe.json()["detail"]["code"] == "unsafe_prompt"
    assert api.call("POST", "prompts/system_prompt", json=body).json()["active_version"] == 2
    assert api.svc.prompts.text("system_prompt").endswith("[MOCK] thêm một dòng")
    assert prompt_state(api)["matches_file"] is False
    stale = api.call("POST", "prompts/system_prompt", json=body)
    assert stale.status_code == 409 and stale.json()["detail"]["active_version"] == 2

    # Câu hỏi kế tiếp dùng ngay bản mới và vết lượt hỏi ghi lại phiên bản
    seen = []
    llm = api.svc.pipeline.llm
    api.svc.pipeline = RAGPipeline(api.svc.pipeline.retriever, llm, system_prompt=lambda: api.svc.prompts.text("system_prompt"))
    stream = llm.stream
    llm.stream = lambda system, user: seen.append(system) or stream(system, user)
    api.client.post("/api/chat", json={"message": "[MOCK] hỏi"})
    assert seen[0].endswith("[MOCK] thêm một dòng")
    assert api.svc.repo.extras[-1]["retrieval_trace"]["prompt_versions"] == {"system_prompt": 2, "query_rewrite": 1}

    url = "prompts/system_prompt/rollback"
    assert api.call("POST", f"{url}/9", json={"expected_active_version": 2}).status_code == 404
    assert api.call("POST", f"{url}/2", json={"expected_active_version": 2}).status_code == 409
    assert api.call("POST", f"{url}/1", json={"expected_active_version": 1}).status_code == 409
    assert api.call("POST", f"{url}/1", json={"expected_active_version": 2}).json()["active_version"] == 1
    assert "[MOCK]" not in api.svc.prompts.text("system_prompt") and len(prompt_state(api)["versions"]) == 2
    assert [(a[1], a[4]["active_version"]) for a in audits(api.db) if a[1] in ("prompt.activate", "prompt.rollback")] == [
        ("prompt.activate", 2), ("prompt.rollback", 1)]


# ---------------- tài khoản ----------------

def test_user_management_rules_and_audit(api):
    new = {"username": "moi", "password": "mock-mat-khau", "role": "viewer"}
    created = api.call("POST", "users", json=new)
    assert created.status_code == 201 and "password" not in created.text
    assert api.call("POST", "users", json=new).status_code == 409
    assert api.call("POST", "users", json={**new, "username": "x y"}).status_code == 422
    assert api.call("POST", "users", json={**new, "username": "ngan", "password": "ngan"}).status_code == 422
    assert api.call("PATCH", "users/khongco", json={"role": "editor"}).status_code == 404
    assert api.call("PATCH", "users/moi", json={}).status_code == 422
    # Khóa có hiệu lực ngay với token đang dùng
    assert api.call("GET", "me", "xem").json()["role"] == "viewer"
    assert api.call("PATCH", "users/xem", json={"is_active": False}).json()["is_active"] is False
    assert api.call("GET", "me", "xem").status_code == 401
    # Người cuối cùng
    codes = [api.call("PATCH", "users/admin", json=b).json()["detail"]["code"]
             for b in ({"is_active": False}, {"role": "editor"})]
    assert codes == ["self_lock", "last_super_admin"]
    api.call("PATCH", "users/bientap", json={"role": "super_admin"})
    assert api.call("PATCH", "users/admin", json={"role": "editor"}).status_code == 200
    assert api.call("GET", "users").status_code == 403
    last = api.call("PATCH", "users/bientap", "bientap", json={"role": "viewer"})
    assert last.json()["detail"]["code"] == "last_super_admin"
    entries = [a for a in audits(api.db) if a[1].startswith("user.")]
    assert [a[1:3] for a in entries] == [("user.create", "moi"), ("user.update", "xem"), ("user.update", "bientap"),
                                         ("user.update", "admin")]
    assert "password" not in json.dumps([a[3:] for a in entries])


# ---------------- runtime ----------------

def test_index_version_increments_on_every_index_change(api):
    seen = [read_index_version(api.db)]

    def step(call):
        assert call().status_code == 200
        seen.append(read_index_version(api.db))
    step(lambda: api.call("POST", "reindex"))
    step(lambda: api.call("PATCH", f"documents/{DOC}", json={"is_active": True}))
    step(lambda: api.edit(A1, ocr_noisy_table=True))
    api.run(TEXT.replace("beta", "omega"))
    seen.append(read_index_version(api.db))
    assert seen == list(range(seen[0], seen[0] + 5)) and api.index.version == seen[-1]
    assert api.index.refresh(api.db) is False
    bump_index_version(api.db)  # tiến trình API khác vừa đổi chỉ mục
    assert api.index.refresh(api.db) is True and api.index.version == seen[-1] + 1


def test_system_health(api):
    api.submit(doc_id="mock_moi", so_hieu="905/QĐ-MOCK")
    body = api.call("GET", "system/health", "xem").json()
    assert body["rate_limit_backend"] == "memory" and body["bm25_index_version"] == 1
    assert body["embed_timeout_s"] == 30.0 and body["max_concurrent_chats"] == 8 and body["active_chats"] == 0
    assert body["prompt_versions"] == {"system_prompt": 1, "query_rewrite": 1}
    assert body["active_ingestion_job"]["doc_id"] == "mock_moi"


def test_playground_chat_writes_no_chat_rows(api):
    from rag.api.repository import PgChatRepository

    api.svc.repo = PgChatRepository(api.pool)
    resp = api.call("POST", "playground/chat", "bientap", json={"query": "[MOCK] hỏi"})
    assert resp.status_code == 200 and resp.json()["prompt_version"] == 1 and api.provider.calls == 1
    assert api.db.execute("SELECT (SELECT count(*) FROM chat_sessions), (SELECT count(*) FROM chat_messages)"
                          ).fetchone() == (0, 0)

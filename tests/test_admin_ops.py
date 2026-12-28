"""Test API vận hành RAG (tổng quan, nhật ký, chi tiết lượt, playground) bằng dịch vụ giả; không cần DB hay LLM.

Mọi dữ liệu là [MOCK] (RULES.md §1).
"""
import os
import sys
import threading
import time
from contextlib import contextmanager
from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import make_services  # noqa: E402
from generation_fakes import FakeProvider, mock_chunk  # noqa: E402
from test_admin import NOW, auth_headers, env  # noqa: E402,F401  (fixture `env` dùng chung với test_admin)

from rag.api import playground as playground_module  # noqa: E402
from rag.api.chat import chat_events  # noqa: E402
from rag.api.playground import AllChunksFilter, Playground, PlaygroundResult  # noqa: E402
from rag.api.repository_admin import LogEntry  # noqa: E402
from rag.api.repository_ops import (  # noqa: E402
    LogFilter,
    LogPage,
    Overview,
    TraceDetail,
    build_log_where,
    escape_like,
    merge_chunks,
    pair_history,
    window_start,
)
from rag.api.services import SyncedIndex  # noqa: E402
from rag.generation.llm_client import LLMError  # noqa: E402

SYNCED = datetime(2026, 1, 2, tzinfo=UTC)
LATENCY = {"n": 1, "p50": 10.0, "p95": 20.0}


class FakeOps:
    def __init__(self):
        self.calls = []
        self.detail = None

    def overview(self, since, primary_provider):
        self.calls.append(("overview", since, primary_provider))
        return Overview(
            totals={"turns": 4, "sessions": 2, "unanswered_questions": 1},
            status_counts={"answered": 3, "error": 1}, warnings={"ocr_noisy_table": 1, "unverified": 0},
            providers=[{"provider": "fake:answer", "count": 2, "is_fallback": False},
                       {"provider": "fake:du-phong", "count": 1, "is_fallback": True}],
            score_counts=[0, 1, 1, 0, 2], no_score=0,
            latency=dict.fromkeys(("rewrite", "retrieve", "ttft", "wall"), LATENCY),
            top_documents=[{"doc_id": "mock_doc_01", "so_hieu": None, "doc_title": "[MOCK]", "turns": 3}],
            system={"active_documents_count": 1, "total_documents_count": 2, "active_chunks_count": 42,
                    "total_chunks_count": 50},
        )

    def search_logs(self, flt, primary_provider):
        self.calls.append(("logs", flt, primary_provider))
        row = LogEntry(7, NOW, "[MOCK] câu hỏi", "unverified", 0.51, "fake:answer", "s1", True, False, 12.5,
                       ("unverified",))
        return LogPage([row], 123)

    def trace(self, message_id, primary_provider, history_turns):
        self.calls.append(("trace", message_id, history_turns))
        return self.detail


@pytest.fixture
def ops(env):
    client, _, _, svc, _ = env
    svc.ops = FakeOps()
    svc.index_synced_at = lambda: SYNCED
    return client, svc, auth_headers(client)


# ---------------- xác thực ----------------

@pytest.mark.parametrize("method,path", [
    ("get", "/api/admin/overview"), ("get", "/api/admin/logs?status=error"), ("get", "/api/admin/logs/1"),
    ("post", "/api/admin/playground/retrieve"),
])
def test_ops_endpoints_require_token(env, method, path):
    kwargs = {"json": {"query": "[MOCK]"}} if method == "post" else {}
    assert getattr(env[0], method)(path, **kwargs).status_code == 401


def test_ops_endpoints_return_503_when_not_configured(env):
    client, _, _, svc, _ = env
    headers = auth_headers(client)
    svc.ops = None
    assert client.get("/api/admin/overview", headers=headers).status_code == 503
    assert client.post("/api/admin/playground/retrieve", json={"query": "[MOCK]"}, headers=headers).status_code == 503


# ---------------- tổng quan ----------------

def test_overview_reports_percentages_buckets_and_system(ops):
    client, svc, headers = ops
    body = client.get("/api/admin/overview", headers=headers).json()
    assert body["window"]["days"] == "7" and {"from", "to"} <= set(body["window"])
    status = {s["status"]: (s["count"], s["pct"]) for s in body["status"]}
    assert status == {"answered": (3, 75.0), "refused_threshold": (0, 0.0), "refused_llm": (0, 0.0),
                      "unverified": (0, 0.0), "error": (1, 25.0)}
    assert body["warnings"]["ocr_noisy_table"] == {"count": 1, "pct": 25.0}
    assert body["providers"]["primary"] == "fake:answer"
    assert body["providers"]["fallback_count"] == 1 and body["providers"]["fallback_pct"] == 33.3
    buckets = body["score_histogram"]["buckets"]
    assert [(b["min"], b["max"]) for b in buckets] == [(None, 0.4), (0.4, 0.5), (0.5, 0.55), (0.55, 0.65), (0.65, None)]
    assert body["score_histogram"]["threshold"] == 0.5
    assert body["system"]["bm25_chunk_count"] == 42 and body["system"]["bm25_in_sync"] is True
    assert body["system"]["bm25_last_synced_at"].startswith("2026-01-02")


@pytest.mark.parametrize("days,bounded", [("1", True), ("30", True), ("all", False)])
def test_overview_window(ops, days, bounded):
    client, svc, headers = ops
    assert client.get(f"/api/admin/overview?days={days}", headers=headers).status_code == 200
    assert (svc.ops.calls[-1][1] is not None) is bounded


def test_overview_rejects_other_windows(ops):
    client, _, headers = ops
    assert client.get("/api/admin/overview?days=5", headers=headers).status_code == 422


def test_window_start():
    assert window_start("all", NOW) is None and (NOW - window_start("7", NOW)).days == 7


# ---------------- nhật ký ----------------

def test_logs_pass_filters_and_total_header(ops):
    client, svc, headers = ops
    resp = client.get("/api/admin/logs", headers=headers, params={
        "status": ["unverified", "error"], "provider": "fake:answer", "has_warning": "any", "min_score": 0.45,
        "max_score": 0.55, "search": "[MOCK]", "date_from": "2026-01-01", "date_to": "2026-01-02", "limit": 10,
        "offset": 20})
    assert resp.status_code == 200 and resp.headers["x-total-count"] == "123"
    row = resp.json()[0]
    assert row["rewritten"] is True and row["warning_codes"] == ["unverified"] and row["wall_ms"] == 12.5
    assert svc.ops.calls[-1][1] == LogFilter(10, 20, ("unverified", "error"), "fake:answer", "any", 0.45, 0.55,
                                             "[MOCK]", date(2026, 1, 1), date(2026, 1, 2))


@pytest.mark.parametrize("query", ["status=la", "has_warning=la", "min_score=2", "offset=-1", "date_from=hom-nay"])
def test_logs_reject_invalid_filters(ops, query):
    client, _, headers = ops
    assert client.get(f"/api/admin/logs?{query}", headers=headers).status_code == 422


def test_build_log_where_never_interpolates_values():
    evil = "'; DROP TABLE chunks; --"
    where, params = build_log_where(LogFilter(statuses=(evil,), provider=evil, search=evil))
    assert evil not in where and where.count("%s") == len(params) == 4


def test_search_escapes_wildcards_and_nul():
    assert escape_like(r"50%_\ ") == r"50\%\_\\ "
    _, params = build_log_where(LogFilter(search=" a\x00% "))
    assert params == [r"%a\%%", r"%a\%%"]
    assert build_log_where(LogFilter(search="  "))[1] == []


# ---------------- chi tiết ----------------

def _message(**over):
    return {"id": 9, "session_id": "s1", "created_at": NOW, "status": "answered", "provider": "fake:answer",
            "is_fallback": False, "answer": "[MOCK] đáp", "question": "[MOCK] hỏi", "standalone_question": None,
            "sources": [{"chunk_id": "mock_a#1", "citation": "[MOCK]", "ocr_noisy_table": True}], "warnings": None,
            "top_score": 0.7, "timings_ms": None, "retrieval_trace": None, **over}


def test_trace_detail_with_and_without_recorded_retrieval(ops):
    client, svc, headers = ops
    old = _message()
    svc.ops.detail = TraceDetail(old, [], merge_chunks(old, {}))
    body = client.get("/api/admin/logs/9", headers=headers).json()
    assert body["retrieval"]["recorded"] is False and body["warnings"] == [] and body["timings_ms"] == {}
    chunk = body["retrieval"]["chunks"][0]
    assert chunk["doc_id"] == "mock_a" and chunk["dense_score"] is None and chunk["ocr_noisy_table"] is True

    trace = {"threshold": 0.5, "rewrite_reason": "ok", "primary_provider": "p", "chunks": [
        {"chunk_id": "mock_b#1", "dense_score": 0.7, "dense_rank": 1, "dense_backfilled": False, "bm25_score": None,
         "bm25_rank": None, "rrf_score": 0.01},
        {"chunk_id": "mock_a#1", "dense_score": 0.6, "dense_rank": 2, "dense_backfilled": False, "bm25_score": 3.0,
         "bm25_rank": 1, "rrf_score": 0.02}]}
    new = _message(retrieval_trace=trace)
    svc.ops.detail = TraceDetail(new, [], merge_chunks(new, {"mock_a#1": {
        "doc_id": "mock_a", "citation": "[MOCK]", "content": "[MOCK] toàn văn", "ocr_noisy_table": False}}))
    body = client.get("/api/admin/logs/9", headers=headers).json()
    assert body["retrieval"]["recorded"] is True and body["question"]["rewrite_reason"] == "ok"
    assert [(c["chunk_id"], c["cited"], c["text"]) for c in body["retrieval"]["chunks"]] == [
        ("mock_b#1", False, None), ("mock_a#1", True, "[MOCK] toàn văn")]


def test_trace_detail_unknown_or_invalid_id(ops):
    client, _, headers = ops
    assert client.get("/api/admin/logs/9", headers=headers).status_code == 404
    assert client.get("/api/admin/logs/0", headers=headers).status_code == 422
    assert client.get(f"/api/admin/logs/{2**63}", headers=headers).status_code == 422


def test_pair_history_skips_errors_and_orphans():
    def m(role, content, status=None):
        return {"role": role, "content": content, "status": status, "created_at": NOW}
    msgs = [m("assistant", "đáp mồ côi", "answered"), m("user", "q1"), m("user", "q2"), m("assistant", "a2", "answered"),
            m("user", "q3"), m("assistant", "lỗi", "error"), m("user", "q4"), m("assistant", "a4", "refused_llm")]
    assert [(t["question"], t["answer"]) for t in pair_history(msgs, 3)] == [("q2", "a2"), ("q4", "a4")]
    assert len(pair_history(msgs, 1)) == 1


# ---------------- ghi retrieval_trace ----------------

def _run_chat(**kw):
    svc, repo, *_ = make_services(**kw)
    session = repo.create_session().id
    list(chat_events(svc, session, "[MOCK] câu hỏi"))
    return svc, repo.extras[-1]


@pytest.mark.parametrize("kw,status", [
    ({}, "answered"),
    ({"answer": "[MOCK] không trích dẫn"}, "unverified"),
    ({"answer": "Tôi không tìm thấy thông tin này trong các văn bản quy chế hiện có"}, "refused_llm"),
    ({"threshold": 0.9}, "refused_threshold"),
    ({"answer_provider": FakeProvider("fake:answer", error=LLMError("[MOCK] lỗi"))}, "error"),
])
def test_chat_records_trace_for_every_status(kw, status):
    svc, saved = _run_chat(**kw)
    assert saved["status"] == status
    trace = saved["retrieval_trace"]
    assert trace["threshold"] == svc.pipeline.threshold and trace["rewrite_reason"] == "first_turn"
    assert trace["primary_provider"] == "fake:answer"
    assert trace["chunks"] == [{"chunk_id": "c1", "dense_score": 0.7, "dense_rank": 1, "dense_backfilled": False,
                                "bm25_score": None, "bm25_rank": None, "rrf_score": 0.03}]


def test_interrupted_turn_keeps_trace_only_after_retrieval():
    svc, repo, *_ = make_services()
    events = chat_events(svc, repo.create_session().id, "[MOCK] câu hỏi")
    next(events)  # meta: đã truy xuất xong
    events.close()
    assert repo.extras[-1]["status"] == "error" and repo.extras[-1]["retrieval_trace"]["chunks"]

    svc, repo, *_, retriever = make_services()
    retriever.retrieve = lambda *a: (_ for _ in ()).throw(RuntimeError("[MOCK] lỗi truy xuất"))
    list(chat_events(svc, repo.create_session().id, "[MOCK] câu hỏi"))
    assert repo.extras[-1]["status"] == "error" and repo.extras[-1]["retrieval_trace"] is None


# ---------------- văn bản và đồng bộ BM25 ----------------

def test_documents_report_impact_counts(ops):
    client, _, headers = ops
    client.patch("/api/admin/documents/d1", json={"is_active": False}, headers=headers)
    d1 = next(d for d in client.get("/api/admin/documents", headers=headers).json() if d["doc_id"] == "d1")
    assert (d1["total_chunks"], d1["active_chunks"], d1["eligible_chunks"]) == (3, 0, 2)
    assert d1["n_chunks"] == 3 and d1["noisy_table_chunks"] == 0


def test_documents_still_listed_without_chunks_file(ops, env):
    client, _, headers = ops
    env[4].unlink()
    docs = client.get("/api/admin/documents", headers=headers).json()
    assert docs and all(d["eligible_chunks"] is None for d in docs)


def test_reindex_and_toggle_report_bm25_sync(ops):
    client, _, headers = ops
    for resp in (client.post("/api/admin/reindex", headers=headers),
                 client.patch("/api/admin/documents/d1", json={"is_active": False}, headers=headers)):
        assert resp.json()["bm25_last_synced_at"].startswith("2026-01-02") and resp.json()["bm25_chunk_count"] == 42


def _fail_rebuild(svc):
    def boom(conn):
        raise RuntimeError("[MOCK] dựng BM25 lỗi")
    svc.prepare_index = boom


@pytest.mark.parametrize("start_active", [True, False])
def test_failed_rebuild_restores_exact_chunk_flags(env, start_active):
    """d1 có sẵn chunk c3 bị loại: hoàn tác không được bật cả văn bản lên."""
    client, repo, _, svc, _ = env
    headers = auth_headers(client)
    if not start_active:
        client.patch("/api/admin/documents/d1", json={"is_active": False}, headers=headers)
    before = dict(repo.chunks)
    _fail_rebuild(svc)
    with pytest.raises(RuntimeError):
        client.patch("/api/admin/documents/d1", json={"is_active": not start_active}, headers=headers)
    assert repo.chunks == before and repo.chunks["c3"][1] is False
    assert repo.docs["d1"]["is_active"] is start_active


def test_failed_reindex_restores_drifted_flags_as_they_were(env):
    client, repo, _, svc, _ = env
    repo.chunks["c1"] = ("d1", False)  # lệch so với file: re-index sẽ đổi, lỗi thì phải trả lại đúng giá trị lệch này
    before = dict(repo.chunks)
    _fail_rebuild(svc)
    with pytest.raises(RuntimeError):
        client.post("/api/admin/reindex", headers=auth_headers(client))
    assert repo.chunks == before


def test_synced_index_only_changes_when_installed():
    installed = []
    index = SyncedIndex(lambda conn: 1 / conn, installed.append)
    install = index.prepare(2)
    assert installed == [] and index.synced_at is None  # mới dựng, chưa dùng
    install()
    first = index.synced_at
    assert installed == [0.5] and first is not None
    with pytest.raises(ZeroDivisionError):
        index.prepare(0)
    assert installed == [0.5] and index.synced_at == first


# ---------------- playground ----------------

class FakePlayground:
    def __init__(self, chunks):
        self.chunks, self.calls, self.resets = chunks, [], 0

    def retrieve(self, *args):
        self.calls.append(args)
        return PlaygroundResult(self.chunks, {"c1": ("902/QĐ-MOCK", False)}, 5.0)

    def reset(self):
        self.resets += 1


def _ask(client, headers, **body):
    return client.post("/api/admin/playground/retrieve", json={"query": " [MOCK] hỏi ", **body}, headers=headers)


def test_playground_simulates_threshold_without_llm_or_storage(env):
    client, _, _, svc, _ = env
    headers = auth_headers(client)
    svc.playground = FakePlayground([mock_chunk(dense=0.52, chunk_id="c1", noisy=True)])
    body = _ask(client, headers).json()
    assert body["pass_threshold"] is True and body["top_dense_score"] == 0.52 and body["retrieve_ms"] == 5.0
    chunk = body["chunks"][0]
    assert chunk["bi_sua_doi_boi"] == "902/QĐ-MOCK" and chunk["document_active"] is False
    assert chunk["ocr_noisy_table"] is True and chunk["text"].startswith("[901/QĐ-MOCK")
    assert svc.playground.calls == [("[MOCK] hỏi", 5, False, None)]
    assert _ask(client, headers, threshold_preview=0.6).json()["pass_threshold"] is False
    assert svc.pipeline.llm.providers[0].calls == 0 and svc.rewriter.llm.providers[0].calls == 0
    assert svc.repo.sessions == {} and svc.repo.extras == []


def test_playground_empty_result_is_blocked(env):
    client, _, _, svc, _ = env
    svc.playground = FakePlayground([])
    body = _ask(client, auth_headers(client), include_inactive=True, doc_id="d1", top_k=20).json()
    assert body["pass_threshold"] is False and body["top_dense_score"] is None and body["chunks"] == []
    assert svc.playground.calls == [("[MOCK] hỏi", 20, True, "d1")]


@pytest.mark.parametrize("body", [{"query": "  "}, {"query": "a\x00"}, {"query": "a" * 1001}, {"top_k": 0},
                                  {"top_k": 21}, {"threshold_preview": 1.1}])
def test_playground_validates_body(env, body):
    client, _, _, svc, _ = env
    svc.playground = FakePlayground([])
    assert _ask(client, auth_headers(client), **body).status_code == 422 and not svc.playground.calls


def test_reindex_resets_playground_index(env):
    client, _, _, svc, _ = env
    svc.playground = FakePlayground([])
    client.post("/api/admin/reindex", headers=auth_headers(client))
    assert svc.playground.resets == 1


def test_all_chunks_filter():
    assert AllChunksFilter().to_sql() == ("TRUE", []) and AllChunksFilter().matches({"tim_kiem_mac_dinh": False})
    one = AllChunksFilter(("d1",))
    assert one.to_sql() == ("doc_id = ANY(%s)", [["d1"]])
    assert one.matches({"doc_id": "d1"}) and not one.matches({"doc_id": "d2"})


def test_full_index_is_lazy_built_once_and_reset(monkeypatch):
    builds = []

    def slow_build(rows):
        builds.append(len(rows))
        time.sleep(0.05)
        return object()
    monkeypatch.setattr(playground_module.BM25Index, "build", slow_build)
    cursor = SimpleNamespace(description=[SimpleNamespace(name="chunk_id")], fetchall=lambda: [("c1",)])

    @contextmanager
    def connection():
        yield SimpleNamespace(execute=lambda *_: cursor)
    pg = Playground(SimpleNamespace(pool=SimpleNamespace(connection=connection)))
    assert builds == []  # khởi tạo không dựng chỉ mục
    threads = [threading.Thread(target=pg._index) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert builds == [1]
    pg.reset()
    pg._index()
    assert builds == [1, 1]

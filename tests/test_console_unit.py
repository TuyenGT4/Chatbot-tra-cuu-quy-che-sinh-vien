"""Phase 3, phần không cần DB: luồng bge-m3 dùng chung, giới hạn chat, phân quyền, luật prompt, giới hạn upload."""
import os
import sys
import threading
import time
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import make_services  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from test_admin import auth_headers, env  # noqa: E402,F401

from rag.api import rate_limit  # noqa: E402
from rag.api.chat_gate import BUSY_MESSAGE, ChatGate  # noqa: E402
from rag.api.main import create_app  # noqa: E402
from rag.api.model_worker import EmbedTimeout, ModelWorker, Priority  # noqa: E402
from rag.api.repository_admin import AdminUser  # noqa: E402
from rag.api.services import require_schema  # noqa: E402
from rag.api.upload_limit import MAX_BODY_BYTES  # noqa: E402
from rag.create_admin import create_or_reset  # noqa: E402
from rag.create_admin import main as create_admin_main
from rag.generation.prompt import DEFAULT_PROMPT_PATH, REFUSAL_MESSAGE  # noqa: E402
from rag.generation.prompt_rules import violations  # noqa: E402
from rag.ingest import INSERT_SQL  # noqa: E402
from rag.ingestion.preview import _unplaced  # noqa: E402
from rag.migrate import load_migrations  # noqa: E402

ROLES = ("viewer", "editor", "super_admin")


class GatedModel:
    dim = 2

    def __init__(self):
        self.gate = threading.Event()
        self.started = threading.Event()
        self.order = []
        self.threads = set()

    def encode(self, texts):
        self.threads.add(threading.get_ident())
        self.started.set()
        self.gate.wait(5)
        self.order.extend(texts)
        return [[0.0, 1.0] for _ in texts]

    def count_tokens(self, text):
        self.threads.add(threading.get_ident())
        return len(text)


def in_thread(call):
    out = SimpleNamespace(value=None, error=None)

    def run():
        try:
            out.value = call()
        except Exception as exc:  # noqa: BLE001
            out.error = exc
    out.thread = threading.Thread(target=run)
    out.thread.start()
    return out


# ---------------- luồng model ----------------

def test_queries_overtake_ingestion_between_chunks():
    model = GatedModel()
    worker = ModelWorker(model)
    job = in_thread(lambda: worker.view(Priority.INGESTION).encode(["n1", "n2", "n3"]))
    model.started.wait(2)
    chat = in_thread(lambda: worker.view(Priority.QUERY).encode(["hỏi"]))
    while worker._queue.qsize() < 1:
        time.sleep(0.005)
    model.gate.set()
    job.thread.join(5)
    chat.thread.join(5)
    assert model.order == ["n1", "hỏi", "n2", "n3"] and len(job.value) == 3 and len(model.threads) == 1


def test_long_parse_lets_queries_run_between_token_counts():
    model = GatedModel()
    model.gate.set()
    worker = ModelWorker(model)
    chat = []

    def parse(count):
        chat.append(in_thread(lambda: worker.view(Priority.QUERY).encode(["hỏi"])))
        while worker._queue.qsize() < 1:
            time.sleep(0.005)
        count("abc")
        return list(model.order)
    assert worker.view(Priority.EDIT).session(parse) == ["hỏi"]


def test_timeout_covers_queue_and_skips_expired_task():
    model = GatedModel()
    worker = ModelWorker(model)
    job = in_thread(lambda: worker.view(Priority.INGESTION).encode(["n1"]))
    model.started.wait(2)
    with pytest.raises(EmbedTimeout):
        worker.view(Priority.QUERY, 0.05).encode(["quá hạn"])
    model.gate.set()
    job.thread.join(5)
    assert worker.view(Priority.QUERY, 5).encode(["sau"]) and model.order == ["n1", "sau"]


def test_model_errors_reach_caller_and_thread_survives():
    model = GatedModel()
    model.gate.set()
    worker = ModelWorker(model)
    with pytest.raises(ZeroDivisionError):
        worker.run(lambda m: 1 / 0, Priority.QUERY)
    assert worker.view(Priority.QUERY).count_tokens("abc") == 3


# ---------------- chat: quá hạn nhúng, quá tải ----------------

def test_chat_reports_embed_timeout_as_sse_error(monkeypatch):
    rate_limit.limiter.reset()
    svc, repo, *_ = make_services()

    def slow(*_a, **_k):
        raise EmbedTimeout
    svc.pipeline.retriever.retrieve = slow
    with TestClient(create_app(svc)) as client:
        body = client.post("/api/chat", json={"message": "[MOCK] hỏi"}).text
    assert "event: error" in body and '"embed_timeout"' in body
    assert [m.status for ms in repo.messages.values() for m in ms] == [None, "error"]
    assert svc.chat_gate.active == 0


def test_chat_over_limit_returns_503_without_creating_session():
    rate_limit.limiter.reset()
    svc, repo, *_ = make_services()
    svc.chat_gate = ChatGate(1)
    lease = svc.chat_gate.enter()
    with TestClient(create_app(svc)) as client:
        busy = client.post("/api/chat", json={"message": "[MOCK] hỏi"})
        assert busy.status_code == 503 and busy.json()["detail"] == BUSY_MESSAGE and busy.headers["retry-after"]
        assert repo.sessions == {}
        lease.release()
        lease.release()  # trả hai lần không làm âm bộ đếm
        assert client.post("/api/chat", json={"message": "[MOCK] hỏi"}).status_code == 200
        missing = client.post("/api/chat", json={"message": "[MOCK]", "session_id": "0" * 8 + "-0000-4000-8000-" + "0" * 12})
        assert missing.status_code == 404
    assert svc.chat_gate.active == 0


# ---------------- phân quyền ----------------

VIEWER, EDITOR, SUPER = 0, 1, 2
RULES = {
    ("GET", "/api/admin/me"): VIEWER, ("GET", "/api/admin/overview"): VIEWER, ("GET", "/api/admin/logs"): VIEWER,
    ("GET", "/api/admin/logs/{message_id}"): VIEWER, ("GET", "/api/admin/documents"): VIEWER,
    ("GET", "/api/admin/chunks"): VIEWER, ("GET", "/api/admin/chunks/{chunk_id}"): VIEWER,
    ("GET", "/api/admin/audit-logs"): VIEWER, ("GET", "/api/admin/eval-reports"): VIEWER,
    ("GET", "/api/admin/sessions/stats"): VIEWER, ("GET", "/api/admin/prompts"): VIEWER,
    ("GET", "/api/admin/ingestion/jobs"): VIEWER, ("GET", "/api/admin/ingestion/jobs/{job_id}"): VIEWER,
    ("GET", "/api/admin/system/health"): VIEWER, ("POST", "/api/admin/playground/retrieve"): VIEWER,
    ("POST", "/api/admin/sessions/cleanup"): VIEWER,  # chạy thử; xóa thật kiểm tra riêng bên dưới
    ("PATCH", "/api/admin/documents/{doc_id}"): EDITOR, ("POST", "/api/admin/reindex"): EDITOR,
    ("PATCH", "/api/admin/chunks/{chunk_id}"): EDITOR, ("POST", "/api/admin/flywheel/export-golden"): EDITOR,
    ("POST", "/api/admin/ingestion/preview"): EDITOR, ("POST", "/api/admin/ingestion/jobs"): EDITOR,
    ("POST", "/api/admin/ingestion/jobs/{job_id}/cancel"): EDITOR, ("POST", "/api/admin/playground/chat"): EDITOR,
    ("POST", "/api/admin/prompts/{prompt_key}"): SUPER,
    ("POST", "/api/admin/prompts/{prompt_key}/rollback/{version}"): SUPER,
    ("GET", "/api/admin/users"): SUPER, ("POST", "/api/admin/users"): SUPER,
    ("PATCH", "/api/admin/users/{username}"): SUPER,
}
VALID = {
    "/api/admin/sessions/cleanup": {"json": {"older_than_days": 30, "dry_run": True}},
    "/api/admin/playground/chat": {"json": {"query": "[MOCK] hỏi"}},
    "/api/admin/playground/retrieve": {"json": {"query": "[MOCK] hỏi"}},
    "/api/admin/documents/{doc_id}": {"json": {"is_active": True}},
    "/api/admin/chunks/{chunk_id}": {"json": {"updated_at": "2026-01-01T00:00:00Z", "ocr_noisy_table": True}},
    "/api/admin/flywheel/export-golden": {"json": {"message_id": 1, "expected_chunk_ids": ["c1"], "category": "tinh_huong"}},
    "/api/admin/prompts/{prompt_key}": {"json": {"content": "x", "change_note": "x", "expected_active_version": 1}},
    "/api/admin/prompts/{prompt_key}/rollback/{version}": {"json": {"expected_active_version": 1}},
    "/api/admin/users": {"json": {"username": "mock", "password": "mock-mat-khau", "role": "viewer"}},
    "/api/admin/users/{username}": {"json": {"role": "viewer"}},
    "/api/admin/ingestion/preview": {"data": {"metadata": "{}"}},
    "/api/admin/ingestion/jobs": {"data": {"metadata": "{}", "digest": "0" * 64}},
}


def test_rule_table_covers_every_admin_route(env):
    client, *_ = env
    paths = client.get("/openapi.json").json()["paths"]
    actual = {(m.upper(), p) for p, ops in paths.items() if p.startswith("/api/admin/") for m in ops}
    assert actual - {("POST", "/api/admin/login")} == set(RULES)


@pytest.mark.parametrize("role", ROLES)
def test_every_route_enforces_minimum_role(env, role):
    client, repo, _, svc, _ = env
    svc.ops = None  # route qua được bước phân quyền thì trả 503 "chưa bật"
    headers = auth_headers(client)
    repo.users["admin"] = AdminUser(1, "admin", "x", True, role)  # đổi quyền sau khi đã có token: áp dụng ngay
    assert client.get("/api/admin/me", headers=headers).json() == {"username": "admin", "role": role}
    for (method, path), minimum in RULES.items():
        rate_limit.limiter.reset()
        url = path.format(message_id=1, chunk_id="c", job_id="0" * 8 + "-0000-4000-8000-" + "0" * 12, doc_id="d1",
                          prompt_key="system_prompt", version=1, username="admin")
        status = client.request(method, url, headers=headers, **(VALID.get(path, {}) if method != "GET" else {})).status_code
        allowed = ROLES.index(role) >= minimum
        assert (status != 403) == allowed, (role, method, path, status)
        assert status != 401


def test_only_super_admin_can_really_delete_sessions(env):
    client, repo, _, svc, _ = env
    svc.governance = SimpleNamespace(
        preview_cleanup=lambda d: SimpleNamespace(sessions=1, messages=2),
        cleanup=lambda d, n, actor: SimpleNamespace(sessions=n, messages=2))
    headers = auth_headers(client)
    body = {"older_than_days": 30, "dry_run": False, "expected_sessions": 1}
    for role, status in (("viewer", 403), ("editor", 403), ("super_admin", 200)):
        repo.users["admin"] = AdminUser(1, "admin", "x", True, role)
        assert client.post("/api/admin/sessions/cleanup", headers=headers, json=body).status_code == status
        dry = client.post("/api/admin/sessions/cleanup", headers=headers, json={**body, "dry_run": True, "expected_sessions": None})
        assert dry.status_code == 200


def test_create_admin_role(env, capsys):
    _, repo, *_ = env
    assert create_or_reset(repo, "xem", "mock-mat-khau", False, "viewer") == "created" and repo.users["xem"].role == "viewer"
    create_or_reset(repo, "chu", "mock-mat-khau", False)
    assert repo.users["chu"].role == "super_admin"
    with pytest.raises(SystemExit):
        create_admin_main(["--username", "xem", "--reset", "--role", "editor"])


# ---------------- luật prompt ----------------

def codes(key, content):
    return [r.code for r in violations(key, content)]


def test_prompt_rules():
    current = DEFAULT_PROMPT_PATH.read_text(encoding="utf-8")
    assert codes("system_prompt", current) == []
    assert codes("system_prompt", current.replace("{{REFUSAL_MESSAGE}}", REFUSAL_MESSAGE)) == []
    assert codes("system_prompt", current.replace("{{REFUSAL_MESSAGE}}", "Tôi không biết")) == ["refusal"]
    assert codes("system_prompt", current.replace("[Số QĐ - ", "(")) == ["citation"]
    assert codes("system_prompt", current + "{{LA}}") == ["placeholder"]
    assert codes("query_rewrite", "  ") == ["not_empty"] and codes("query_rewrite", "[MOCK] viết lại") == []
    assert codes("query_rewrite", "a" * 20_001) == ["length"]


def test_playground_chat_rejects_unsafe_draft_and_saves_nothing(env):
    client, _, _, svc, _ = env
    headers = auth_headers(client)
    answer = svc.pipeline.llm
    bad = client.post("/api/admin/playground/chat", headers=headers, json={"query": "[MOCK]", "prompt_override": "x"})
    assert bad.status_code == 422 and bad.json()["detail"]["rules"] == ["refusal", "citation"]
    draft = DEFAULT_PROMPT_PATH.read_text(encoding="utf-8") + "\n[MOCK] bản nháp"
    seen = []
    generate = answer.generate
    answer.generate = lambda system, user: seen.append(system) or generate(system, user)
    ok = client.post("/api/admin/playground/chat", headers=headers, json={"query": "[MOCK] hỏi", "prompt_override": draft})
    assert ok.status_code == 200 and ok.json()["status"] == "answered" and ok.json()["prompt_version"] is None
    assert seen[0].endswith("[MOCK] bản nháp") and "{{" not in seen[0]
    assert svc.repo.sessions == {} and svc.repo.extras == []


def test_playground_embed_timeout_is_504(env):
    client, _, _, svc, _ = env

    def slow(*_a, **_k):
        raise EmbedTimeout
    svc.playground = SimpleNamespace(retrieve=slow)
    resp = client.post("/api/admin/playground/retrieve", headers=auth_headers(client), json={"query": "[MOCK] hỏi"})
    assert resp.status_code == 504 and isinstance(resp.json()["detail"], str)


def test_playground_chat_shares_gate_and_rate_limit(env, monkeypatch):
    client, _, _, svc, _ = env
    headers = auth_headers(client)
    svc.chat_gate = ChatGate(1)
    with svc.chat_gate.enter():
        assert client.post("/api/admin/playground/chat", headers=headers, json={"query": "[MOCK]"}).status_code == 503
    monkeypatch.setattr(rate_limit.get_settings(), "rate_limit_chat", "2/minute")
    rate_limit.limiter.reset()
    assert client.post("/api/chat", json={"message": "[MOCK]"}).status_code == 200
    assert client.post("/api/admin/playground/chat", headers=headers, json={"query": "[MOCK]"}).status_code == 200
    assert client.post("/api/chat", json={"message": "[MOCK]"}).status_code == 429


# ---------------- giới hạn tần suất, upload ----------------

def test_rate_limit_backend_selection_and_redis_fallback():
    from fastapi import FastAPI, Request
    from slowapi.errors import RateLimitExceeded

    assert rate_limit.backend_name(rate_limit.build_limiter("  ")) == "memory"
    lim = rate_limit.build_limiter("redis://127.0.0.1:1/0")  # không có Redis ở cổng này
    assert rate_limit.backend_name(lim) == "redis"
    app = FastAPI()
    app.state.limiter = lim
    app.add_exception_handler(RateLimitExceeded, rate_limit.rate_limit_handler)

    @app.get("/x")
    @lim.limit("2/minute")
    def x(request: Request):
        return {}
    with TestClient(app) as client:
        assert [client.get("/x").status_code for _ in range(3)] == [200, 200, 429]
    assert rate_limit.backend_name(lim) == "memory_fallback"


def test_oversized_body_is_413_before_parsing(env):
    client, *_ = env
    headers = auth_headers(client)
    big = client.post("/api/admin/ingestion/preview", headers=headers, content=b"x" * (MAX_BODY_BYTES + 1))
    assert big.status_code == 413 and "MB" in big.json()["detail"]

    def stream():
        yield b'--b\r\nContent-Disposition: form-data; name="file"; filename="a.txt"\r\n\r\n'
        for _ in range(17):
            yield b"x" * (1024 * 1024)
    chunked = client.post("/api/admin/ingestion/preview", content=stream(),
                          headers={**headers, "Content-Type": "multipart/form-data; boundary=b"})
    assert chunked.status_code == 413


def test_upload_without_valid_token_is_401_before_the_body_is_read(env):
    client, *_ = env
    for headers in ({}, {"Authorization": "Bearer mock.sai.token"}, {"Authorization": "Basic x"}):
        reply = client.post("/api/admin/ingestion/preview", headers=headers, content=b"x" * (MAX_BODY_BYTES + 1))
        assert reply.status_code == 401 and reply.headers["WWW-Authenticate"] == "Bearer"
    # Token đúng thì đi tiếp tới kiểm tra dung lượng
    assert client.post("/api/admin/ingestion/preview", headers=auth_headers(client),
                       content=b"x" * (MAX_BODY_BYTES + 1)).status_code == 413


def test_startup_names_missing_migrations():
    class Conn:
        def __init__(self, versions):
            self.rows = [(v, "") for v in versions]

        def execute(self, sql):
            return SimpleNamespace(fetchone=lambda: ("schema_migrations",), fetchall=lambda: self.rows)
    versions = [m.version for m in load_migrations()]
    require_schema(Conn(versions))
    with pytest.raises(RuntimeError, match="0007_ingestion_prompts_rbac.sql.*rag.migrate up"):
        require_schema(Conn(versions[:6]))


def test_unplaced_lines_are_found_in_any_order_and_fast_on_large_text():
    chunks = [{"text": "MOCK một\nMOCK hai"}, {"text": "MOCK ba"}]
    items = [("PAGE", 1), (1, "MOCK ba."), (1, "MOCK  một"), (1, "MOCK sót"), (1, "...")]
    assert _unplaced(items, chunks) == ["MOCK sót"]

    lines = [f"MOCK dòng {i} " + "x" * 25 for i in range(50_000)]
    started = time.perf_counter()
    assert _unplaced([(1, ln) for ln in lines], [{"text": "\n".join(lines)}]) == []
    assert time.perf_counter() - started < 5  # tìm lại từ đầu cho từng dòng mất hàng chục giây


def test_file_ingest_sql_ignores_console_columns():
    assert "source_search_flag" not in INSERT_SQL

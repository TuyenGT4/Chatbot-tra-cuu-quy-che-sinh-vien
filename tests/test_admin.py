"""Test xác thực JWT + API quản trị GĐ5 bằng TestClient và kho giả trong bộ nhớ (không cần DB/bge-m3/Gemini).

Dữ liệu chỉ là [MOCK]; JWT_SECRET trong test là chuỗi giả, không phải khóa thật (RULES.md §1, security.md).
"""
import json
import os
import sys
import time
from contextlib import contextmanager
from datetime import UTC, datetime

import jwt
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import make_services  # noqa: E402

from rag.api import admin_service  # noqa: E402
from rag.api.auth import ALGORITHM, AUDIENCE, ISSUER, create_token, hash_password  # noqa: E402
from rag.api.main import create_app  # noqa: E402
from rag.api.rate_limit import limiter  # noqa: E402
from rag.api.repository_admin import AdminDocument, AdminUser, LogEntry  # noqa: E402
from rag.api.repository_ops import LogPage  # noqa: E402
from rag.config import get_settings  # noqa: E402
from rag.create_admin import AdminInputError, create_or_reset, validate  # noqa: E402

TEST_SECRET = "[MOCK]-khoa-jwt-chi-dung-trong-test-0123456789-0123456789-0123456789"  # >= 64 byte: tránh InsecureKeyLengthWarning của PyJWT khi test ký thử HS512
TEST_PASSWORD = "[MOCK]-mat-khau-test-1"
PASSWORD_HASH = hash_password(TEST_PASSWORD)
NOW = datetime(2026, 1, 1, tzinfo=UTC)


class MemoryAdminRepository:
    def __init__(self, chunks, documents):
        self.users = {"admin": AdminUser(1, "admin", PASSWORD_HASH, True)}
        self.docs = {d: {"is_active": a, "title": f"[MOCK] văn bản {d}"} for d, a in documents.items()}
        self.chunks = dict(chunks)  # chunk_id -> (doc_id, tim_kiem_mac_dinh)
        self.logins = 0
        self.conn = None
        self.manual = {}  # chunk_id -> (doc_id, lựa chọn của admin)
        self.source = {}  # chunk_id -> (doc_id, cờ gốc) của văn bản nạp qua trang quản trị
        self.audits = []
        self.logs = [LogEntry(2, NOW, "[MOCK] câu hỏi 2", "answered", 0.7, "fake"),
                     LogEntry(1, NOW, "[MOCK] câu hỏi 1", "refused_threshold", 0.3, None)]

    def get_user(self, username):
        return self.users.get(username)

    def touch_login(self, user_id):
        self.logins += 1

    def source_flags(self):
        return dict(self.source)

    def create_user(self, username, password_hash, role="super_admin"):
        self.users[username] = AdminUser(len(self.users) + 1, username, password_hash, True, role)

    def set_password(self, username, password_hash):
        u = self.users.get(username)
        if not u:
            return False
        self.users[username] = AdminUser(u.id, u.username, password_hash, u.is_active, u.role)
        return True

    def list_documents(self):
        out = []
        for doc_id, d in self.docs.items():
            mine = [f for c, f in self.chunks.values() if c == doc_id]
            out.append(AdminDocument(doc_id, f"[MOCK] {doc_id}", d["title"], None, None, d["is_active"],
                                     len(mine), sum(mine)))
        return out

    @contextmanager
    def transaction(self):
        """Như giao dịch thật: lỗi bên trong thì trả lại đúng trạng thái cũ."""
        saved = ({k: dict(v) for k, v in self.docs.items()}, dict(self.chunks), list(self.audits))
        try:
            yield self
        except BaseException:
            self.docs, self.chunks, self.audits = saved
            raise

    def set_document_active(self, doc_id, is_active):
        if doc_id not in self.docs:
            return None
        before = self.docs[doc_id]["is_active"]
        self.docs[doc_id]["is_active"] = is_active
        return before

    def inactive_doc_ids(self):
        return {d for d, v in self.docs.items() if not v["is_active"]}

    def manual_flags(self):
        return dict(self.manual)

    def search_flags(self):
        return {cid: flag for cid, (_, flag) in self.chunks.items()}

    def searchable_in_inactive_docs(self):
        inactive = self.inactive_doc_ids()
        return {cid for cid, (doc_id, flag) in self.chunks.items() if flag and doc_id in inactive}

    def apply_search_flags(self, flags):
        for cid, flag in flags.items():
            self.chunks[cid] = (self.chunks[cid][0], flag)

    def audit(self, actor, entry):
        self.audits.append((actor, entry))

    def recent_logs(self, limit):
        return self.logs[:limit]


class MemoryOpsRepository:
    """Nhật ký giả: ghi lại bộ lọc nhận được để test kiểm tra phần HTTP."""

    def __init__(self, admin_repo):
        self.admin_repo = admin_repo
        self.filters = []

    def search_logs(self, flt, primary_provider):
        self.filters.append(flt)
        return LogPage(self.admin_repo.recent_logs(flt.limit), len(self.admin_repo.logs))


# File chunks.jsonl giả: d1 có 2 chunk tìm được + 1 chunk bị loại sẵn (cờ gốc False); d2 có 1 chunk; c9 chưa có trong DB
FILE_CHUNKS = [
    {"chunk_id": "c1", "doc_id": "d1", "tim_kiem_mac_dinh": True},
    {"chunk_id": "c2", "doc_id": "d1", "tim_kiem_mac_dinh": True},
    {"chunk_id": "c3", "doc_id": "d1", "tim_kiem_mac_dinh": False},
    {"chunk_id": "c4", "doc_id": "d2", "tim_kiem_mac_dinh": True},
    {"chunk_id": "c9", "doc_id": "d2", "tim_kiem_mac_dinh": True},
]


@pytest.fixture
def env(tmp_path, monkeypatch):
    chunks_file = tmp_path / "chunks.jsonl"
    chunks_file.write_text("\n".join(json.dumps(c) for c in FILE_CHUNKS), encoding="utf-8")
    monkeypatch.setenv("JWT_SECRET", TEST_SECRET)
    monkeypatch.setenv("CHUNKS_PATH", str(chunks_file))
    for key in ("RATE_LIMIT_LOGIN", "RATE_LIMIT_DEFAULT", "RATE_LIMIT_CHAT", "JWT_EXPIRE_MINUTES"):
        monkeypatch.delenv(key, raising=False)
    get_settings.cache_clear()
    limiter.reset()
    svc, *_ = make_services()
    repo = MemoryAdminRepository({"c1": ("d1", True), "c2": ("d1", True), "c3": ("d1", False), "c4": ("d2", True)},
                                 {"d1": True, "d2": True})
    svc.admin = repo
    svc.ops = MemoryOpsRepository(repo)
    rebuilds = []
    svc.prepare_index = lambda conn: lambda: rebuilds.append(1)  # ghi khi chỉ mục mới được đưa vào dùng
    with TestClient(create_app(svc)) as client:
        yield client, repo, rebuilds, svc, chunks_file
    get_settings.cache_clear()
    limiter.reset()


def login(client, password=TEST_PASSWORD, username="admin"):
    return client.post("/api/admin/login", json={"username": username, "password": password})


def auth_headers(client):
    return {"Authorization": f"Bearer {login(client).json()['access_token']}"}


# ---------------- đăng nhập ----------------

def test_login_success_returns_token_and_updates_last_login(env):
    client, repo, *_ = env
    resp = login(client)
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer" and body["username"] == "admin" and body["expires_in"] == 3600
    claims = jwt.decode(body["access_token"], TEST_SECRET, algorithms=[ALGORITHM], audience=AUDIENCE, issuer=ISSUER)
    assert claims["sub"] == "admin" and claims["exp"] - claims["iat"] == 3600
    assert repo.logins == 1


def test_login_rejects_wrong_password_unknown_user_and_inactive_user(env):
    client, repo, *_ = env
    assert login(client, password="[MOCK] sai").status_code == 401
    assert login(client, username="khong-ton-tai").status_code == 401
    repo.users["admin"] = AdminUser(1, "admin", PASSWORD_HASH, False)
    assert login(client).status_code == 401
    assert repo.logins == 0


def test_login_error_message_does_not_reveal_which_part_was_wrong(env):
    client, *_ = env
    a = login(client, password="[MOCK] sai").json()["detail"]
    b = login(client, username="khong-ton-tai").json()["detail"]
    assert a == b


def test_login_503_when_secret_not_configured(env, monkeypatch):
    client, *_ = env
    monkeypatch.setenv("JWT_SECRET", "ngan")
    get_settings.cache_clear()
    assert login(client).status_code == 503
    assert client.get("/api/admin/documents").status_code in (401, 503)


def test_login_is_rate_limited(env, monkeypatch):
    client, *_ = env
    monkeypatch.setenv("RATE_LIMIT_LOGIN", "2/minute")
    get_settings.cache_clear()
    assert login(client, password="[MOCK] sai").status_code == 401
    assert login(client, password="[MOCK] sai").status_code == 401
    assert login(client, password="[MOCK] sai").status_code == 429


def test_login_validates_body(env):
    client, *_ = env
    assert client.post("/api/admin/login", json={"username": "", "password": "x"}).status_code == 422
    assert client.post("/api/admin/login", json={}).status_code == 422


# ---------------- bảo vệ endpoint ----------------

PROTECTED = [("get", "/api/admin/documents"), ("get", "/api/admin/logs"), ("post", "/api/admin/reindex"),
             ("patch", "/api/admin/documents/d1"), ("get", "/api/admin/chunks"), ("get", "/api/admin/chunks/d%231"),
             ("patch", "/api/admin/chunks/d%231"), ("get", "/api/admin/audit-logs"),
             ("post", "/api/admin/flywheel/export-golden"), ("get", "/api/admin/eval-reports"),
             ("get", "/api/admin/sessions/stats"), ("post", "/api/admin/sessions/cleanup")]


@pytest.mark.parametrize("method,path", PROTECTED)
def test_admin_endpoints_require_token(env, method, path):
    client, *_ = env
    kwargs = {"json": {"is_active": False}} if method == "patch" else {}
    resp = getattr(client, method)(path, **kwargs)
    assert resp.status_code == 401 and resp.headers["www-authenticate"] == "Bearer"


def _forged(**override):
    claims = {"sub": "admin", "iat": int(time.time()), "exp": int(time.time()) + 600, "iss": ISSUER, "aud": AUDIENCE}
    claims.update(override)
    return claims


@pytest.mark.parametrize("token", [
    "khong-phai-jwt",
    jwt.encode(_forged(), "[MOCK]-khoa-sai-0123456789-0123456789-xx", algorithm="HS256"),
    jwt.encode(_forged(exp=int(time.time()) - 10), TEST_SECRET, algorithm="HS256"),
    jwt.encode(_forged(aud="khac"), TEST_SECRET, algorithm="HS256"),
    jwt.encode(_forged(iss="khac"), TEST_SECRET, algorithm="HS256"),
    jwt.encode({k: v for k, v in _forged().items() if k != "exp"}, TEST_SECRET, algorithm="HS256"),
    jwt.encode(_forged(), TEST_SECRET, algorithm="HS512"),
    jwt.encode(_forged(), key=None, algorithm="none"),
])
def test_invalid_tokens_are_rejected(env, token):
    client, *_ = env
    resp = client.get("/api/admin/documents", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


def test_token_of_deactivated_or_deleted_user_is_rejected(env):
    client, repo, *_ = env
    headers = auth_headers(client)
    assert client.get("/api/admin/documents", headers=headers).status_code == 200
    repo.users["admin"] = AdminUser(1, "admin", PASSWORD_HASH, False)
    assert client.get("/api/admin/documents", headers=headers).status_code == 401
    del repo.users["admin"]
    assert client.get("/api/admin/documents", headers=headers).status_code == 401


def test_admin_disabled_without_repository_returns_503(env):
    client, _, _, svc, _ = env
    svc.admin = None
    token, _ = create_token("admin")
    assert client.get("/api/admin/documents", headers={"Authorization": f"Bearer {token}"}).status_code == 503


# ---------------- văn bản, bật/tắt, re-index ----------------

def test_list_documents_reports_chunk_counts(env):
    client, *_ = env
    docs = {d["doc_id"]: d for d in client.get("/api/admin/documents", headers=auth_headers(client)).json()}
    assert docs["d1"]["n_chunks"] == 3 and docs["d1"]["n_searchable"] == 2 and docs["d1"]["is_active"] is True
    assert docs["d2"]["n_chunks"] == 1 and docs["d2"]["n_searchable"] == 1


def test_disable_document_clears_search_flags_and_rebuilds_index(env):
    client, repo, rebuilds, *_ = env
    resp = client.patch("/api/admin/documents/d1", json={"is_active": False}, headers=auth_headers(client))
    assert resp.status_code == 200
    assert resp.json() == {"file_chunks": 5, "missing_in_db": 1, "changed": 2, "searchable": 1}
    assert repo.chunks["c1"][1] is False and repo.chunks["c2"][1] is False and repo.chunks["c4"][1] is True
    assert repo.docs["d1"]["is_active"] is False
    assert len(rebuilds) == 1


def test_disable_document_also_hides_chunks_missing_from_file(env):
    client, repo, *_ = env
    headers = auth_headers(client)
    repo.chunks["mo_coi"] = ("d1", True)  # còn trong DB, không còn trong chunks.jsonl
    client.patch("/api/admin/documents/d1", json={"is_active": False}, headers=headers)
    assert repo.chunks["mo_coi"] == ("d1", False)
    client.patch("/api/admin/documents/d1", json={"is_active": True}, headers=headers)
    assert repo.chunks["mo_coi"] == ("d1", False)  # bật lại cũng không làm lộ bản cũ


def test_reenable_document_restores_original_flags_not_blanket_true(env):
    client, repo, rebuilds, *_ = env
    headers = auth_headers(client)
    client.patch("/api/admin/documents/d1", json={"is_active": False}, headers=headers)
    resp = client.patch("/api/admin/documents/d1", json={"is_active": True}, headers=headers)
    assert resp.status_code == 200 and resp.json()["changed"] == 2
    assert repo.chunks["c1"][1] is True and repo.chunks["c2"][1] is True
    assert repo.chunks["c3"][1] is False  # chunk vốn bị loại (cờ gốc False) không được lộ ra khi bật lại
    assert len(rebuilds) == 2


def test_toggle_unknown_document_returns_404_without_rebuild(env):
    client, _, rebuilds, *_ = env
    resp = client.patch("/api/admin/documents/khong-co", json={"is_active": False}, headers=auth_headers(client))
    assert resp.status_code == 404 and not rebuilds


def test_toggle_validates_body(env):
    client, *_ = env
    resp = client.patch("/api/admin/documents/d1", json={}, headers=auth_headers(client))
    assert resp.status_code == 422


def test_reindex_syncs_flags_from_file_and_reports_missing(env):
    client, repo, rebuilds, *_ = env
    repo.chunks["c1"] = ("d1", False)  # lệch so với file
    repo.chunks["c3"] = ("d1", True)   # lệch: file nói False
    resp = client.post("/api/admin/reindex", headers=auth_headers(client))
    assert resp.status_code == 200
    assert resp.json() == {"file_chunks": 5, "missing_in_db": 1, "changed": 2, "searchable": 3}
    assert repo.chunks["c1"][1] is True and repo.chunks["c3"][1] is False
    assert len(rebuilds) == 1


def test_reindex_respects_inactive_documents(env):
    client, repo, *_ = env
    repo.docs["d2"]["is_active"] = False
    resp = client.post("/api/admin/reindex", headers=auth_headers(client))
    assert resp.json()["searchable"] == 2 and repo.chunks["c4"][1] is False


def test_missing_or_corrupt_chunks_file_gives_friendly_500_without_changes(env):
    client, repo, rebuilds, _, chunks_file = env
    headers = auth_headers(client)
    chunks_file.write_text("{không phải json", encoding="utf-8")
    resp = client.patch("/api/admin/documents/d1", json={"is_active": False}, headers=headers)
    assert resp.status_code == 500 and "chunks.jsonl" in resp.json()["detail"]
    assert repo.docs["d1"]["is_active"] is True and not rebuilds  # không để trạng thái nửa vời
    chunks_file.unlink()
    assert client.post("/api/admin/reindex", headers=headers).status_code == 500


def test_logs_endpoint_limits_and_validates(env):
    client, *_ = env
    headers = auth_headers(client)
    rows = client.get("/api/admin/logs?limit=1", headers=headers).json()
    assert len(rows) == 1 and rows[0]["question"] == "[MOCK] câu hỏi 2" and rows[0]["status"] == "answered"
    assert client.get("/api/admin/logs?limit=0", headers=headers).status_code == 422
    assert client.get("/api/admin/logs?limit=201", headers=headers).status_code == 422


def test_public_endpoints_still_work_without_token(env):
    client, *_ = env
    assert client.get("/health").status_code == 200
    assert client.post("/api/sessions").status_code == 201


# ---------------- tiện ích & CLI tạo admin ----------------

def test_desired_flags_combines_file_flag_and_active_state():
    flags = admin_service.desired_flags(FILE_CHUNKS, {"d2"})
    assert flags == {"c1": True, "c2": True, "c3": False, "c4": False, "c9": False}


def test_create_admin_validates_input():
    with pytest.raises(AdminInputError):
        validate("a", "mat-khau-du-dai-1")
    with pytest.raises(AdminInputError):
        validate("admin", "ngan")
    validate("admin", "mat-khau-du-dai-1")


def test_create_admin_creates_then_requires_reset_flag():
    repo = MemoryAdminRepository({}, {})
    del repo.users["admin"]
    assert create_or_reset(repo, "quantri", TEST_PASSWORD, reset=False) == "created"
    assert repo.users["quantri"].password_hash != TEST_PASSWORD  # chỉ lưu băm
    with pytest.raises(AdminInputError):
        create_or_reset(repo, "quantri", TEST_PASSWORD, reset=False)
    old = repo.users["quantri"].password_hash
    assert create_or_reset(repo, "quantri", "[MOCK]-mat-khau-moi-2", reset=True) == "reset"
    assert repo.users["quantri"].password_hash != old
    with pytest.raises(AdminInputError):
        create_or_reset(repo, "chua-co", TEST_PASSWORD, reset=True)


def test_set_document_active_queries_existing_chunks_once(env):
    client, repo, *_ = env
    calls = []
    original = repo.search_flags
    repo.search_flags = lambda: calls.append(1) or original()
    client.patch("/api/admin/documents/d1", json={"is_active": False}, headers=auth_headers(client))
    assert len(calls) == 1  # không truy vấn lại theo từng chunk


def test_failed_sync_restores_previous_active_state(env):
    client, repo, rebuilds, *_ = env
    headers = auth_headers(client)

    def boom(conn):
        raise RuntimeError("[MOCK] dựng BM25 lỗi")
    env[3].prepare_index = boom
    with pytest.raises(RuntimeError):
        client.patch("/api/admin/documents/d1", json={"is_active": False}, headers=headers)
    assert repo.docs["d1"]["is_active"] is True  # hoàn lại, documents không lệch với cờ chunk
    assert repo.audits == []  # không có vết cho thao tác không xảy ra


def test_disabling_every_document_is_allowed(env):
    client, repo, *_ = env
    headers = auth_headers(client)
    client.patch("/api/admin/documents/d1", json={"is_active": False}, headers=headers)
    resp = client.patch("/api/admin/documents/d2", json={"is_active": False}, headers=headers)
    assert resp.status_code == 200 and resp.json()["searchable"] == 0


def test_create_admin_reports_duplicate_race_cleanly():
    class UniqueViolation(Exception):
        pass

    class Racy(MemoryAdminRepository):
        def create_user(self, username, password_hash, role):
            raise UniqueViolation()

    repo = Racy({}, {})
    del repo.users["admin"]
    with pytest.raises(AdminInputError, match="đã tồn tại"):
        create_or_reset(repo, "quantri", TEST_PASSWORD, reset=False)

"""Test CORS cho chat widget nhúng (CORS_ORIGINS). Dịch vụ giả, không cần DB hay Gemini."""
import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import make_services  # noqa: E402

from rag.api.main import create_app  # noqa: E402
from rag.api.rate_limit import limiter  # noqa: E402
from rag.config import Settings, get_settings  # noqa: E402

DEV_ORIGIN = "http://localhost:5173"
OTHER_ORIGIN = "http://mock-origin.test"
ALLOW_ORIGIN = "access-control-allow-origin"


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    # Đặt đúng giá trị mặc định thay vì xóa biến: .env của máy dev có thể tự khai báo CORS_ORIGINS
    monkeypatch.setenv("CORS_ORIGINS", Settings.model_fields["cors_origins"].default)
    monkeypatch.delenv("RATE_LIMIT_CHAT", raising=False)
    get_settings.cache_clear()
    limiter.reset()
    yield
    get_settings.cache_clear()
    limiter.reset()


def client_for():
    return TestClient(create_app(make_services()[0]))


def preflight(client, origin, method="POST", headers="content-type"):
    return client.options("/api/chat", headers={
        "Origin": origin, "Access-Control-Request-Method": method, "Access-Control-Request-Headers": headers,
    })


@pytest.mark.parametrize("origin", [
    "http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8080", "http://127.0.0.1:8080",
])
def test_preflight_allows_default_dev_origins(origin):
    with client_for() as c:
        r = preflight(c, origin)
    assert r.status_code == 200
    assert r.headers[ALLOW_ORIGIN] == origin
    assert "POST" in r.headers["access-control-allow-methods"]
    assert "content-type" in r.headers["access-control-allow-headers"].lower()
    assert "access-control-allow-credentials" not in r.headers


def test_preflight_rejects_unknown_origin_and_admin_headers():
    with client_for() as c:
        unknown = preflight(c, OTHER_ORIGIN)
        admin = preflight(c, DEV_ORIGIN, headers="authorization")
    assert unknown.status_code == 400 and ALLOW_ORIGIN not in unknown.headers
    assert admin.status_code == 400  # API quản trị không mở cho trang khác origin


def test_chat_stream_has_cors_header():
    with client_for() as c:
        r = c.post("/api/chat", json={"message": "[MOCK] câu hỏi"}, headers={"Origin": DEV_ORIGIN})
    assert r.status_code == 200 and "event: done" in r.text
    assert r.headers[ALLOW_ORIGIN] == DEV_ORIGIN


def test_unknown_origin_gets_no_cors_header():
    with client_for() as c:
        r = c.get("/health", headers={"Origin": OTHER_ORIGIN})
    assert r.status_code == 200 and ALLOW_ORIGIN not in r.headers


def test_rate_limited_response_is_readable_cross_origin(monkeypatch):
    """Thiếu header CORS ở 429 thì trình duyệt chỉ báo lỗi mạng, widget không hiện được thông báo."""
    monkeypatch.setenv("RATE_LIMIT_CHAT", "1/minute")
    get_settings.cache_clear()
    with client_for() as c:
        responses = [c.post("/api/chat", json={"message": "[MOCK] a"}, headers={"Origin": DEV_ORIGIN})
                     for _ in range(2)]
    assert responses[1].status_code == 429
    assert responses[1].headers[ALLOW_ORIGIN] == DEV_ORIGIN
    assert "retry-after" in responses[1].headers["access-control-expose-headers"].lower()


def test_origins_read_from_env_and_normalized(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", f" {OTHER_ORIGIN}/ , ,https://b.test")
    get_settings.cache_clear()
    assert get_settings().cors_origin_list == [OTHER_ORIGIN, "https://b.test"]
    with client_for() as c:
        assert preflight(c, OTHER_ORIGIN).headers[ALLOW_ORIGIN] == OTHER_ORIGIN
        assert preflight(c, DEV_ORIGIN).status_code == 400

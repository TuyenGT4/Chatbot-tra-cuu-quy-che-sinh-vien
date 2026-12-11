"""Test client quản trị và trang Streamlit quản trị (AppTest) với API giả trong bộ nhớ. Văn bản [MOCK]."""
import os
import sys
from pathlib import Path

import pytest
import streamlit as st
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

sys.path.insert(0, os.path.dirname(__file__))

from test_admin import TEST_PASSWORD, env  # noqa: E402,F401  (fixture `env` dùng chung với test_admin)

from rag.api.repository_admin import AdminUser  # noqa: E402
from rag.ui import admin_client  # noqa: E402
from rag.ui.admin_client import AdminAPIClient, SessionExpired  # noqa: E402
from rag.ui.api_client import APIError  # noqa: E402

APP_PATH = str(Path(__file__).resolve().parent.parent / "ui" / "admin_app.py")


def client_for(env):
    return AdminAPIClient(base_url="http://testserver", client=env[0])


# ---------------- AdminAPIClient ----------------

def test_client_login_then_calls_protected_endpoints(env):
    api = client_for(env)
    assert api.login("admin", TEST_PASSWORD)["username"] == "admin" and api.token
    assert {d["doc_id"] for d in api.documents()} == {"d1", "d2"}
    assert api.logs(1)[0]["question"] == "[MOCK] câu hỏi 2"
    assert api.reindex()["file_chunks"] == 5
    assert api.set_document_active("d1", False)["changed"] == 2


def test_client_wrong_password_raises_api_error_without_token(env):
    api = client_for(env)
    with pytest.raises(APIError) as exc:
        api.login("admin", "[MOCK] sai")
    assert exc.value.status_code == 401 and api.token is None


def test_client_requires_login_before_protected_calls(env):
    with pytest.raises(SessionExpired):
        client_for(env).documents()


def test_client_expired_token_clears_it_and_raises_session_expired(env):
    api = client_for(env)
    api.login("admin", TEST_PASSWORD)
    env[1].users["admin"] = AdminUser(1, "admin", env[1].users["admin"].password_hash, False)
    with pytest.raises(SessionExpired):
        api.documents()
    assert api.token is None


def test_client_surfaces_server_error_message(env):
    api = client_for(env)
    api.login("admin", TEST_PASSWORD)
    env[4].unlink()  # xóa chunks.jsonl
    with pytest.raises(APIError) as exc:
        api.reindex()
    assert exc.value.status_code == 500 and "chunks.jsonl" in exc.value.message


# ---------------- trang Streamlit ----------------

@pytest.fixture
def admin_app(env, monkeypatch):
    original_init = AdminAPIClient.__init__

    def patched(self, base_url=None, client=None, token=None):
        original_init(self, base_url="http://testserver", client=env[0], token=token)

    monkeypatch.setattr(admin_client.AdminAPIClient, "__init__", patched)
    st.cache_data.clear()
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    return at, env


def login_ui(at, password=TEST_PASSWORD):
    at.text_input[0].set_value("admin")
    at.text_input[1].set_value(password)
    next(b for b in at.button if b.label == "Đăng nhập").click().run()


def test_login_form_shown_first_and_hides_content(admin_app):
    at, _ = admin_app
    assert not at.exception
    assert len(at.text_input) == 2 and not at.dataframe


def test_wrong_password_shows_error_and_stays_on_login(admin_app):
    at, _ = admin_app
    login_ui(at, "[MOCK] sai")
    assert any("Sai tên đăng nhập" in e.value for e in at.error)
    assert len(at.text_input) == 2


def test_successful_login_shows_documents_reindex_and_logs(admin_app):
    at, _ = admin_app
    login_ui(at)
    assert not at.exception
    assert [h.value for h in at.subheader] == ["Văn bản quy chế", "Re-index từ chunks.jsonl",
                                               "Nhật ký hỏi đáp gần đây"]
    assert [b.label for b in at.button if b.key and b.key.startswith("act_")] == ["Tắt", "Tắt"]
    assert len(at.dataframe) == 1


def test_toggle_disables_document_and_shows_flash(admin_app):
    at, (_, repo, rebuilds, *_) = admin_app
    login_ui(at)
    next(b for b in at.button if b.key == "act_d1").click().run()
    assert not at.exception
    assert repo.docs["d1"]["is_active"] is False and len(rebuilds) == 1
    assert any("Đã tắt" in s.value for s in at.success)


def test_reindex_button_reports_result(admin_app):
    at, (_, _, rebuilds, *_) = admin_app
    login_ui(at)
    next(b for b in at.button if b.label == "Chạy re-index").click().run()
    assert not at.exception and len(rebuilds) == 1
    assert any("5 chunk trong file" in s.value for s in at.success)
    assert any("chưa có trong cơ sở dữ liệu" in w.value for w in at.warning)


def test_logout_returns_to_login_form(admin_app):
    at, _ = admin_app
    login_ui(at)
    next(b for b in at.button if b.label == "Đăng xuất").click().run()
    assert len(at.text_input) == 2


def test_expired_session_returns_to_login_with_notice(admin_app):
    at, (_, repo, *_) = admin_app
    login_ui(at)
    repo.users["admin"] = AdminUser(1, "admin", repo.users["admin"].password_hash, False)
    next(b for b in at.button if b.label == "Chạy re-index").click().run()
    assert len(at.text_input) == 2
    assert any("hết hạn" in w.value for w in at.warning)


def test_failed_toggle_shows_error_and_does_not_retry_on_next_rerun(admin_app):
    at, (_, repo, rebuilds, _, chunks_file) = admin_app
    login_ui(at)
    chunks_file.unlink()  # API sẽ trả 500
    next(b for b in at.button if b.key == "act_d1").click().run()
    assert any("Không tắt được" in e.value for e in at.error)
    assert repo.docs["d1"]["is_active"] is True
    chunks_file.write_text('{"chunk_id": "c1", "doc_id": "d1", "tim_kiem_mac_dinh": true}', encoding="utf-8")
    at.run()  # rerun bất kỳ: không được tự gọi lại PATCH
    assert repo.docs["d1"]["is_active"] is True and not rebuilds
    assert not at.error

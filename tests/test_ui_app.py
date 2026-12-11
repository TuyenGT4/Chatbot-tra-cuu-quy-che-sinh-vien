"""Test giao diện Streamlit (AppTest) với API giả trong bộ nhớ: không cần DB, bge-m3 hay Gemini. Văn bản [MOCK]."""
import os
import sys
from pathlib import Path

import pytest
import streamlit as st
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import GOOD_ANSWER, MemoryRepository, make_document, make_services  # noqa: E402
from generation_fakes import mock_chunk  # noqa: E402

from rag.api.main import create_app  # noqa: E402
from rag.api.rate_limit import limiter  # noqa: E402
from rag.config import get_settings  # noqa: E402
from rag.generation.prompt import REFUSAL_MESSAGE  # noqa: E402
from rag.ui import api_client  # noqa: E402

APP_PATH = str(Path(__file__).resolve().parent.parent / "ui" / "chat_app.py")


@pytest.fixture
def fake_backend(monkeypatch):
    """Thay ChatAPIClient bằng bản dùng TestClient của app giả; trả hàm để dựng lại dịch vụ theo từng test."""
    holder = {}
    original_init = api_client.ChatAPIClient.__init__

    def build(**kwargs):
        svc, repo, *_ = make_services(repo=MemoryRepository(documents=[make_document(1)]), **kwargs)
        tc = TestClient(create_app(svc))
        tc.__enter__()
        holder["tc"] = tc

        def patched(self, base_url=None, client=None):
            original_init(self, base_url="http://testserver", client=tc)
        monkeypatch.setattr(api_client.ChatAPIClient, "__init__", patched)
        return repo

    for key in ("RATE_LIMIT_CHAT", "RATE_LIMIT_DEFAULT", "CHAT_MAX_CHARS"):
        monkeypatch.delenv(key, raising=False)
    get_settings.cache_clear()
    limiter.reset()
    st.cache_resource.clear()  # get_api() được cache theo tiến trình: mỗi test cần client mới
    st.cache_data.clear()
    yield build
    if "tc" in holder:
        holder["tc"].__exit__(None, None, None)
    st.cache_resource.clear()
    st.cache_data.clear()
    get_settings.cache_clear()
    limiter.reset()


def new_app():
    return AppTest.from_file(APP_PATH, default_timeout=30)


def run_app():
    at = new_app()
    at.run()
    return at


def test_first_load_shows_title_examples_and_documents(fake_backend):
    fake_backend()
    at = run_app()
    assert not at.exception
    assert at.title[0].value == "Chatbot tra cứu quy chế sinh viên EPU"
    assert len(at.button) >= 4  # nút "Cuộc trò chuyện mới" + 4 câu gợi ý
    assert not at.chat_message


def test_question_shows_answer_sources_and_sets_session_param(fake_backend):
    repo = fake_backend()
    at = run_app()
    at.chat_input[0].set_value("[MOCK] câu hỏi").run()
    assert not at.exception
    assert [m.name for m in at.chat_message] == ["user", "assistant"]
    assert GOOD_ANSWER in at.chat_message[1].markdown[0].value
    assert any("Nguồn trích dẫn" in e.label for e in at.expander)
    assert at.query_params["s"] in repo.sessions


def test_layer1_refusal_is_shown_with_notice(fake_backend):
    fake_backend(chunks=[mock_chunk(dense=0.3)])
    at = run_app()
    at.chat_input[0].set_value("[MOCK] ngoài phạm vi").run()
    assert not at.exception
    assert REFUSAL_MESSAGE in at.chat_message[1].markdown[0].value
    assert at.info


def test_example_button_asks_question(fake_backend):
    fake_backend()
    at = run_app()
    next(b for b in at.button if b.key == "ex0").click().run()
    assert not at.exception
    assert [m.name for m in at.chat_message] == ["user", "assistant"]


def test_new_chat_clears_history_and_session_param(fake_backend):
    fake_backend()
    at = run_app()
    at.chat_input[0].set_value("[MOCK] câu hỏi").run()
    assert at.chat_message
    next(b for b in at.button if b.label == "Cuộc trò chuyện mới").click().run()
    assert not at.chat_message
    assert "s" not in at.query_params


def test_reload_with_session_param_restores_history(fake_backend):
    fake_backend()
    at = run_app()
    at.chat_input[0].set_value("[MOCK] câu hỏi").run()
    reloaded = new_app()
    reloaded.query_params["s"] = at.query_params["s"]
    reloaded.run()
    assert not reloaded.exception
    assert [m.name for m in reloaded.chat_message] == ["user", "assistant"]
    assert GOOD_ANSWER in reloaded.chat_message[1].markdown[0].value


def test_unknown_session_param_starts_fresh_with_warning(fake_backend):
    fake_backend()
    at = new_app()
    at.query_params["s"] = "00000000-0000-0000-0000-000000000000"
    at.run()
    assert not at.exception
    assert not at.chat_message
    assert any("bắt đầu cuộc trò chuyện mới" in w.value for w in at.warning)


def test_examples_hidden_once_question_is_submitted(fake_backend):
    fake_backend()
    at = run_app()
    assert any("gợi ý" in i.value for i in at.info)
    at.chat_input[0].set_value("[MOCK] câu hỏi").run()
    assert not any("gợi ý" in i.value for i in at.info)
    assert not [b for b in at.button if b.key and b.key.startswith("ex")]


def test_sources_show_ap_dung_when_present(fake_backend):
    fake_backend()
    at = run_app()
    at.chat_input[0].set_value("[MOCK] câu hỏi").run()
    captions = " ".join(c.value for c in at.caption)
    assert "Áp dụng:" in captions


def test_recent_sessions_listed_and_reopenable(fake_backend):
    fake_backend()
    at = run_app()
    at.chat_input[0].set_value("[MOCK] câu hỏi A").run()
    next(b for b in at.button if b.label == "Cuộc trò chuyện mới").click().run()
    at.chat_input[0].set_value("[MOCK] câu hỏi B").run()
    recent = [b for b in at.button if b.key and b.key.startswith("rc_")]
    assert len(recent) == 2
    older = next(b for b in recent if "câu hỏi A" in b.label)
    older.click().run()
    assert not at.exception
    assert "câu hỏi A" in at.chat_message[0].markdown[0].value
    assert GOOD_ANSWER in at.chat_message[1].markdown[0].value

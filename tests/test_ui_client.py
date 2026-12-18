"""Test phần lõi giao diện chat GĐ5 (client API + gom sự kiện SSE), chạy qua app FastAPI với dịch vụ giả.

Không cần DB, bge-m3 hay Gemini. Văn bản [MOCK] (RULES.md §1).
"""
import os
import sys

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import GOOD_ANSWER, MemoryRepository, make_document, make_services  # noqa: E402
from generation_fakes import FakeProvider, mock_chunk  # noqa: E402

from rag.api.main import create_app  # noqa: E402
from rag.api.rate_limit import limiter  # noqa: E402
from rag.config import get_settings  # noqa: E402
from rag.generation.llm_client import RetryableLLMError  # noqa: E402
from rag.generation.prompt import REFUSAL_MESSAGE  # noqa: E402
from rag.ui.api_client import (  # noqa: E402
    BAD_STREAM_MESSAGE,
    CONNECT_ERROR_MESSAGE,
    APIError,
    ChatAPIClient,
    SSEEvent,
    iter_sse,
)
from rag.ui.turn import (  # noqa: E402
    OCR_NOISY_NOTICE,
    TurnState,
    apply_event,
    escape_markdown,
    source_heading,
    status_notice,
    turn_from_history,
)


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    for key in ("RATE_LIMIT_CHAT", "RATE_LIMIT_DEFAULT", "CHAT_MAX_CHARS"):
        monkeypatch.delenv(key, raising=False)
    get_settings.cache_clear()
    limiter.reset()
    yield
    while _OPEN_CLIENTS:
        _OPEN_CLIENTS.pop().__exit__(None, None, None)
    get_settings.cache_clear()
    limiter.reset()


_OPEN_CLIENTS: list[TestClient] = []


def api_for(svc):
    """TestClient phải vào context manager thì lifespan mới gán app.state.services; fixture sẽ đóng lại."""
    test_client = TestClient(create_app(svc))
    test_client.__enter__()
    _OPEN_CLIENTS.append(test_client)
    return ChatAPIClient(base_url="http://testserver", client=test_client)


def run_turn(api, message, session_id=None):
    state = TurnState()
    for ev in api.stream_chat(message, session_id):
        state = apply_event(state, ev)
    return state


def mock_transport_client(handler):
    return ChatAPIClient(base_url="http://x", client=httpx.Client(base_url="http://x",
                                                                    transport=httpx.MockTransport(handler)))


# ---------------- iter_sse ----------------

def test_iter_sse_parses_events_comments_and_multiline_data():
    lines = [": keep-alive", "event: meta", 'data: {"a": 1}', "", "event: delta", 'data: {"text":', 'data: "x"}', "",
             'data: {"b": 2}']
    events = list(iter_sse(lines))
    assert events == [SSEEvent("meta", {"a": 1}), SSEEvent("delta", {"text": "x"}), SSEEvent("message", {"b": 2})]


def test_iter_sse_keeps_non_json_data_and_skips_empty_blocks():
    assert list(iter_sse(["event: x", "", "data: khong-phai-json", ""])) == [
        SSEEvent("message", {"raw": "khong-phai-json"})]
    assert list(iter_sse(["data: [1]", ""])) == [SSEEvent("message", {"value": [1]})]


# ---------------- chat qua API giả ----------------

def test_answered_turn_collects_text_sources_and_session():
    svc, repo, *_ = make_services()
    state = run_turn(api_for(svc), "[MOCK] câu hỏi")
    assert state.finished and state.status == "answered" and state.error is None
    assert state.text == GOOD_ANSWER
    assert [s["chunk_id"] for s in state.sources] == ["c1"]
    assert state.session_id in repo.sessions
    assert state.wall_ms is not None and state.provider == "fake:answer"
    assert state.standalone_question is None  # lượt đầu không viết lại câu hỏi
    assert status_notice(state.status) is None


def test_second_turn_reuses_session_and_reports_rewritten_question():
    svc, repo, *_ = make_services(rewrite_text="[MOCK] câu độc lập")
    api = api_for(svc)
    first = run_turn(api, "[MOCK] câu hỏi 1")
    second = run_turn(api, "[MOCK] còn cái kia?", first.session_id)
    assert second.session_id == first.session_id and len(repo.sessions) == 1
    assert second.standalone_question == "[MOCK] câu độc lập"


def test_layer1_refusal_turn_has_refusal_text_and_info_notice():
    svc, *_ = make_services(chunks=[mock_chunk(dense=0.3)])
    state = run_turn(api_for(svc), "[MOCK] ngoài phạm vi")
    assert state.text == REFUSAL_MESSAGE and state.status == "refused_threshold" and state.sources == ()
    assert state.top_score == pytest.approx(0.3) and state.threshold == pytest.approx(0.5)
    assert status_notice(state.status)[0] == "info"


def test_llm_error_becomes_error_state_without_internal_detail():
    provider = FakeProvider("fake:a", error=RetryableLLMError("[MOCK] HTTP 429 chi tiết nội bộ", 429))
    svc, *_ = make_services(answer_provider=provider)
    state = run_turn(api_for(svc), "[MOCK] câu hỏi")
    assert state.finished and state.status == "error" and state.error
    assert "chi tiết nội bộ" not in state.error


def test_validation_error_raises_api_error_with_vietnamese_detail():
    svc, *_ = make_services()
    with pytest.raises(APIError) as exc:
        list(api_for(svc).stream_chat("   "))
    assert exc.value.status_code == 422 and exc.value.message == "Câu hỏi không được để trống"


def test_unknown_session_raises_404():
    svc, *_ = make_services()
    with pytest.raises(APIError) as exc:
        list(api_for(svc).stream_chat("[MOCK] câu hỏi", "00000000-0000-0000-0000-000000000000"))
    assert exc.value.status_code == 404


def test_rate_limit_raises_429(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_CHAT", "1/minute")
    get_settings.cache_clear()
    svc, *_ = make_services()
    api = api_for(svc)
    run_turn(api, "[MOCK] câu 1")
    with pytest.raises(APIError) as exc:
        run_turn(api, "[MOCK] câu 2")
    assert exc.value.status_code == 429 and exc.value.message


# ---------------- phiên, văn bản, health ----------------

def test_session_history_roundtrip():
    svc, *_ = make_services()
    api = api_for(svc)
    state = run_turn(api, "[MOCK] câu hỏi")
    detail = api.get_session(state.session_id)
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]
    restored = turn_from_history(detail["messages"][1])
    assert restored.text == state.text and restored.status == "answered" and len(restored.sources) == 1


def test_get_session_returns_none_for_missing_or_malformed_id():
    svc, *_ = make_services()
    api = api_for(svc)
    assert api.get_session("00000000-0000-0000-0000-000000000000") is None
    assert api.get_session("khong-phai-uuid") is None


def test_create_session_documents_and_health():
    svc, *_ = make_services(repo=MemoryRepository(documents=[make_document(1)]))
    api = api_for(svc)
    assert len(api.create_session()) == 36
    assert len(api.list_documents()) == 1
    assert api.health()["status"]


def test_health_accepts_503_body_when_db_down():
    svc, *_ = make_services(db_ok=False)
    assert api_for(svc).health()["db"] is False


# ---------------- lỗi mạng / luồng đứt ----------------

def test_connection_error_becomes_friendly_api_error():
    def handler(request):
        raise httpx.ConnectError("refused", request=request)
    api = mock_transport_client(handler)
    with pytest.raises(APIError) as exc:
        api.health()
    assert exc.value.message == CONNECT_ERROR_MESSAGE
    with pytest.raises(APIError):
        list(api.stream_chat("[MOCK] câu hỏi"))


def test_stream_without_done_yields_incomplete_error():
    body = 'event: delta\ndata: {"text": "[MOCK] dở"}\n\n'
    api = mock_transport_client(lambda r: httpx.Response(200, text=body, headers={"content-type": "text/event-stream"}))
    events = list(api.stream_chat("[MOCK] câu hỏi"))
    assert [e.event for e in events] == ["delta", "error"]
    state = TurnState()
    for ev in events:
        state = apply_event(state, ev)
    assert state.error == BAD_STREAM_MESSAGE and state.text == "[MOCK] dở"


def test_non_json_error_body_uses_generic_message():
    api = mock_transport_client(lambda r: httpx.Response(500, text="oops"))
    with pytest.raises(APIError) as exc:
        api.list_documents()
    assert exc.value.status_code == 500 and "oops" not in exc.value.message


# ---------------- tiện ích hiển thị ----------------

def test_apply_event_is_immutable_and_ignores_unknown_events():
    s0 = TurnState()
    s1 = apply_event(s0, SSEEvent("delta", {"text": "a"}))
    assert s0.text == "" and s1.text == "a"
    assert apply_event(s1, SSEEvent("ping", {})) is s1


def test_history_error_message_and_unverified_notice():
    err = turn_from_history({"role": "assistant", "content": "", "status": "error"})
    assert err.status == "error" and err.error
    assert status_notice("unverified")[0] == "warning"
    assert OCR_NOISY_NOTICE


def test_escape_markdown_and_source_heading():
    assert escape_markdown("[MOCK] $1 và $2") == r"[MOCK] \$1 và \$2"
    assert source_heading({"citation": "[MOCK] QĐ - Điều 1", "page": "3"}) == "[MOCK] QĐ - Điều 1 · trang 3"
    assert source_heading({"chunk_id": "c9"}) == "c9"

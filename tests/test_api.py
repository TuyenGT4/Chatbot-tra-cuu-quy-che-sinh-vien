"""Test API GĐ4 bằng TestClient + dịch vụ giả (không cần DB, bge-m3 hay Gemini). Văn bản [MOCK] (RULES.md §1)."""
import json
import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import GOOD_ANSWER, MemoryRepository, make_document, make_services  # noqa: E402
from generation_fakes import FakeProvider, mock_chunk  # noqa: E402

from rag.api.main import create_app  # noqa: E402
from rag.api.rate_limit import limiter  # noqa: E402
from rag.api.repository import MessageRecord, pair_turns  # noqa: E402
from rag.config import get_settings  # noqa: E402
from rag.generation.llm_client import RetryableLLMError  # noqa: E402
from rag.generation.prompt import REFUSAL_MESSAGE  # noqa: E402


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    for key in ("RATE_LIMIT_CHAT", "RATE_LIMIT_DEFAULT", "CHAT_MAX_CHARS"):
        monkeypatch.delenv(key, raising=False)
    get_settings.cache_clear()
    limiter.reset()
    yield
    get_settings.cache_clear()
    limiter.reset()


def client_for(svc):
    return TestClient(create_app(svc))


def parse_sse(text):
    events = []
    for block in text.strip().split("\n\n"):
        lines = block.split("\n")
        assert lines[0].startswith("event: ") and lines[1].startswith("data: "), block
        events.append((lines[0][7:], json.loads(lines[1][6:])))
    return events


def chat(client, message, session_id=None):
    body = {"message": message}
    if session_id:
        body["session_id"] = session_id
    resp = client.post("/api/chat", json=body)
    return resp, (parse_sse(resp.text) if resp.status_code == 200 else None)


def names(events):
    return [e for e, _ in events]


# ---------------- /health ----------------


def test_health_ok_and_degraded():
    svc, *_ = make_services()
    with client_for(svc) as c:
        r = c.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok", "db": True, "bm25_chunks": 42}
    svc, *_ = make_services(db_ok=False)
    with client_for(svc) as c:
        r = c.get("/health")
    assert r.status_code == 503 and r.json()["status"] == "degraded" and r.json()["bm25_chunks"] is None


def test_health_is_not_rate_limited(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_DEFAULT", "1/minute")
    get_settings.cache_clear()
    with client_for(make_services()[0]) as c:
        assert [c.get("/health").status_code for _ in range(4)] == [200] * 4


# ---------------- /api/sessions ----------------


def test_create_and_get_session_with_history():
    svc, repo, *_ = make_services()
    with client_for(svc) as c:
        created = c.post("/api/sessions")
        assert created.status_code == 201
        sid = created.json()["session_id"]
        assert c.get(f"/api/sessions/{sid}").json()["messages"] == []
        chat(c, "[MOCK] câu 1", sid)
        detail = c.get(f"/api/sessions/{sid}").json()
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]
    assistant = detail["messages"][1]
    assert assistant["status"] == "answered" and assistant["sources"][0]["chunk_id"] == "c1"


def test_get_unknown_and_malformed_session():
    with client_for(make_services()[0]) as c:
        assert c.get("/api/sessions/00000000-0000-4000-8000-000000000000").status_code == 404
        assert c.get("/api/sessions/khong-phai-uuid").status_code == 422


# ---------------- /api/documents ----------------


def test_list_documents():
    svc, *_ = make_services(repo=MemoryRepository([make_document(1), make_document(2)]))
    with client_for(svc) as c:
        data = c.get("/api/documents").json()
    assert [d["doc_id"] for d in data] == ["mock_doc_01", "mock_doc_02"]
    assert data[0]["so_hieu"] == "901/QĐ-MOCK" and data[0]["n_chunks"] == 3 and data[0]["effective_date"] == "2026-01-01"


# ---------------- /api/chat: nhánh trả lời ----------------


def test_chat_answered_event_sequence_and_persistence():
    svc, repo, answer_p, rewrite_p, retriever = make_services()
    with client_for(svc) as c:
        resp, events = chat(c, "  [MOCK] câu hỏi đầu  ")
    assert resp.headers["content-type"].startswith("text/event-stream")
    assert resp.headers["cache-control"] == "no-cache"
    assert names(events) == ["meta", "delta", "sources", "done"]
    meta, delta, sources, done = (d for _, d in events)
    assert meta == {"session_id": done["session_id"]}
    assert delta["text"] == GOOD_ANSWER
    assert sources["status"] == "answered" and sources["answer"] == GOOD_ANSWER and sources["warnings"] == []
    assert sources["sources"][0]["chunk_id"] == "c1" and sources["citations"][0]["valid"] is True
    assert done["status"] == "answered"
    # lượt đầu: không gọi LLM viết lại, truy xuất bằng câu đã strip
    assert rewrite_p.calls == 0 and retriever.calls == [("[MOCK] câu hỏi đầu", None)]
    # đã lưu câu hỏi + câu trả lời + nguồn + độ trễ
    user, assistant = repo.extras
    assert (user["role"], user["content"], user["standalone_question"]) == ("user", "[MOCK] câu hỏi đầu", None)
    assert assistant["status"] == "answered" and assistant["sources"][0]["chunk_id"] == "c1"
    assert assistant["top_score"] == pytest.approx(0.7) and assistant["provider"] == "fake:answer"
    assert {"retrieve", "ttft", "llm", "rewrite", "wall"} <= set(assistant["timings_ms"])
    assert assistant["retrieval_trace"]["rewrite_reason"] == "first_turn"
    assert done["message_id"] == repo.messages[done["session_id"]][-1].id


def test_chat_followup_rewrites_with_history():
    svc, repo, answer_p, rewrite_p, retriever = make_services(rewrite_text="[MOCK] câu độc lập rõ chủ ngữ")
    with client_for(svc) as c:
        _, first = chat(c, "[MOCK] câu 1")
        sid = first[0][1]["session_id"]
        _, second = chat(c, "[MOCK] còn gì nữa?", sid)
    assert second[0][1] == {"session_id": sid}
    assert rewrite_p.calls == 1
    assert retriever.calls[-1][0] == "[MOCK] câu độc lập rõ chủ ngữ"  # truy xuất + Lớp 1 dùng câu đã viết lại
    user_msgs = [e for e in repo.extras if e["role"] == "user"]
    assert user_msgs[1]["content"] == "[MOCK] còn gì nữa?"  # lưu câu gốc của người dùng
    assert user_msgs[1]["standalone_question"] == "[MOCK] câu độc lập rõ chủ ngữ"


def test_chat_followup_rewrite_failure_uses_original():
    svc, repo, _, rewrite_p, retriever = make_services()
    rewrite_p.error = RetryableLLMError("[MOCK] 429", 429)
    with client_for(svc) as c:
        _, first = chat(c, "[MOCK] câu 1")
        _, second = chat(c, "[MOCK] câu 2", first[0][1]["session_id"])
    assert names(second) == ["meta", "delta", "sources", "done"]
    assert repo.extras[-1]["retrieval_trace"]["rewrite_reason"] == "llm_error"
    assert repo.extras[-2]["standalone_question"] is None
    assert retriever.calls[-1][0] == "[MOCK] câu 2"


def test_chat_unverified_answer_carries_warning():
    svc, *_ = make_services(answer="[MOCK] trả lời không trích dẫn")
    with client_for(svc) as c:
        _, events = chat(c, "[MOCK] q")
    sources = dict(events)["sources"]
    assert sources["status"] == "unverified" and sources["sources"] == [] and sources["warnings"]


# ---------------- /api/chat: từ chối ----------------


def test_chat_layer1_refusal_skips_llm():
    svc, repo, answer_p, *_ = make_services(chunks=[mock_chunk(dense=0.3, chunk_id="c1")])
    with client_for(svc) as c:
        _, events = chat(c, "[MOCK] câu ngoài phạm vi")
    assert names(events) == ["meta", "delta", "sources", "done"]
    meta, delta, sources, done = (d for _, d in events)
    assert delta["text"] == REFUSAL_MESSAGE and sources["answer"] == REFUSAL_MESSAGE
    assert sources["status"] == done["status"] == "refused" and sources["sources"] == [] == sources["warnings"]
    assert answer_p.calls == 0
    saved = repo.extras[-1]  # DB vẫn tách Lớp 1/Lớp 2 cho trang quản trị
    assert saved["status"] == "refused_threshold" and saved["top_score"] == pytest.approx(0.3)
    assert saved["provider"] is None and saved["retrieval_trace"]["chunks"][0]["chunk_id"] == "c1"


def test_chat_layer2_refusal():
    svc, repo, answer_p, *_ = make_services(answer=REFUSAL_MESSAGE)
    with client_for(svc) as c:
        _, events = chat(c, "[MOCK] câu trùng từ khóa")
    assert names(events) == ["meta", "delta", "sources", "done"]
    sources = dict(events)["sources"]
    assert sources["status"] == dict(events)["done"]["status"] == "refused" and sources["sources"] == []
    assert sources["answer"] == REFUSAL_MESSAGE and answer_p.calls == 1
    assert repo.extras[-1]["status"] == "refused_llm"


# ---------------- payload công khai ----------------

# Khóa được phép ở phía sinh viên: thêm khóa mới phải sửa ở đây, để thông tin chẩn đoán không lọt ra do vô ý
PUBLIC_KEYS = {
    "meta": {"session_id"},
    "delta": {"text"},
    "sources": {"status", "answer", "sources", "citations", "warnings"},
    "done": {"session_id", "message_id", "status"},
}
SOURCE_KEYS = {"chunk_id", "citation", "doc_title", "so_hieu", "page", "ap_dung", "ocr_noisy_table", "excerpt"}
MESSAGE_KEYS = {"id", "role", "content", "status", "sources", "warnings", "created_at"}
INTERNAL = ("refused_threshold", "refused_llm", "top_score", "threshold", "rewrit", "standalone", "provider", "timings",
            "retriev", "fake:", "mô hình ngôn ngữ")


@pytest.mark.parametrize("kw,status", [
    ({}, "answered"),
    ({"answer": "[MOCK] không trích dẫn"}, "unverified"),
    ({"chunks": [mock_chunk(dense=0.3)]}, "refused"),
    ({"answer": REFUSAL_MESSAGE}, "refused"),
])
def test_public_payload_has_no_internal_diagnostics(kw, status):
    svc, *_ = make_services(**kw)
    with client_for(svc) as c:
        _, first = chat(c, "[MOCK] câu 1")
        sid = first[0][1]["session_id"]
        _, second = chat(c, "[MOCK] câu 2", sid)  # lượt 2 có bước viết lại câu hỏi
        detail = c.get(f"/api/sessions/{sid}").json()
    for events in (first, second):
        assert names(events) == ["meta", "delta", "sources", "done"]
        for name, data in events:
            assert set(data) == PUBLIC_KEYS[name]
        data = dict(events)
        assert data["sources"]["status"] == data["done"]["status"] == status
        assert all(set(s) == SOURCE_KEYS for s in data["sources"]["sources"])
    assert set(detail) == {"session_id", "created_at", "messages"}
    assert all(set(m) == MESSAGE_KEYS for m in detail["messages"])
    assert [m["status"] for m in detail["messages"]] == [None, status] * 2
    dumped = json.dumps([first, second, detail], ensure_ascii=False)
    warned = [w for w in INTERNAL if w in dumped]
    assert warned == []


# ---------------- /api/chat: lỗi ----------------


def test_chat_llm_unavailable_emits_error_without_leaking_details():
    provider = FakeProvider("fake:a", error=RetryableLLMError("[MOCK] HTTP 429 chi tiết nội bộ", 429))
    svc, repo, *_ = make_services(answer_provider=provider)
    with client_for(svc) as c:
        resp, events = chat(c, "[MOCK] q")
    assert names(events) == ["meta", "error"]
    err = events[-1][1]
    assert err["code"] == "llm_unavailable" and "429" not in json.dumps(err) and "nội bộ" not in json.dumps(err)
    assert repo.extras[-1]["status"] == "error"


def test_chat_internal_error_emits_error_event():
    svc, repo, *_ = make_services()
    repo.fail_on = "add_message:user"
    with client_for(svc) as c:
        resp, events = chat(c, "[MOCK] q")
    assert resp.status_code == 200 and names(events) == ["error"]
    assert events[0][1]["code"] == "internal_error" and "MOCK" not in json.dumps(events[0][1])


def test_error_turn_excluded_from_history():
    provider = FakeProvider("fake:a", error=RetryableLLMError("[MOCK] 503", 503))
    svc, repo, _, rewrite_p, _ = make_services(answer_provider=provider)
    with client_for(svc) as c:
        _, first = chat(c, "[MOCK] câu 1")
        provider.error = None
        provider.text = GOOD_ANSWER
        provider.pieces = [GOOD_ANSWER]
        _, second = chat(c, "[MOCK] câu 2", first[0][1]["session_id"])
    assert repo.extras[-1]["retrieval_trace"]["rewrite_reason"] == "first_turn" and rewrite_p.calls == 0


# ---------------- /api/chat: kiểm tra đầu vào, giới hạn ----------------


def test_chat_unknown_session_404_before_streaming():
    svc, *_ = make_services()
    with client_for(svc) as c:
        resp = c.post("/api/chat", json={"message": "[MOCK] q", "session_id": "00000000-0000-4000-8000-000000000000"})
    assert resp.status_code == 404 and "text/event-stream" not in resp.headers["content-type"]


def test_chat_refuses_when_session_is_full_without_calling_llm(monkeypatch):
    monkeypatch.setattr("rag.api.chat.MAX_SESSION_MESSAGES", 2)
    provider = FakeProvider("fake:a", text=GOOD_ANSWER)
    svc, repo, *_ = make_services(answer_provider=provider)
    with client_for(svc) as c:
        _, events = chat(c, "[MOCK] q1")  # lượt 1: 2 tin nhắn (user + assistant) -> phiên đầy
        sid = events[0][1]["session_id"]
        calls_before = provider.calls
        resp = c.post("/api/chat", json={"message": "[MOCK] q2", "session_id": sid})
    assert resp.status_code == 409 and "text/event-stream" not in resp.headers["content-type"]
    assert "cuộc trò chuyện mới" in resp.json()["detail"]
    assert provider.calls == calls_before and len(repo.messages[sid]) == 2  # không lưu, không gọi LLM


def test_chat_allows_turn_while_session_below_limit(monkeypatch):
    monkeypatch.setattr("rag.api.chat.MAX_SESSION_MESSAGES", 4)
    with client_for(make_services()[0]) as c:
        _, events = chat(c, "[MOCK] q1")
        sid = events[0][1]["session_id"]
        resp = c.post("/api/chat", json={"message": "[MOCK] q2", "session_id": sid})
    assert resp.status_code == 200


@pytest.mark.parametrize("body", [{}, {"message": ""}, {"message": "   "}, {"message": "x" * 1001},
                                  {"message": "a\u0000b"},
                                  {"message": "[MOCK] q", "session_id": "khong-phai-uuid"}])
def test_chat_validation_errors(body):
    with client_for(make_services()[0]) as c:
        assert c.post("/api/chat", json=body).status_code == 422


def test_chat_rate_limit_returns_429(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_CHAT", "2/minute")
    get_settings.cache_clear()
    with client_for(make_services()[0]) as c:
        codes = [c.post("/api/chat", json={"message": "[MOCK] q"}).status_code for _ in range(2)]
        limited = c.post("/api/chat", json={"message": "[MOCK] q"})
    assert codes == [200, 200]
    assert limited.status_code == 429 and "quá nhanh" in limited.json()["detail"] and "retry-after" in limited.headers


# ---------------- pair_turns ----------------


def _msg(i, role, content, status=None):
    return MessageRecord(i, role, content, status, None, None, None)


def test_pair_turns_skips_errors_and_dangling_and_keeps_last_n():
    msgs = [_msg(1, "user", "q1"), _msg(2, "assistant", "a1", "answered"),
            _msg(3, "user", "q2"), _msg(4, "assistant", "lỗi", "error"),
            _msg(5, "user", "q3"), _msg(6, "assistant", "a3", "refused_llm"),
            _msg(7, "user", "q4")]
    turns = pair_turns(msgs, 5)
    assert [(t.question, t.answer) for t in turns] == [("q1", "a1"), ("q3", "a3")]
    assert [t.question for t in pair_turns(msgs, 1)] == ["q3"]


# ---------------- lỗi đã được review phát hiện ----------------


def test_llm_error_details_not_exposed_via_session_history():
    provider = FakeProvider("fake:a", error=RetryableLLMError("[MOCK] HTTP 429 chi tiết nội bộ", 429))
    svc, repo, *_ = make_services(answer_provider=provider)
    with client_for(svc) as c:
        _, events = chat(c, "[MOCK] q")
        detail = c.get(f"/api/sessions/{events[0][1]['session_id']}").json()
    assistant = detail["messages"][1]
    assert assistant["status"] == "error" and not assistant["warnings"]
    dumped = json.dumps(detail, ensure_ascii=False)
    assert "HTTP 429" not in dumped and "nội bộ" not in dumped  # không so "429" trần: UUID phiên có thể chứa chuỗi đó


def test_answer_saved_before_sources_event_is_emitted():
    svc, repo, *_ = make_services()
    repo.fail_on = "add_message:assistant"
    with client_for(svc) as c:
        _, events = chat(c, "[MOCK] q")
    assert "sources" not in names(events) and "done" not in names(events) and names(events)[-1] == "error"


def test_client_disconnect_mid_stream_records_incomplete_turn():
    from rag.api.chat import chat_events

    svc, repo, *_ = make_services()
    sid = repo.create_session().id
    gen = chat_events(svc, sid, "[MOCK] q")
    assert next(gen).startswith("event: meta")  # client đã nhận meta rồi ngắt kết nối
    gen.close()
    msgs = repo.session_messages(sid)
    assert [(m.role, m.status) for m in msgs] == [("user", None), ("assistant", "error")]
    assert pair_turns(msgs, 3) == []  # lượt hỏng không lọt vào lịch sử viết lại


def test_generator_fully_consumed_records_no_extra_message():
    from rag.api.chat import chat_events

    svc, repo, *_ = make_services()
    sid = repo.create_session().id
    list(chat_events(svc, sid, "[MOCK] q"))
    assert [m.role for m in repo.session_messages(sid)] == ["user", "assistant"]

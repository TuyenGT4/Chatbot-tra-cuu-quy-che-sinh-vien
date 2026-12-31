"""Kiểm chứng nhánh fallback LLM trên API /api/chat (TestClient + provider giả; không tốn quota).

Provider chính báo lỗi tạm thời TRƯỚC mẩu text đầu tiên → FallbackLLMClient chuyển sang provider dự phòng, SSE vẫn
đủ `meta → delta → sources → done`, không có `error`. Văn bản [MOCK] (RULES.md §1).
"""
import json
import os
import sys

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import GOOD_ANSWER, make_services  # noqa: E402
from generation_fakes import FakeProvider  # noqa: E402

from rag.api.main import create_app  # noqa: E402
from rag.api.rate_limit import limiter  # noqa: E402
from rag.config import get_settings  # noqa: E402
from rag.generation.llm_client import FallbackLLMClient, RetryableLLMError, _translate_gemini_error  # noqa: E402
from rag.generation.pipeline import RAGPipeline  # noqa: E402

FALLBACK = "fake:du-phong"
PIECES = ["[MOCK] Ý ", "trả lời ", GOOD_ANSWER[len("[MOCK] Ý trả lời "):]]


@pytest.fixture(autouse=True)
def clean_state():
    get_settings.cache_clear()
    limiter.reset()
    yield
    get_settings.cache_clear()
    limiter.reset()


def _sse(text):
    events = []
    for block in text.strip().split("\n\n"):
        name, data = block.split("\n", 1)
        events.append((name[7:], json.loads(data[6:])))
    return events


def _services_with_failing_primary(error):
    primary = FakeProvider("fake:chinh", error=error)
    backup = FakeProvider(FALLBACK, text=GOOD_ANSWER, pieces=list(PIECES))
    svc, repo, _, _, retriever = make_services()
    svc.pipeline = RAGPipeline(retriever, FallbackLLMClient([primary, backup]), threshold=0.5)
    svc.rewriter.llm = FallbackLLMClient([FakeProvider("fake:rewrite-chinh", error=error),
                                          FakeProvider("fake:rewrite-du-phong", text="[MOCK] câu độc lập")])
    return svc, repo, primary, backup


@pytest.mark.parametrize("error", [RetryableLLMError("fake:chinh: HTTP 429", 429),
                                   RetryableLLMError("fake:chinh: HTTP 503", 503),
                                   RetryableLLMError("fake:chinh: timeout", None)])
def test_chat_falls_back_before_first_token_and_streams_smoothly(error):
    assert "".join(PIECES) == GOOD_ANSWER
    svc, repo, primary, backup = _services_with_failing_primary(error)
    with TestClient(create_app(svc)) as c:
        first = _sse(c.post("/api/chat", json={"message": "[MOCK] câu 1"}).text)
        sid = first[0][1]["session_id"]
        second = _sse(c.post("/api/chat", json={"message": "[MOCK] còn gì?", "session_id": sid}).text)
    for events in (first, second):
        names = [n for n, _ in events]
        assert names[0] == "meta" and names[-2:] == ["sources", "done"] and "error" not in names
        assert names.count("delta") == 3  # stream của model dự phòng phát đủ từng mẩu
        assert "".join(d["text"] for n, d in events if n == "delta") == GOOD_ANSWER
        assert events[-2][1]["status"] == "answered"
    assert [e["provider"] for e in repo.extras if e["role"] == "assistant"] == [FALLBACK, FALLBACK]
    assert repo.extras[-2]["standalone_question"]  # bước viết lại cũng chuyển sang model dự phòng
    assert primary.calls == 2 and backup.calls == 2
    assert [m.status for m in repo.messages[sid] if m.role == "assistant"] == ["answered", "answered"]


def test_chat_error_after_first_token_is_not_mixed_with_backup():
    primary = FakeProvider("fake:chinh", pieces=["[MOCK] nửa câu"], error=RetryableLLMError("x", 503),
                           error_after_first=True)
    backup = FakeProvider(FALLBACK, text=GOOD_ANSWER)
    svc, _, _, _, retriever = make_services()
    svc.pipeline = RAGPipeline(retriever, FallbackLLMClient([primary, backup]), threshold=0.5)
    with TestClient(create_app(svc)) as c:
        events = _sse(c.post("/api/chat", json={"message": "[MOCK] câu 1"}).text)
    assert [n for n, _ in events][-1] == "error" and backup.calls == 0


# ---- Hồi quy: stream Gemini treo ném httpcore.ReadTimeout (trước đây bị xếp là lỗi cứng, không fallback) ----

def _wrapped(outer_cls, inner):
    """Tạo outer_cls bọc `inner` qua __cause__ như `raise outer from inner`."""
    try:
        try:
            raise inner
        except BaseException as e:
            raise outer_cls("[MOCK] bọc ngoài") from e
    except BaseException as wrapped:
        return wrapped


def _context_only(inner):
    """RuntimeError ném trong khối except, chỉ có __context__ (không dùng `from`)."""
    try:
        try:
            raise inner
        except BaseException:
            raise RuntimeError("[MOCK] bọc ngầm")  # noqa: B904 — cố ý chỉ để lại __context__
    except BaseException as wrapped:
        return wrapped


@pytest.mark.parametrize("make_exc,label", [
    (lambda h: h.ReadTimeout("treo"), "timeout"),
    (lambda h: h.ConnectTimeout("treo"), "timeout"),
    (lambda h: h.PoolTimeout("treo"), "timeout"),
    (lambda h: h.ReadError("đứt"), "lỗi kết nối ReadError"),
    (lambda h: h.ConnectError("đứt"), "lỗi kết nối ConnectError"),
    (lambda h: _wrapped(RuntimeError, h.ReadTimeout("treo")), "timeout"),
    (lambda h: _wrapped(ValueError, _wrapped(RuntimeError, h.ReadError("đứt"))), "lỗi kết nối"),
    (lambda h: _context_only(h.WriteTimeout("treo")), "timeout"),
])
def test_httpcore_timeout_and_network_errors_are_retryable(make_exc, label):
    import httpcore

    err = _translate_gemini_error(make_exc(httpcore), "gemini:x")
    assert isinstance(err, RetryableLLMError) and err.status is None
    assert str(err).startswith(f"gemini:x: {label}")


def test_unrelated_error_stays_hard_even_with_cause_chain():
    err = _translate_gemini_error(_wrapped(RuntimeError, ValueError("[MOCK]")), "gemini:x")
    assert not isinstance(err, RetryableLLMError) and str(err) == "gemini:x: RuntimeError"


def test_cause_chain_cycle_does_not_hang():
    a, b = RuntimeError("[MOCK] a"), RuntimeError("[MOCK] b")
    a.__cause__, b.__cause__ = b, a
    assert not isinstance(_translate_gemini_error(a, "gemini:x"), RetryableLLMError)


class _HangingModels:
    """Client Gemini giả: ném httpcore.ReadTimeout trước mẩu đầu tiên (như khi API treo)."""

    def generate_content_stream(self, model, contents, config):
        import httpcore

        def gen():
            raise httpcore.ReadTimeout("[MOCK] treo")
            yield  # pragma: no cover
        return gen()

    def generate_content(self, model, contents, config):
        import httpcore

        raise httpcore.ReadTimeout("[MOCK] treo")


def test_chat_falls_back_when_gemini_stream_raises_httpcore_read_timeout():
    from types import SimpleNamespace

    from rag.generation.llm_client import GeminiProvider

    primary = GeminiProvider("", "gemini-mock", client=SimpleNamespace(models=_HangingModels()))
    backup = FakeProvider(FALLBACK, text=GOOD_ANSWER, pieces=list(PIECES))
    svc, repo, _, _, retriever = make_services()
    svc.pipeline = RAGPipeline(retriever, FallbackLLMClient([primary, backup]), threshold=0.5)
    with TestClient(create_app(svc)) as c:
        events = _sse(c.post("/api/chat", json={"message": "[MOCK] câu 1"}).text)
    names = [n for n, _ in events]
    assert "error" not in names and names[-2:] == ["sources", "done"]
    assert repo.extras[-1]["provider"] == FALLBACK and backup.calls == 1


# ---- Hồi quy: stream OpenAI-compat (OpenRouter) treo vì server gửi dòng giữ kết nối mà chưa có chữ nào ----

class _ClosableStream(httpx.SyncByteStream):
    """Thân SSE phát từng mẩu bytes; mỗi mẩu gọi `on_chunk` (để tiến đồng hồ giả); ghi nhận khi bị đóng."""

    def __init__(self, chunks, on_chunk=None):
        self.chunks, self.on_chunk = chunks, on_chunk
        self.sent, self.closed = 0, False

    def __iter__(self):
        for chunk in self.chunks:
            if self.on_chunk:
                self.on_chunk(chunk)
            self.sent += 1
            yield chunk

    def close(self):
        self.closed = True


class _FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def _delta(text):
    return f"data: {json.dumps({'choices': [{'delta': {'content': text}}]})}\n\n".encode()


KEEP_ALIVE = b": OPENROUTER PROCESSING\n\n"
EMPTY_DELTA = _delta("")


def _compat(stream_body, clock, first_token_timeout_s=30.0):
    from rag.generation.llm_client import OpenAICompatProvider

    client = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, stream=stream_body)))
    return OpenAICompatProvider("[MOCK]-key", "https://mock.invalid/v1", "mock-model", timeout_s=20.0,
                                http_client=client, first_token_timeout_s=first_token_timeout_s, clock=clock)


@pytest.mark.parametrize("filler", [KEEP_ALIVE, EMPTY_DELTA, b"\n"])
def test_compat_stream_aborts_when_only_keepalive_until_first_token_deadline(filler):
    clock = _FakeClock()
    # Mỗi dòng giữ kết nối đến sau 5 s (< timeout đọc 20 s, nên httpx không bao giờ báo timeout) — 100 dòng = 500 s
    body = _ClosableStream([filler] * 100 + [_delta("[MOCK] quá muộn"), b"data: [DONE]\n\n"],
                           on_chunk=lambda _c: setattr(clock, "now", clock.now + 5.0))
    p = _compat(body, clock)
    with pytest.raises(RetryableLLMError, match="chữ đầu tiên quá 30 s") as info:
        list(p.stream("[MOCK] sys", "[MOCK] user"))
    assert info.value.status is None
    assert body.closed and body.sent <= 8  # ngắt ngay sau mốc 30 s (6–7 dòng), không đọc hết 100 dòng
    assert clock.now - 1000.0 <= 30.0 + 5.0  # trễ tối đa một nhịp giữ kết nối


def test_compat_stream_deadline_with_real_clock():
    import time

    def slow_keepalive():
        for _ in range(200):  # ~10 s nếu không bị ngắt
            time.sleep(0.05)
            yield KEEP_ALIVE
    body = _ClosableStream(slow_keepalive())
    p = _compat(body, time.monotonic, first_token_timeout_s=0.3)
    t0 = time.monotonic()
    with pytest.raises(RetryableLLMError):
        list(p.stream("[MOCK] sys", "[MOCK] user"))
    assert time.monotonic() - t0 < 1.0 and body.closed


def test_compat_stream_keeps_streaming_after_first_token_even_past_deadline():
    clock = _FakeClock()
    pieces = ["[MOCK] Một ", "câu ", "trả lời ", "dài."]
    chunks = [KEEP_ALIVE, KEEP_ALIVE, _delta(pieces[0])]  # chữ đầu ở giây thứ 15
    for piece in pieces[1:]:
        chunks += [KEEP_ALIVE] * 5 + [EMPTY_DELTA, _delta(piece)]  # mỗi mẩu sau cách 35 s: tổng > 100 s
    body = _ClosableStream(chunks + [b"data: [DONE]\n\n"], on_chunk=lambda _c: setattr(clock, "now", clock.now + 5.0))
    out = list(_compat(body, clock).stream("[MOCK] sys", "[MOCK] user"))
    assert out == pieces and clock.now - 1000.0 > 100.0 and body.closed


def test_fallback_client_moves_on_after_compat_first_token_deadline_but_not_after_first_token():
    clock = _FakeClock()
    tick = lambda _c: setattr(clock, "now", clock.now + 5.0)  # noqa: E731
    hung = _compat(_ClosableStream([KEEP_ALIVE] * 50, on_chunk=tick), clock)
    backup = FakeProvider(FALLBACK, text=GOOD_ANSWER)
    stream = FallbackLLMClient([hung, backup]).stream("[MOCK] sys", "[MOCK] user")
    assert "".join(stream) == GOOD_ANSWER and stream.provider == FALLBACK
    assert stream.fallback_errors and "chữ đầu tiên" in stream.fallback_errors[0]

    # Đã phát chữ đầu rồi mới đứt (như mt02#2 lần 1): không chuyển dự phòng, lỗi ném ra cho pipeline
    from rag.generation.llm_client import LLMError

    class _Broken(httpx.SyncByteStream):
        def __iter__(self):
            yield _delta("[MOCK] nửa câu")
            raise httpx.ReadTimeout("[MOCK] đứt giữa chừng")
    backup2 = FakeProvider(FALLBACK, text=GOOD_ANSWER)
    stream2 = FallbackLLMClient([_compat(_Broken(), clock), backup2]).stream("[MOCK] sys", "[MOCK] user")
    with pytest.raises(LLMError):
        list(stream2)
    assert backup2.calls == 0


def test_compat_rejects_non_positive_first_token_timeout():
    from rag.generation.llm_client import OpenAICompatProvider

    with pytest.raises(ValueError):
        OpenAICompatProvider("[MOCK]-key", "https://mock.invalid/v1", "m", first_token_timeout_s=0)


def test_build_llm_client_passes_first_token_timeout_from_settings(monkeypatch):
    from rag.generation.llm_client import build_llm_client

    monkeypatch.setenv("GEMINI_API_KEY", "[MOCK]")
    monkeypatch.setenv("LLM_PROVIDER_CHAIN", "")  # .env trên máy có thể đang bật chuỗi riêng
    monkeypatch.setenv("LLM_FALLBACK_PROVIDER", "openai_compat")
    monkeypatch.setenv("FALLBACK_API_KEY", "[MOCK]")
    monkeypatch.setenv("LLM_FIRST_TOKEN_TIMEOUT_S", "12.5")
    get_settings.cache_clear()
    client = build_llm_client(get_settings())
    assert client.providers[1].first_token_timeout_s == 12.5

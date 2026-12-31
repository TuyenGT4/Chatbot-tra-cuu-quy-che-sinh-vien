"""Unit test llm_client.py: Gemini (client giả), endpoint chuẩn OpenAI (httpx.MockTransport), fallback 429/503/timeout.

Không gọi API thật; khóa chỉ là chuỗi giả "test-key".
"""
import json
import os
import sys

import httpx
import pytest
from google.genai import errors as genai_errors
from pydantic import ValidationError

sys.path.insert(0, os.path.dirname(__file__))

from generation_fakes import FakeProvider  # noqa: E402

from rag.config import Settings  # noqa: E402
from rag.generation import llm_client as lc  # noqa: E402


def api_error(code):
    body = {"error": {"code": code, "message": "[MOCK] lỗi", "status": "MOCK"}}
    cls = genai_errors.ClientError if code < 500 else genai_errors.ServerError
    return cls(code, body)


# ---------------- Gemini ----------------


class _Resp:
    def __init__(self, text):
        self.text = text


class _Models:
    def __init__(self, text="[MOCK] trả lời", pieces=("[MOCK] ", "", "trả lời"), error=None):
        self.text, self.pieces, self.error = text, pieces, error
        self.last = None

    def generate_content(self, model, contents, config):
        self.last = (model, contents, config)
        if self.error:
            raise self.error
        return _Resp(self.text)

    def generate_content_stream(self, model, contents, config):
        self.last = (model, contents, config)
        if self.error:
            raise self.error
        return iter(_Resp(p) for p in self.pieces)


class _Client:
    def __init__(self, **kw):
        self.models = _Models(**kw)


def test_gemini_generate_passes_system_prompt_and_minimal_thinking():
    client = _Client()
    p = lc.GeminiProvider("", "gemini-mock", "minimal", client=client)
    assert p.generate("[MOCK] system", "[MOCK] user") == "[MOCK] trả lời"
    model, contents, config = client.models.last
    assert model == "gemini-mock" and contents == "[MOCK] user"
    assert config.system_instruction == "[MOCK] system"
    assert str(config.thinking_config.thinking_level).upper().endswith("MINIMAL")
    assert p.name == "gemini:gemini-mock"


def test_gemini_stream_skips_empty_pieces():
    p = lc.GeminiProvider("", "gemini-mock", client=_Client())
    assert list(p.stream("s", "u")) == ["[MOCK] ", "trả lời"]


def test_gemini_requires_api_key_without_injected_client():
    with pytest.raises(ValueError):
        lc.GeminiProvider("", "gemini-mock")


@pytest.mark.parametrize(
    "exc,retryable",
    [
        (api_error(429), True),
        (api_error(503), True),
        (api_error(500), True),
        (httpx.ReadTimeout("[MOCK] timeout"), True),
        (TimeoutError(), True),
        (api_error(400), False),
        (api_error(404), False),
        (RuntimeError("[MOCK]"), False),
    ],
)
@pytest.mark.parametrize("mode", ["generate", "stream"])
def test_gemini_error_mapping(exc, retryable, mode):
    p = lc.GeminiProvider("", "gemini-mock", client=_Client(error=exc))
    with pytest.raises(lc.LLMError) as ei:
        if mode == "generate":
            p.generate("s", "u")
        else:
            list(p.stream("s", "u"))
    assert isinstance(ei.value, lc.RetryableLLMError) is retryable
    assert "gemini:gemini-mock" in str(ei.value)


def test_gemini_real_client_built_with_timeout_and_no_sdk_retry(monkeypatch):
    captured = {}

    class FakeGenaiClient:
        def __init__(self, api_key, http_options):
            captured["key"] = api_key
            captured["opts"] = http_options

    import google.genai as genai

    monkeypatch.setattr(genai, "Client", FakeGenaiClient)
    p = lc.GeminiProvider("test-key", "gemini-mock", timeout_s=20)
    p._get_client()
    assert captured["key"] == "test-key"
    assert captured["opts"].timeout == 20000
    assert captured["opts"].retry_options.attempts == 1


# ---------------- Endpoint chuẩn OpenAI ----------------


def openai_provider(handler):
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return lc.OpenAICompatProvider("test-key", "https://mock.invalid/v1/", "mock-model", http_client=client)


def test_openai_generate_sends_messages_and_parses_answer():
    seen = {}

    def handler(req):
        seen["url"] = str(req.url)
        seen["auth"] = req.headers["Authorization"]
        seen["body"] = json.loads(req.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "[MOCK] ok"}}]})

    p = openai_provider(handler)
    assert p.generate("[MOCK] sys", "[MOCK] user") == "[MOCK] ok"
    assert seen["url"] == "https://mock.invalid/v1/chat/completions"
    assert seen["auth"] == "Bearer test-key"
    assert seen["body"]["messages"][0] == {"role": "system", "content": "[MOCK] sys"}
    assert seen["body"]["stream"] is False


def test_openai_stream_parses_sse_until_done():
    sse = "\n".join(
        [
            ": keep-alive",
            'data: {"choices":[{"delta":{"role":"assistant"}}]}',
            'data: {"choices":[{"delta":{"content":"[MOCK] "}}]}',
            'data: {"choices":[{"delta":{"content":"xong"}}]}',
            "data: [DONE]",
            'data: {"choices":[{"delta":{"content":"bỏ qua"}}]}',
        ]
    )
    p = openai_provider(lambda req: httpx.Response(200, text=sse))
    assert list(p.stream("s", "u")) == ["[MOCK] ", "xong"]


@pytest.mark.parametrize("status,retryable", [(429, True), (503, True), (502, True), (402, True), (403, True),
                                              (408, True), (400, False), (401, False)])
@pytest.mark.parametrize("mode", ["generate", "stream"])
def test_openai_http_errors(status, retryable, mode):
    p = openai_provider(lambda req: httpx.Response(status, text="[MOCK] lỗi"))
    with pytest.raises(lc.LLMError) as ei:
        if mode == "generate":
            p.generate("s", "u")
        else:
            list(p.stream("s", "u"))
    assert isinstance(ei.value, lc.RetryableLLMError) is retryable
    assert "test-key" not in str(ei.value)


@pytest.mark.parametrize("mode", ["generate", "stream"])
def test_openai_timeout_is_retryable(mode):
    def handler(req):
        raise httpx.ReadTimeout("[MOCK] timeout", request=req)

    p = openai_provider(handler)
    with pytest.raises(lc.RetryableLLMError):
        if mode == "generate":
            p.generate("s", "u")
        else:
            list(p.stream("s", "u"))


def test_openai_bad_json_shape():
    p = openai_provider(lambda req: httpx.Response(200, json={"oops": 1}))
    with pytest.raises(lc.LLMError):
        p.generate("s", "u")


def test_openai_requires_key():
    with pytest.raises(ValueError):
        lc.OpenAICompatProvider("", "https://mock.invalid/v1", "m")


@pytest.mark.parametrize(
    "line,expected",
    [("", ""), ("event: x", ""), ("data: [DONE]", None), ("data: không phải json", ""), ('data: {"choices": []}', "")],
)
def test_parse_sse_line_edge_cases(line, expected):
    assert lc._parse_sse_line(line) == expected


# ---------------- Fallback ----------------


@pytest.mark.parametrize("err", [api_error(429), api_error(503), httpx.ReadTimeout("t")])
def test_fallback_generate_on_429_503_timeout(err):
    # dịch lỗi qua GeminiProvider để kiểm cả chuỗi thật
    primary = lc.GeminiProvider("", "gemini-a", client=_Client(error=err))
    backup = FakeProvider("fake:b", text="[MOCK] dự phòng")
    res = lc.FallbackLLMClient([primary, backup]).generate("s", "u")
    assert res.text == "[MOCK] dự phòng"
    assert res.provider == "fake:b"
    assert res.fell_back and "gemini:gemini-a" in res.fallback_errors[0]


def test_fallback_not_used_when_primary_ok():
    a, b = FakeProvider("fake:a", text="A"), FakeProvider("fake:b", text="B")
    res = lc.FallbackLLMClient([a, b]).generate("s", "u")
    assert (res.text, res.provider, res.fell_back, b.calls) == ("A", "fake:a", False, 0)


def test_fallback_skipped_for_non_retryable_error():
    a = FakeProvider("fake:a", error=lc.LLMError("[MOCK] 400"))
    b = FakeProvider("fake:b", text="B")
    with pytest.raises(lc.LLMError):
        lc.FallbackLLMClient([a, b]).generate("s", "u")
    assert b.calls == 0


def test_all_providers_failed():
    a = FakeProvider("fake:a", error=lc.RetryableLLMError("a 429", 429))
    b = FakeProvider("fake:b", error=lc.RetryableLLMError("b 503", 503))
    with pytest.raises(lc.AllProvidersFailedError) as ei:
        lc.FallbackLLMClient([a, b]).generate("s", "u")
    assert ei.value.errors == ("a 429", "b 503")


def test_fallback_stream_switches_before_first_piece():
    a = FakeProvider("fake:a", error=lc.RetryableLLMError("a 503", 503))
    b = FakeProvider("fake:b", pieces=["[MOCK] ", "B"])
    s = lc.FallbackLLMClient([a, b]).stream("s", "u")
    assert list(s) == ["[MOCK] ", "B"]
    assert s.provider == "fake:b"
    assert s.fallback_errors == ["a 503"]


def test_fallback_stream_does_not_switch_after_first_piece():
    a = FakeProvider("fake:a", pieces=["A1", "A2"], error=lc.RetryableLLMError("a 503", 503), error_after_first=True)
    b = FakeProvider("fake:b", pieces=["B"])
    s = lc.FallbackLLMClient([a, b]).stream("s", "u")
    out = []
    with pytest.raises(lc.RetryableLLMError):
        for piece in s:
            out.append(piece)
    assert out == ["A1"] and b.calls == 0


def test_fallback_stream_all_failed_and_empty_stream():
    a = FakeProvider("fake:a", error=lc.RetryableLLMError("a 429", 429))
    with pytest.raises(lc.AllProvidersFailedError):
        list(lc.FallbackLLMClient([a]).stream("s", "u"))
    empty = lc.FallbackLLMClient([FakeProvider("fake:e", pieces=[])]).stream("s", "u")
    assert list(empty) == [] and empty.provider == "fake:e"


def test_fallback_requires_provider():
    with pytest.raises(ValueError):
        lc.FallbackLLMClient([])


# ---------------- build_llm_client ----------------

_ENV_KEYS = (
    "GEMINI_API_KEY", "GEMINI_MODEL", "GEMINI_FALLBACK_MODEL", "LLM_FALLBACK_PROVIDER",
    "FALLBACK_API_KEY", "FALLBACK_MODEL", "FALLBACK_BASE_URL", "LLM_TIMEOUT_S", "LLM_PROVIDER_CHAIN",
    "LLM_FIRST_TOKEN_TIMEOUT_S",
)


@pytest.fixture
def env(monkeypatch):
    for k in _ENV_KEYS:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    return monkeypatch


def test_build_default_gemini_with_gemini_fallback(env):
    s = Settings(_env_file=None)
    assert (s.llm_timeout_s, s.similarity_threshold) == (20.0, 0.50)
    client = lc.build_llm_client(s)
    assert client.provider_names == ("gemini:gemini-3.5-flash", "gemini:gemini-3.6-flash")
    assert client.providers[0].thinking_level == "minimal"


def test_build_skips_fallback_identical_to_primary(env):
    env.setenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash")
    assert lc.build_llm_client(Settings(_env_file=None)).provider_names == ("gemini:gemini-3.5-flash",)


def test_build_openai_compat_fallback(env):
    env.setenv("LLM_FALLBACK_PROVIDER", "openai_compat")
    env.setenv("FALLBACK_API_KEY", "test-key")
    env.setenv("FALLBACK_MODEL", "mock-model")
    names = lc.build_llm_client(Settings(_env_file=None)).provider_names
    assert names == ("gemini:gemini-3.5-flash", "openai_compat:mock-model")


def test_build_openai_compat_without_key_skips_fallback(env):
    env.setenv("LLM_FALLBACK_PROVIDER", "openai_compat")
    assert lc.build_llm_client(Settings(_env_file=None)).provider_names == ("gemini:gemini-3.5-flash",)


def test_build_no_fallback(env):
    env.setenv("LLM_FALLBACK_PROVIDER", "none")
    assert len(lc.build_llm_client(Settings(_env_file=None)).providers) == 1


@pytest.mark.parametrize("exc", [httpx.ConnectError("[MOCK]"), httpx.RemoteProtocolError("[MOCK]"), ConnectionError()])
def test_gemini_connection_errors_are_retryable(exc):
    p = lc.GeminiProvider("", "gemini-mock", client=_Client(error=exc))
    with pytest.raises(lc.RetryableLLMError):
        p.generate("s", "u")


@pytest.mark.parametrize("mode", ["generate", "stream"])
def test_non_retryable_after_retryable_keeps_earlier_errors(mode):
    a = FakeProvider("fake:a", error=lc.RetryableLLMError("a 429", 429))
    b = FakeProvider("fake:b", error=lc.LLMError("b 404"))
    client = lc.FallbackLLMClient([a, b])
    with pytest.raises(lc.AllProvidersFailedError) as ei:
        client.generate("s", "u") if mode == "generate" else list(client.stream("s", "u"))
    assert ei.value.errors == ("a 429", "b 404")


# ---------------- Chuỗi provider tự khai báo (LLM_PROVIDER_CHAIN) ----------------

CHAIN = "openai_compat:mock/a, openai_compat:mock/b:free, gemini:gemini-mock"
CHAIN_NAMES = ("openai_compat:mock/a", "openai_compat:mock/b:free", "gemini:gemini-mock")


def chain_client(env, statuses, gemini_error=None):
    """Chuỗi 3 tầng dựng từ cấu hình; HTTP và client Gemini đều là giả. `statuses`: model -> mã HTTP trả về."""
    env.setenv("LLM_PROVIDER_CHAIN", CHAIN)
    env.setenv("FALLBACK_API_KEY", "test-key")
    client = lc.build_llm_client(Settings(_env_file=None))
    called = []

    def handler(req):
        body = json.loads(req.content)
        called.append(body["model"])
        status = statuses.get(body["model"], 200)
        if status != 200:
            return httpx.Response(status, text="[MOCK] lỗi")
        if body["stream"]:
            piece = json.dumps({"choices": [{"delta": {"content": body["model"]}}]})
            return httpx.Response(200, text=f"data: {piece}\n\ndata: [DONE]\n")
        return httpx.Response(200, json={"choices": [{"message": {"content": body["model"]}}]})

    for p in client.providers[:2]:
        p._http = httpx.Client(transport=httpx.MockTransport(handler))
    client.providers[2]._client = _Client(text="[MOCK] gemini", pieces=("[MOCK] gemini",), error=gemini_error)
    return client, called


def ask(client, mode):
    if mode == "generate":
        res = client.generate("s", "u")
        return res.text, res.provider, len(res.fallback_errors)
    s = client.stream("s", "u")
    return "".join(s), s.provider, len(s.fallback_errors)


def test_chain_builds_three_tiers_with_distinct_names(env):
    env.setenv("LLM_FIRST_TOKEN_TIMEOUT_S", "15")
    client, _ = chain_client(env, {})
    assert client.provider_names == CHAIN_NAMES
    assert [p.first_token_timeout_s for p in client.providers[:2]] == [15.0, 15.0]
    assert client.providers[2].thinking_level == "minimal"


@pytest.mark.parametrize("mode", ["generate", "stream"])
@pytest.mark.parametrize("statuses,text,tier,called", [
    ({}, "mock/a", 0, ["mock/a"]),
    ({"mock/a": 503}, "mock/b:free", 1, ["mock/a", "mock/b:free"]),
    ({"mock/a": 503, "mock/b:free": 429}, "[MOCK] gemini", 2, ["mock/a", "mock/b:free"]),
    ({"mock/a": 402, "mock/b:free": 402}, "[MOCK] gemini", 2, ["mock/a", "mock/b:free"]),  # OpenRouter hết credit
])
def test_chain_falls_through_tiers(env, mode, statuses, text, tier, called):
    client, seen = chain_client(env, statuses)
    assert ask(client, mode) == (text, CHAIN_NAMES[tier], tier)
    assert seen == called


@pytest.mark.parametrize("mode", ["generate", "stream"])
def test_chain_all_tiers_failed(env, mode):
    client, _ = chain_client(env, {"mock/a": 402, "mock/b:free": 502}, gemini_error=api_error(429))
    with pytest.raises(lc.AllProvidersFailedError) as ei:
        ask(client, mode)
    assert len(ei.value.errors) == 3 and "test-key" not in str(ei.value)


def test_chain_overrides_legacy_variables(env):
    env.setenv("LLM_PROVIDER_CHAIN", "gemini:gemini-mock")
    env.setenv("LLM_FALLBACK_PROVIDER", "gemini")
    assert lc.build_llm_client(Settings(_env_file=None)).provider_names == ("gemini:gemini-mock",)


def test_chain_skips_tiers_without_key(env):
    env.setenv("LLM_PROVIDER_CHAIN", CHAIN)
    assert lc.build_llm_client(Settings(_env_file=None)).provider_names == ("gemini:gemini-mock",)
    env.setenv("GEMINI_API_KEY", "")
    with pytest.raises(ValueError):
        lc.build_llm_client(Settings(_env_file=None))


@pytest.mark.parametrize("bad", ["openrouter:mock/a", "mock/a", "gemini:", "gemini:a,,gemini:b", "gemini:a,gemini:a"])
def test_chain_rejects_bad_format(env, bad):
    env.setenv("LLM_PROVIDER_CHAIN", bad)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_chain_default_is_empty_and_first_token_timeout_unchanged(env):
    s = Settings(_env_file=None)
    assert (s.llm_provider_chain, s.llm_first_token_timeout_s) == ("", 30.0)


# ---------------- Lỗi nằm trong phản hồi HTTP 200 (OpenRouter) ----------------

ERROR_LINE = 'data: {"error":{"code":502,"message":"[MOCK]"},"choices":[{"delta":{"content":""},"finish_reason":"error"}]}'


def test_openai_stream_error_event_before_text_is_retryable():
    p = openai_provider(lambda req: httpx.Response(200, text=f": OPENROUTER PROCESSING\n\n{ERROR_LINE}\n"))
    s = lc.FallbackLLMClient([p, FakeProvider("fake:b", pieces=["B"])]).stream("s", "u")
    assert list(s) == ["B"] and s.provider == "fake:b"


def test_openai_stream_error_event_after_text_is_raised():
    text = 'data: {"choices":[{"delta":{"content":"A"}}]}\n' + ERROR_LINE + "\n"
    p = openai_provider(lambda req: httpx.Response(200, text=text))
    out = []
    with pytest.raises(lc.RetryableLLMError, match="502"):
        for piece in p.stream("s", "u"):
            out.append(piece)
    assert out == ["A"]


def test_openai_generate_error_body_is_retryable():
    p = openai_provider(lambda req: httpx.Response(200, json={"error": {"code": 502, "message": "[MOCK]"}}))
    with pytest.raises(lc.RetryableLLMError, match="502"):
        p.generate("s", "u")

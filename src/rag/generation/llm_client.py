"""Client LLM có dự phòng: Gemini (chính) → Gemini model khác hoặc endpoint chuẩn OpenAI (OpenRouter);
thứ tự khác khai báo bằng LLM_PROVIDER_CHAIN.

- Hỗ trợ non-streaming (`generate`) và streaming từng mẩu text (`stream`, dùng cho SSE ở GĐ4).
- Chuyển sang provider kế tiếp khi gặp lỗi tạm thời: HTTP 429/500/502/503/504 hoặc timeout;
  endpoint chuẩn OpenAI thêm 402/403 (OpenRouter hết credit, hết hạn mức khóa), 408 và lỗi báo trong phản hồi 200.
  Lỗi khác (400, 401, 404…) báo ngay, không thử provider khác (cấu hình sai thì nên lộ ra).
- Streaming chỉ fallback được TRƯỚC khi mẩu text đầu tiên được phát; lỗi giữa chừng được ném ra.
- Khóa API lấy từ Settings (.env); không bao giờ ghi khóa vào log hay thông báo lỗi.
"""
from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from ..config import parse_provider_chain

logger = logging.getLogger(__name__)

RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})
# OpenRouter: 402 hết credit, 403 hết hạn mức của khóa, 408 quá giờ. Gọi lại vô ích nhưng tầng kế tiếp vẫn có thể trả lời.
OPENAI_COMPAT_RETRYABLE_STATUS = RETRYABLE_STATUS | {402, 403, 408}
DEFAULT_TIMEOUT_S = 20.0
# Hạn TỔNG chờ mẩu text đầu tiên khi stream qua endpoint chuẩn OpenAI. Timeout của httpx chỉ đo khoảng trống giữa
# hai lần nhận byte, nên server xếp hàng mà vẫn gửi dòng giữ kết nối (": OPENROUTER PROCESSING") có thể treo mãi.
DEFAULT_FIRST_TOKEN_TIMEOUT_S = 30.0
_ERROR_BODY_MAX = 200


class LLMError(Exception):
    """Lỗi gọi LLM không nên thử provider khác (hoặc đã hết provider)."""


class RetryableLLMError(LLMError):
    """Lỗi tạm thời (429/503/timeout…): được phép chuyển sang provider dự phòng."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class AllProvidersFailedError(LLMError):
    def __init__(self, errors: Sequence[str]) -> None:
        super().__init__("Tất cả provider LLM đều lỗi: " + "; ".join(errors))
        self.errors = tuple(errors)


class LLMProvider(Protocol):
    name: str

    def generate(self, system: str, user: str) -> str: ...

    def stream(self, system: str, user: str) -> Iterator[str]: ...


# ------------------------------ Gemini ------------------------------

try:  # httpcore là dependency bắt buộc của httpx; SDK google-genai có thể ném thẳng lỗi httpcore khi stream treo
    import httpcore

    _TIMEOUT_ERRORS: tuple[type[BaseException], ...] = (httpx.TimeoutException, TimeoutError,
                                                        httpcore.TimeoutException)
    _NETWORK_ERRORS: tuple[type[BaseException], ...] = (httpx.TransportError, ConnectionError,
                                                        httpcore.NetworkError)
except ImportError:  # pragma: no cover — chỉ xảy ra nếu httpx đổi backend
    _TIMEOUT_ERRORS = (httpx.TimeoutException, TimeoutError)
    _NETWORK_ERRORS = (httpx.TransportError, ConnectionError)

_MAX_CAUSE_DEPTH = 5


def _cause_chain(exc: BaseException) -> Iterator[BaseException]:
    """exc rồi các exception bọc bên trong (__cause__, rồi __context__), tối đa vài tầng, không lặp vòng."""
    seen: set[int] = set()
    cur: BaseException | None = exc
    while cur is not None and id(cur) not in seen and len(seen) < _MAX_CAUSE_DEPTH:
        seen.add(id(cur))
        yield cur
        cur = cur.__cause__ or cur.__context__


def _translate_gemini_error(exc: Exception, name: str) -> LLMError:
    from google.genai import errors as genai_errors

    chain = list(_cause_chain(exc))
    if any(isinstance(e, _TIMEOUT_ERRORS) for e in chain):
        return RetryableLLMError(f"{name}: timeout", status=None)
    network = next((e for e in chain if isinstance(e, _NETWORK_ERRORS)), None)
    if network is not None:
        return RetryableLLMError(f"{name}: lỗi kết nối {type(network).__name__}", status=None)
    if isinstance(exc, genai_errors.APIError):
        code = getattr(exc, "code", None)
        msg = f"{name}: HTTP {code} {getattr(exc, 'status', '') or ''}".strip()
        if code in RETRYABLE_STATUS:
            return RetryableLLMError(msg, status=code)
        return LLMError(msg)
    return LLMError(f"{name}: {type(exc).__name__}")


class GeminiProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        thinking_level: str = "minimal",
        timeout_s: float = DEFAULT_TIMEOUT_S,
        client=None,
    ) -> None:
        if not api_key and client is None:
            raise ValueError("Thiếu GEMINI_API_KEY")
        self.model = model
        self.thinking_level = thinking_level
        self.timeout_s = timeout_s
        self.name = f"gemini:{model}"
        self._api_key = api_key
        self._client = client

    def _get_client(self):
        if self._client is None:
            from google import genai
            from google.genai import types

            self._client = genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(
                    timeout=int(self.timeout_s * 1000),
                    # Không để SDK tự thử lại: fallback do lớp này quyết định, tránh chờ lâu.
                    retry_options=types.HttpRetryOptions(attempts=1),
                ),
            )
        return self._client

    def _config(self, system: str):
        from google.genai import types

        return types.GenerateContentConfig(
            system_instruction=system,
            thinking_config=types.ThinkingConfig(thinking_level=self.thinking_level.upper()),
        )

    def generate(self, system: str, user: str) -> str:
        try:
            resp = self._get_client().models.generate_content(
                model=self.model, contents=user, config=self._config(system)
            )
        except LLMError:
            raise
        except Exception as exc:  # noqa: BLE001 — dịch sang lỗi của module
            raise _translate_gemini_error(exc, self.name) from exc
        return resp.text or ""

    def stream(self, system: str, user: str) -> Iterator[str]:
        try:
            for chunk in self._get_client().models.generate_content_stream(
                model=self.model, contents=user, config=self._config(system)
            ):
                text = chunk.text or ""
                if text:
                    yield text
        except LLMError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise _translate_gemini_error(exc, self.name) from exc


# ------------------------- Endpoint chuẩn OpenAI -------------------------

class OpenAICompatProvider:
    """Gọi /chat/completions chuẩn OpenAI bằng httpx (không cần SDK openai)."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout_s: float = DEFAULT_TIMEOUT_S,
        http_client: httpx.Client | None = None,
        first_token_timeout_s: float = DEFAULT_FIRST_TOKEN_TIMEOUT_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not api_key:
            raise ValueError("Thiếu API key cho endpoint chuẩn OpenAI")
        if first_token_timeout_s <= 0:
            raise ValueError("first_token_timeout_s phải > 0")
        self.first_token_timeout_s = first_token_timeout_s
        self._clock = clock
        self.model = model
        self.name = f"openai_compat:{model}"
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        self._http = http_client or httpx.Client(timeout=timeout_s)

    def _payload(self, system: str, user: str, stream: bool) -> dict:
        return {
            "model": self.model,
            "stream": stream,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }

    def _check(self, resp: httpx.Response) -> None:
        if resp.status_code < 400:
            return
        msg = f"{self.name}: HTTP {resp.status_code}"
        if resp.status_code in OPENAI_COMPAT_RETRYABLE_STATUS:
            raise RetryableLLMError(msg, status=resp.status_code)
        try:
            body = resp.read().decode("utf-8", "replace")[:_ERROR_BODY_MAX]
        except httpx.HTTPError:
            body = ""
        raise LLMError(f"{msg} {body}".strip())

    def _raise_embedded_error(self, data: str) -> None:
        """OpenRouter có thể trả HTTP 200 rồi mới báo lỗi trong JSON; bỏ qua thì câu trả lời rỗng bị hiểu là từ chối."""
        if '"error"' not in data:
            return
        try:
            error = json.loads(data).get("error")
        except (ValueError, AttributeError):
            return
        if error:
            code = error.get("code") if isinstance(error, dict) else None
            raise RetryableLLMError(f"{self.name}: lỗi trong phản hồi {code or ''}".strip(),
                                    status=code if isinstance(code, int) else None)

    def generate(self, system: str, user: str) -> str:
        try:
            resp = self._http.post(self._url, headers=self._headers, json=self._payload(system, user, False))
        except httpx.TimeoutException as exc:
            raise RetryableLLMError(f"{self.name}: timeout") from exc
        except httpx.HTTPError as exc:
            raise RetryableLLMError(f"{self.name}: lỗi kết nối {type(exc).__name__}") from exc
        self._check(resp)
        self._raise_embedded_error(resp.text)
        try:
            return resp.json()["choices"][0]["message"]["content"] or ""
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"{self.name}: phản hồi không đúng định dạng") from exc

    def stream(self, system: str, user: str) -> Iterator[str]:
        """Stream text. Trước mẩu text đầu tiên, mọi dòng nhận được (comment SSE giữ kết nối, dòng trống, chunk
        delta rỗng) đều bị đối chiếu với hạn tổng `first_token_timeout_s` tính từ lúc gửi request; quá hạn thì
        thoát khối `with` (đóng HTTP stream) và ném RetryableLLMError để FallbackLLMClient chuyển provider. Sau mẩu
        đầu tiên không còn hạn này (câu trả lời dài vẫn stream hết; FallbackLLMClient cũng không chuyển provider).

        Nếu server im lặng hẳn thì vòng đọc bị chặn trong httpx, nên thời gian chờ tối đa là hạn này cộng một lần
        timeout đọc của httpx (`timeout_s`)."""
        deadline = self._clock() + self.first_token_timeout_s
        got_first = False
        try:
            with self._http.stream(
                "POST", self._url, headers=self._headers, json=self._payload(system, user, True)
            ) as resp:
                self._check(resp)
                for line in resp.iter_lines():
                    text = _parse_sse_line(line)
                    if text is None:
                        break
                    if not text:
                        self._raise_embedded_error(line.strip().removeprefix("data:"))
                    if text:
                        got_first = True
                        yield text
                    elif not got_first and self._clock() > deadline:
                        raise RetryableLLMError(
                            f"{self.name}: timeout chờ chữ đầu tiên quá {self.first_token_timeout_s:g} s"
                        )
        except httpx.TimeoutException as exc:
            raise RetryableLLMError(f"{self.name}: timeout") from exc
        except httpx.HTTPError as exc:
            raise RetryableLLMError(f"{self.name}: lỗi kết nối {type(exc).__name__}") from exc


def _parse_sse_line(line: str) -> str | None:
    """Trả text của một dòng SSE; "" nếu dòng không có text; None khi gặp [DONE]."""
    line = line.strip()
    if not line.startswith("data:"):
        return ""
    data = line[len("data:"):].strip()
    if data == "[DONE]":
        return None
    try:
        choices = json.loads(data).get("choices") or []
    except (ValueError, AttributeError):
        return ""
    if not choices:
        return ""
    return (choices[0].get("delta") or {}).get("content") or ""


# ------------------------------ Fallback ------------------------------

@dataclass(frozen=True)
class LLMResult:
    text: str
    provider: str
    fallback_errors: tuple[str, ...] = ()

    @property
    def fell_back(self) -> bool:
        return bool(self.fallback_errors)


@dataclass
class LLMStream:
    """Iterator text; `provider` được gán khi provider phát được mẩu đầu tiên (hoặc kết thúc rỗng)."""

    _iter: Iterator[str]
    provider: str | None = None
    fallback_errors: list[str] = field(default_factory=list)

    def __iter__(self) -> Iterator[str]:
        return self._iter

    def close(self) -> None:
        """Đóng kết nối LLM ngay. Không trông vào đếm tham chiếu được: `_iter` và đối tượng này giữ lẫn nhau."""
        close = getattr(self._iter, "close", None)
        if close is not None:
            close()


class FallbackLLMClient:
    def __init__(self, providers: Sequence[LLMProvider]) -> None:
        if not providers:
            raise ValueError("Cần ít nhất một provider")
        self.providers = tuple(providers)

    @property
    def provider_names(self) -> tuple[str, ...]:
        return tuple(p.name for p in self.providers)

    def generate(self, system: str, user: str) -> LLMResult:
        errors: list[str] = []
        for p in self.providers:
            try:
                text = p.generate(system, user)
            except RetryableLLMError as exc:
                logger.warning("LLM %s lỗi tạm thời, chuyển provider dự phòng: %s", p.name, exc)
                errors.append(str(exc))
                continue
            except LLMError as exc:
                if errors:  # giữ lại lỗi tạm thời của provider trước để dễ chẩn đoán
                    raise AllProvidersFailedError([*errors, str(exc)]) from exc
                raise
            return LLMResult(text=text, provider=p.name, fallback_errors=tuple(errors))
        raise AllProvidersFailedError(errors)

    def stream(self, system: str, user: str) -> LLMStream:
        holder = LLMStream(iter(()))
        holder._iter = self._stream_iter(system, user, holder)
        return holder

    def _stream_iter(self, system: str, user: str, holder: LLMStream) -> Iterator[str]:
        for p in self.providers:
            gen = p.stream(system, user)
            try:
                first = next(gen, "")
            except RetryableLLMError as exc:
                logger.warning("LLM %s lỗi tạm thời khi stream, chuyển provider dự phòng: %s", p.name, exc)
                holder.fallback_errors.append(str(exc))
                continue
            except LLMError as exc:
                if holder.fallback_errors:
                    raise AllProvidersFailedError([*holder.fallback_errors, str(exc)]) from exc
                raise
            holder.provider = p.name
            if first:
                yield first
            yield from gen  # lỗi sau mẩu đầu tiên: ném ra, không trộn câu trả lời của 2 model
            return
        raise AllProvidersFailedError(holder.fallback_errors)


def _build_chain(settings, chain: Sequence[tuple[str, str]]) -> FallbackLLMClient:
    """Chuỗi theo LLM_PROVIDER_CHAIN; tầng thiếu khóa API bị bỏ qua kèm cảnh báo."""
    providers: list[LLMProvider] = []
    for kind, model in chain:
        key, key_name = ((settings.gemini_api_key, "GEMINI_API_KEY") if kind == "gemini"
                         else (settings.fallback_api_key, "FALLBACK_API_KEY"))
        if not key:
            logger.warning("LLM_PROVIDER_CHAIN: thiếu %s, bỏ qua tầng %s:%s", key_name, kind, model)
        elif kind == "gemini":
            providers.append(GeminiProvider(key, model, settings.gemini_thinking_level, settings.llm_timeout_s))
        else:
            providers.append(OpenAICompatProvider(key, settings.fallback_base_url, model, settings.llm_timeout_s,
                                                  first_token_timeout_s=settings.llm_first_token_timeout_s))
    return FallbackLLMClient(providers)


def build_llm_client(settings) -> FallbackLLMClient:
    """Dựng client theo .env: LLM_PROVIDER_CHAIN nếu có, không thì Gemini chính + dự phòng theo LLM_FALLBACK_PROVIDER."""
    chain = parse_provider_chain(settings.llm_provider_chain)
    if chain:
        return _build_chain(settings, chain)
    providers: list[LLMProvider] = [
        GeminiProvider(
            settings.gemini_api_key, settings.gemini_model, settings.gemini_thinking_level, settings.llm_timeout_s
        )
    ]
    kind = settings.llm_fallback_provider
    if kind == "gemini" and settings.gemini_fallback_model and settings.gemini_fallback_model != settings.gemini_model:
        providers.append(
            GeminiProvider(
                settings.gemini_api_key,
                settings.gemini_fallback_model,
                settings.gemini_thinking_level,
                settings.llm_timeout_s,
            )
        )
    elif kind == "openai_compat":
        if settings.fallback_api_key:
            providers.append(
                OpenAICompatProvider(
                    settings.fallback_api_key,
                    settings.fallback_base_url,
                    settings.fallback_model,
                    settings.llm_timeout_s,
                    first_token_timeout_s=settings.llm_first_token_timeout_s,
                )
            )
        else:
            logger.warning("LLM_FALLBACK_PROVIDER=openai_compat nhưng thiếu FALLBACK_API_KEY: bỏ qua dự phòng")
    return FallbackLLMClient(providers)

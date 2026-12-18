"""Client HTTP cho API GĐ4 (`/health`, `/api/sessions`, `/api/documents`, `POST /api/chat` SSE).

Không phụ thuộc Streamlit để test được bằng TestClient. Mọi lỗi mạng/HTTP được đổi thành `APIError` với câu thông báo
tiếng Việt cho người dùng; chi tiết kỹ thuật không hiển thị ra giao diện.
"""
from __future__ import annotations

import json
import os
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx

DEFAULT_API_URL = "http://127.0.0.1:8000"
CONNECT_TIMEOUT_S = 5.0
READ_TIMEOUT_S = 120.0  # lượt chat có thể chờ LLM dự phòng khá lâu

CONNECT_ERROR_MESSAGE = "Không kết nối được máy chủ API. Hãy kiểm tra máy chủ đã chạy chưa."
TIMEOUT_MESSAGE = "Máy chủ phản hồi quá lâu, vui lòng thử lại."
GENERIC_ERROR_MESSAGE = "Yêu cầu không thành công, vui lòng thử lại sau."
BAD_STREAM_MESSAGE = "Kết nối bị ngắt trước khi nhận đủ câu trả lời, vui lòng thử lại."


class APIError(Exception):
    """Lỗi gọi API, `message` đã sẵn sàng để hiển thị cho người dùng."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class SSEEvent:
    event: str
    data: dict[str, Any] = field(default_factory=dict)


def _decode_data(raw: str) -> dict[str, Any]:
    try:
        value = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        return {"raw": raw}
    return value if isinstance(value, dict) else {"value": value}


def iter_sse(lines: Iterable[str]) -> Iterator[SSEEvent]:
    """Tách luồng dòng text/event-stream thành sự kiện (chuẩn WHATWG: `event:`, nhiều dòng `data:`, dòng trống kết thúc)."""
    event, data_lines = "message", []
    for line in lines:
        line = line.rstrip("\r")
        if not line:
            if data_lines:
                yield SSEEvent(event, _decode_data("\n".join(data_lines)))
            event, data_lines = "message", []
            continue
        if line.startswith(":"):  # dòng chú thích / keep-alive
            continue
        name, _, value = line.partition(":")
        value = value[1:] if value.startswith(" ") else value
        if name == "event":
            event = value
        elif name == "data":
            data_lines.append(value)
    if data_lines:  # luồng kết thúc mà không có dòng trống cuối
        yield SSEEvent(event, _decode_data("\n".join(data_lines)))


def _error_message(resp: httpx.Response) -> str:
    """Lấy `detail` của FastAPI: chuỗi (404/429) hoặc danh sách lỗi kiểm tra dữ liệu (422)."""
    try:
        detail = resp.json().get("detail")
    except (ValueError, AttributeError):
        return GENERIC_ERROR_MESSAGE
    if isinstance(detail, str) and detail:
        return detail
    if isinstance(detail, list) and detail:
        msg = str(detail[0].get("msg", "")) if isinstance(detail[0], dict) else ""
        return msg.removeprefix("Value error, ") or GENERIC_ERROR_MESSAGE
    return GENERIC_ERROR_MESSAGE


class ChatAPIClient:
    def __init__(self, base_url: str | None = None, client: httpx.Client | None = None) -> None:
        self.base_url = (base_url or os.environ.get("API_BASE_URL") or DEFAULT_API_URL).rstrip("/")
        timeout = httpx.Timeout(READ_TIMEOUT_S, connect=CONNECT_TIMEOUT_S)
        self._client = client if client is not None else httpx.Client(base_url=self.base_url, timeout=timeout)

    def close(self) -> None:
        self._client.close()

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            return self._client.request(method, path, **kwargs)
        except httpx.TimeoutException as exc:
            raise APIError(TIMEOUT_MESSAGE) from exc
        except httpx.TransportError as exc:
            raise APIError(CONNECT_ERROR_MESSAGE) from exc

    def _json(self, method: str, path: str, ok: tuple[int, ...] = (200,)) -> Any:
        resp = self._request(method, path)
        if resp.status_code not in ok:
            raise APIError(_error_message(resp), resp.status_code)
        return resp.json()

    def health(self) -> dict[str, Any]:
        """/health trả 503 khi DB lỗi nhưng vẫn có thân JSON: coi cả hai là kết quả hợp lệ."""
        return self._json("GET", "/health", ok=(200, 503))

    def create_session(self) -> str:
        return str(self._json("POST", "/api/sessions", ok=(201,))["session_id"])

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        """Lịch sử phiên; `None` nếu phiên không tồn tại."""
        resp = self._request("GET", f"/api/sessions/{session_id}")
        if resp.status_code in (404, 422):  # 422: mã phiên không phải UUID
            return None
        if resp.status_code != 200:
            raise APIError(_error_message(resp), resp.status_code)
        return resp.json()

    def list_documents(self) -> list[dict[str, Any]]:
        return self._json("GET", "/api/documents")

    def stream_chat(self, message: str, session_id: str | None = None) -> Iterator[SSEEvent]:
        """Gửi câu hỏi, phát từng sự kiện SSE. Lỗi HTTP trước khi stream (422/404/429) thành `APIError`;
        luồng đứt giữa chừng thành sự kiện `error` để giao diện hiển thị thống nhất."""
        body: dict[str, Any] = {"message": message}
        if session_id:
            body["session_id"] = session_id
        terminal = False
        try:
            with self._client.stream("POST", "/api/chat", json=body) as resp:
                if resp.status_code != 200:
                    resp.read()
                    raise APIError(_error_message(resp), resp.status_code)
                for ev in iter_sse(resp.iter_lines()):
                    terminal = terminal or ev.event in ("done", "error")
                    yield ev
        except httpx.TimeoutException as exc:
            if not terminal:
                raise APIError(TIMEOUT_MESSAGE) from exc
        except httpx.TransportError as exc:
            if not terminal:
                raise APIError(CONNECT_ERROR_MESSAGE) from exc
        if not terminal:
            yield SSEEvent("error", {"code": "stream_incomplete", "message": BAD_STREAM_MESSAGE})

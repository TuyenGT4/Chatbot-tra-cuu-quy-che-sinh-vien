"""Giới hạn số lượt gọi LLM đồng thời của một tiến trình API: quá tải thì báo bận ngay thay vì treo."""
from __future__ import annotations

import threading

from fastapi import HTTPException
from starlette.responses import StreamingResponse

BUSY_MESSAGE = "Hệ thống đang phục vụ nhiều người cùng lúc, vui lòng thử lại sau ít giây."
BUSY_RETRY_S = 5


def busy_error() -> HTTPException:
    return HTTPException(status_code=503, detail=BUSY_MESSAGE, headers={"Retry-After": str(BUSY_RETRY_S)})


class Lease:
    """Một suất đang giữ. `release` gọi nhiều lần vẫn chỉ trả một suất."""

    def __init__(self, gate: ChatGate) -> None:
        self._gate = gate
        self._lock = threading.Lock()
        self._held = True

    def release(self) -> None:
        with self._lock:
            held, self._held = self._held, False
        if held:
            self._gate._leave()

    def __enter__(self) -> Lease:
        return self

    def __exit__(self, *exc) -> None:
        self.release()


class ChatGate:
    def __init__(self, limit: int) -> None:
        self.limit = limit
        self._lock = threading.Lock()
        self._active = 0

    @property
    def active(self) -> int:
        return self._active

    def enter(self) -> Lease | None:
        """None nếu đã đủ số lượt đồng thời."""
        with self._lock:
            if self._active >= self.limit:
                return None
            self._active += 1
        return Lease(self)

    def _leave(self) -> None:
        with self._lock:
            self._active -= 1


class LeasedStreamingResponse(StreamingResponse):
    """Trả suất khi phản hồi kết thúc, kể cả khi client ngắt trước khi generator kịp chạy dòng đầu tiên."""

    def __init__(self, content, lease: Lease, **kwargs) -> None:
        super().__init__(content, **kwargs)
        self._lease = lease

    async def __call__(self, scope, receive, send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            self._lease.release()

"""Giới hạn số lượt gọi LLM đồng thời của một tiến trình API: quá tải thì báo bận ngay thay vì treo."""
from __future__ import annotations

import threading
from collections.abc import Callable, Generator

from fastapi import HTTPException
from starlette.concurrency import run_in_threadpool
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


class CancellableStream:
    """Bọc generator đồng bộ để hủy được từ luồng khác.

    Gọi thẳng `gen.close()` khi một luồng khác đang chạy generator sẽ ném `ValueError: generator already executing`.
    Ở đây `cancel` chỉ dựng cờ và gọi `on_cancel` (không chờ generator); generator được đóng bởi chính luồng đang chạy
    nó ngay ở mẩu kế tiếp, hoặc bởi `close` khi không còn luồng nào chạy.
    """

    def __init__(self, gen: Generator[str], on_cancel: Callable[[], None]) -> None:
        self._gen = gen
        self._on_cancel = on_cancel
        self._cancelled = threading.Event()
        self._running = threading.Lock()

    def __iter__(self) -> CancellableStream:
        return self

    def __next__(self) -> str:
        with self._running:
            if not self._cancelled.is_set():
                item = next(self._gen)
                if not self._cancelled.is_set():
                    return item
            self._gen.close()
        raise StopIteration

    def cancel(self) -> None:
        self._cancelled.set()
        self._on_cancel()

    def close(self) -> None:
        self.cancel()
        with self._running:
            self._gen.close()


class LeasedStreamingResponse(StreamingResponse):
    """Hủy luồng ngay khi client ngắt kết nối; đóng generator và trả suất khi phản hồi kết thúc theo bất kỳ cách nào."""

    def __init__(self, stream: CancellableStream, lease: Lease, **kwargs) -> None:
        super().__init__(stream, **kwargs)
        self._stream = stream
        self._lease = lease

    async def listen_for_disconnect(self, receive) -> None:
        await super().listen_for_disconnect(receive)
        # Phải hủy ở đây: sau bước này Starlette còn chờ luồng đang chạy generator, có thể bị LLM chặn nhiều giây
        await run_in_threadpool(self._stream.cancel)

    async def __call__(self, scope, receive, send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            try:
                await run_in_threadpool(self._stream.close)
            finally:
                self._lease.release()

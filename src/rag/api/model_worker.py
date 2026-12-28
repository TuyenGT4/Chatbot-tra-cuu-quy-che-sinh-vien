"""Một luồng duy nhất chạy bge-m3 cho cả API, với hàng đợi ưu tiên.

Máy chỉ đủ RAM cho một bản model, và nhiều luồng cùng nhúng trên CPU chỉ làm chậm nhau. Thứ tự: câu hỏi của người dùng,
rồi sửa chunk và xem trước văn bản, sau cùng là nạp văn bản nền. Việc nền được chia thành từng chunk, nên câu hỏi chat
phải chờ nhiều nhất một chunk.
"""
from __future__ import annotations

import itertools
import logging
import queue
import threading
from collections.abc import Callable, Sequence
from concurrent.futures import Future
from concurrent.futures import TimeoutError as FutureTimeout
from enum import IntEnum
from typing import Any, TypeVar

logger = logging.getLogger(__name__)
T = TypeVar("T")


class Priority(IntEnum):
    QUERY = 0
    EDIT = 1
    INGESTION = 2


class EmbedTimeout(Exception):
    """Quá hạn chờ bge-m3 (tính cả thời gian xếp hàng)."""


class ModelWorker:
    def __init__(self, inner) -> None:
        self._inner = inner
        self.dim = inner.dim
        self._queue: queue.PriorityQueue = queue.PriorityQueue()
        self._seq = itertools.count()  # cùng mức ưu tiên thì ai đến trước chạy trước
        self._thread: threading.Thread | None = None
        self._start_lock = threading.Lock()

    def view(self, priority: Priority, timeout_s: float | None = None) -> EmbedderView:
        return EmbedderView(self, priority, timeout_s)

    def run(self, call: Callable[[Any], T], priority: Priority, timeout_s: float | None = None) -> T:
        """Chạy `call(model)` trên luồng model rồi trả kết quả. Quá hạn thì ném EmbedTimeout; việc chưa bắt đầu bị bỏ."""
        if threading.current_thread() is self._thread:  # gọi lồng từ một việc đang chạy: nhường việc gấp hơn trước
            self._run_more_urgent_than(priority)
            return call(self._inner)
        self._ensure_thread()
        future: Future[T] = Future()
        self._queue.put((int(priority), next(self._seq), future, call))
        try:
            return future.result(timeout=timeout_s)
        except FutureTimeout:
            if future.done():  # chính `call` ném TimeoutError
                raise
            future.cancel()
            logger.warning("Chờ bge-m3 quá %s giây (ưu tiên %s)", timeout_s, priority.name)
            raise EmbedTimeout from None

    def _ensure_thread(self) -> None:
        with self._start_lock:
            if self._thread is None:
                self._thread = threading.Thread(target=self._loop, name="bge-m3", daemon=True)
                self._thread.start()

    def _loop(self) -> None:
        while True:
            self._execute(self._queue.get())

    def _execute(self, item: tuple) -> None:
        _, _, future, call = item
        if not future.set_running_or_notify_cancel():
            return
        try:
            future.set_result(call(self._inner))
        except BaseException as exc:  # noqa: BLE001 — chuyển lỗi về luồng đang chờ, luồng model phải sống tiếp
            future.set_exception(exc)

    def _run_more_urgent_than(self, priority: Priority) -> None:
        while True:
            try:
                item = self._queue.get_nowait()
            except queue.Empty:
                return
            if item[0] >= priority:
                self._queue.put(item)
                return
            self._execute(item)


class EmbedderView:
    """Cùng giao diện với BgeM3Embedder, gắn sẵn mức ưu tiên và hạn chờ."""

    def __init__(self, worker: ModelWorker, priority: Priority, timeout_s: float | None) -> None:
        self._worker, self._priority, self.timeout_s = worker, priority, timeout_s
        self.dim = worker.dim

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        if self._priority is Priority.INGESTION:  # từng chunk một, để câu hỏi chat chen vào giữa được
            return [self._worker.run(lambda m, t=t: m.encode([t]), self._priority, self.timeout_s)[0] for t in texts]
        return self._worker.run(lambda m: m.encode(texts), self._priority, self.timeout_s)

    def count_tokens(self, text: str) -> int:
        return self._worker.run(lambda m: m.count_tokens(text), self._priority, self.timeout_s)

    def session(self, call: Callable[[Callable[[str], int]], T]) -> T:
        """Chạy cả một lượt cắt chunk trên luồng model: hàng trăm lần đếm token chỉ xếp hàng một lần."""
        return self._worker.run(lambda _: call(self.count_tokens), self._priority, self.timeout_s)

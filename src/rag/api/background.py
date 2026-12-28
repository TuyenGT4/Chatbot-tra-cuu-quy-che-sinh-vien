"""Các luồng nền của API: worker nạp văn bản và vòng đồng bộ chỉ mục BM25, prompt giữa nhiều tiến trình API."""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from typing import Any

from .ingestion_service import STOPPED, IngestionService

logger = logging.getLogger(__name__)

POLL_S = 30.0
STOP_WAIT_S = 15.0
_WORKER_LOCK_KEY = 7_201_002  # advisory lock: chỉ một tiến trình API chạy job nạp


class PeriodicSync:
    """Mỗi chu kỳ gọi các hàm đồng bộ; một hàm lỗi (vd. DB mất kết nối) thì ghi log và thử lại ở chu kỳ sau."""

    def __init__(self, *tasks: Callable[[], Any], interval_s: float = POLL_S) -> None:
        self._tasks, self._interval = tasks, interval_s
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="periodic-sync", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(STOP_WAIT_S)

    def _loop(self) -> None:
        while not self._stop.wait(self._interval):
            for task in self._tasks:
                try:
                    task()
                except Exception:  # noqa: BLE001
                    logger.warning("Đồng bộ nền lỗi, thử lại sau %.0f giây", self._interval, exc_info=True)


class IngestionWorker:
    """Chạy tuần tự các job nạp. Quyền chạy là một advisory lock gắn với một kết nối riêng, nên tiến trình chết là nhả."""

    def __init__(self, service: IngestionService, connect: Callable[[], Any], interval_s: float = POLL_S) -> None:
        self._service, self._connect, self._interval = service, connect, interval_s
        self._thread = threading.Thread(target=self._loop, name="ingestion-worker", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._service.stopping.set()
        self._service.wake.set()
        self._thread.join(STOP_WAIT_S)

    def _loop(self) -> None:
        while not self._service.stopping.is_set():
            try:
                with self._connect() as conn:
                    if conn.execute("SELECT pg_try_advisory_lock(%s)", [_WORKER_LOCK_KEY]).fetchone()[0]:
                        self._work(conn)
            except Exception:  # noqa: BLE001 — DB khởi động lại, mất kết nối...
                logger.warning("Worker nạp văn bản mất kết nối, thử lại sau %.0f giây", self._interval, exc_info=True)
            self._service.stopping.wait(self._interval)

    def _work(self, conn) -> None:
        if n := self._service.repo.recover(STOPPED):
            logger.warning("%d job nạp dở dang từ lần chạy trước được đánh dấu lỗi", n)
        while not self._service.stopping.is_set():
            self._service.wake.clear()
            conn.execute("SELECT 1")  # kết nối giữ khóa còn sống mới được nhận job
            while not self._service.stopping.is_set() and self._service.run_next():
                pass
            self._service.wake.wait(self._interval)

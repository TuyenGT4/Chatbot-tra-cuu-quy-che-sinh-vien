"""Đếm token và nhúng lại MỘT chunk bằng bge-m3 đang nạp sẵn trong API.

Toàn API chỉ có một suất: đang bận thì báo ngay, không xếp hàng, nên một câu hỏi chat phải chờ nhiều nhất một chunk.
Quá hạn thì bỏ kết quả. Python không dừng được luồng đang chạy, nên suất chỉ được trả lại khi luồng đó xong thật.
Lớp này không chạm DB: hết giờ hay lỗi đều để nguyên dữ liệu cũ.
"""
from __future__ import annotations

import logging
import math
import threading
from collections.abc import Sequence
from concurrent.futures import Future
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass
from typing import Protocol

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_S = 30.0
MAX_TOKENS = 480  # trần của scripts/chunk.py


class ReembedBusy(Exception):
    """Đang nhúng lại một chunk khác."""


class ReembedTimeout(Exception):
    """Quá hạn chờ; kết quả (nếu có) bị bỏ."""


class TokenEmbedder(Protocol):
    dim: int

    def encode(self, texts: Sequence[str]) -> list[list[float]]: ...

    def count_tokens(self, text: str) -> int: ...


@dataclass(frozen=True)
class Embedded:
    n_tokens: int
    vector: list[float] | None  # None = vượt trần token nên chưa nhúng


class Reembedder:
    def __init__(self, embedder: TokenEmbedder, timeout_s: float = DEFAULT_TIMEOUT_S,
                 max_tokens: int = MAX_TOKENS) -> None:
        self._embedder = embedder
        self.timeout_s = timeout_s
        self.max_tokens = max_tokens
        self._slot = threading.Lock()

    def embed(self, text: str, allow_over_limit: bool = False) -> Embedded:
        if not self._slot.acquire(blocking=False):
            raise ReembedBusy
        future: Future[Embedded] = Future()
        expired = threading.Event()

        def work() -> None:
            try:
                future.set_result(self._compute(text, allow_over_limit, expired))
            except Exception as exc:  # noqa: BLE001 — chuyển lỗi về luồng đang chờ
                future.set_exception(exc)
            finally:
                self._slot.release()

        try:
            # daemon: luồng bị treo không chặn việc tắt API
            threading.Thread(target=work, name="reembed", daemon=True).start()
        except RuntimeError:
            self._slot.release()
            raise
        try:
            return future.result(timeout=self.timeout_s)
        except FutureTimeout:
            expired.set()
            logger.warning("Nhúng lại chunk quá %.0f giây, bỏ kết quả", self.timeout_s)
            raise ReembedTimeout from None

    def _compute(self, text: str, allow_over_limit: bool, expired: threading.Event) -> Embedded:
        n_tokens = self._embedder.count_tokens(text)
        if expired.is_set() or (n_tokens > self.max_tokens and not allow_over_limit):
            return Embedded(n_tokens, None)
        vector = [float(v) for v in self._embedder.encode([text])[0]]
        if len(vector) != self._embedder.dim or not all(map(math.isfinite, vector)):
            raise ValueError("bge-m3 trả vector không hợp lệ")
        return Embedded(n_tokens, vector)

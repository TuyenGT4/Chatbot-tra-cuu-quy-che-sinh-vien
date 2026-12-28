"""Các dịch vụ dùng chung của API, dựng một lần khi khởi động (lifespan) rồi gắn vào `app.state.services`.

`build_services()` nạp sẵn bge-m3 và dựng chỉ mục BM25 trong RAM để request đầu tiên không bị cold-start.
Test truyền `Services` giả vào `create_app(services=...)` nên không cần DB, model hay Gemini.
"""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import Request

from ..generation.pipeline import RAGPipeline
from ..generation.query_rewrite import QueryRewriter
from .playground import Playground
from .repository import ChatRepository
from .repository_admin import AdminRepository
from .repository_ops import OpsRepository

logger = logging.getLogger(__name__)

WARMUP_TEXT = "khởi động"


@dataclass
class Services:
    pipeline: RAGPipeline
    rewriter: QueryRewriter
    repo: ChatRepository
    db_ok: Callable[[], bool]
    index_size: Callable[[], int | None]
    rewrite_turns: int = 3
    admin: AdminRepository | None = None  # None = trang quản trị chưa bật (test/giả lập)
    rebuild_index: Callable[[], None] = lambda: None  # dựng lại BM25 sau khi admin đổi trạng thái văn bản
    index_synced_at: Callable[[], datetime | None] = lambda: None
    ops: OpsRepository | None = None  # thống kê, nhật ký; None = chưa bật như `admin`
    playground: Playground | None = None

    @property
    def primary_provider(self) -> str | None:
        names = self.pipeline.llm.provider_names
        return names[0] if names else None


class SyncedIndex:
    """Dựng lại BM25 và ghi nhớ thời điểm lần dựng THÀNH CÔNG gần nhất.

    `rebuild_bm25_index` dựng xong chỉ mục mới rồi mới thay tham chiếu, nên `/api/chat` luôn thấy một chỉ mục đầy đủ
    (cũ hoặc mới). Các lần dựng được `admin_service.ADMIN_LOCK` xếp hàng. Mốc thời gian chỉ nằm trong RAM như chỉ mục.
    """

    def __init__(self, rebuild: Callable[[], None]) -> None:
        self._rebuild = rebuild
        self.synced_at: datetime | None = None

    def rebuild(self) -> None:
        self._rebuild()
        self.synced_at = datetime.now(UTC)


class LockedEmbedder:
    """Tuần tự hóa việc nhúng: bge-m3 chạy trên CPU, nhiều luồng cùng nhúng chỉ làm chậm và tốn RAM."""

    def __init__(self, inner) -> None:
        self._inner = inner
        self._lock = threading.Lock()
        self.dim = inner.dim

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        with self._lock:
            return self._inner.encode(texts)


def build_services() -> Services:
    from ..config import get_settings
    from ..db import get_pool, healthcheck
    from ..embedder import BgeM3Embedder
    from ..generation.llm_client import build_llm_client
    from ..retrieval.retriever import HybridRetriever
    from .repository import PgChatRepository
    from .repository_admin import PgAdminRepository
    from .repository_ops import PgOpsRepository

    s = get_settings()
    pool = get_pool()
    embedder = LockedEmbedder(BgeM3Embedder(s.embedding_model, s.embedding_dim, s.embedding_batch_size))
    embedder.encode([WARMUP_TEXT])  # tải model + chạy thử một lần
    retriever = HybridRetriever(pool, embedder, top_k=s.retrieval_top_k)
    index = SyncedIndex(retriever.rebuild_bm25_index)
    index.rebuild()
    llm = build_llm_client(s)
    logger.info("API sẵn sàng: %d chunk trong chỉ mục BM25, LLM %s", len(retriever.bm25_index), llm.provider_names)
    return Services(
        pipeline=RAGPipeline(retriever, llm, threshold=s.similarity_threshold),
        rewriter=QueryRewriter(llm, max_turns=s.rewrite_history_turns),
        repo=PgChatRepository(pool),
        db_ok=healthcheck,
        index_size=lambda: len(retriever.bm25_index),
        rewrite_turns=s.rewrite_history_turns,
        admin=PgAdminRepository(pool),
        rebuild_index=index.rebuild,
        index_synced_at=lambda: index.synced_at,
        ops=PgOpsRepository(pool),
        playground=Playground(retriever),  # chỉ mục toàn bộ chunk chỉ dựng khi dùng tới
    )


def get_services(request: Request) -> Services:
    return request.app.state.services

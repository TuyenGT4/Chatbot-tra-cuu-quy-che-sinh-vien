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
from typing import Any

from fastapi import Request

from ..generation.pipeline import RAGPipeline
from ..generation.query_rewrite import QueryRewriter
from .playground import Playground
from .reembed import Reembedder
from .repository import ChatRepository
from .repository_admin import AdminRepository
from .repository_chunks import ChunkRepository
from .repository_governance import GovernanceRepository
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
    # Dựng BM25 từ kết nối (giao dịch) được đưa vào, trả hàm thay chỉ mục để gọi sau khi commit
    prepare_index: Callable[[Any], Callable[[], None]] = lambda conn: lambda: None
    index_synced_at: Callable[[], datetime | None] = lambda: None
    ops: OpsRepository | None = None  # thống kê, nhật ký; None = chưa bật như `admin`
    playground: Playground | None = None
    chunks: ChunkRepository | None = None
    reembedder: Reembedder | None = None
    governance: GovernanceRepository | None = None

    @property
    def primary_provider(self) -> str | None:
        names = self.pipeline.llm.provider_names
        return names[0] if names else None


class SyncedIndex:
    """Dựng BM25 và ghi nhớ thời điểm lần thay chỉ mục THÀNH CÔNG gần nhất.

    Tách hai bước để dựng ngay trong giao dịch của admin rồi chỉ thay chỉ mục sau khi commit; `/api/chat` luôn thấy một
    chỉ mục đầy đủ (cũ hoặc mới). `admin_service.ADMIN_LOCK` xếp hàng các lần dựng. Mốc thời gian chỉ nằm trong RAM.
    """

    def __init__(self, load: Callable[[Any], Any], install: Callable[[Any], None]) -> None:
        self._load = load
        self._install = install
        self.synced_at: datetime | None = None

    def prepare(self, conn) -> Callable[[], None]:
        index = self._load(conn)

        def install() -> None:
            self._install(index)
            self.synced_at = datetime.now(UTC)
        return install


class LockedEmbedder:
    """Tuần tự hóa việc nhúng: bge-m3 chạy trên CPU, nhiều luồng cùng nhúng chỉ làm chậm và tốn RAM."""

    def __init__(self, inner) -> None:
        self._inner = inner
        self._lock = threading.Lock()
        self.dim = inner.dim

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        with self._lock:
            return self._inner.encode(texts)

    def count_tokens(self, text: str) -> int:
        with self._lock:  # tokenizer dùng chung với encode, không an toàn khi gọi đồng thời
            return self._inner.count_tokens(text)


def build_services() -> Services:
    from ..config import get_settings
    from ..db import get_pool, healthcheck
    from ..embedder import BgeM3Embedder
    from ..generation.llm_client import build_llm_client
    from ..retrieval.bm25_search import load_bm25_index
    from ..retrieval.retriever import HybridRetriever
    from .repository import PgChatRepository
    from .repository_admin import PgAdminRepository
    from .repository_chunks import PgChunkRepository
    from .repository_governance import PgGovernanceRepository
    from .repository_ops import PgOpsRepository

    s = get_settings()
    pool = get_pool()
    embedder = LockedEmbedder(BgeM3Embedder(s.embedding_model, s.embedding_dim, s.embedding_batch_size))
    embedder.encode([WARMUP_TEXT])  # tải model + chạy thử một lần
    retriever = HybridRetriever(pool, embedder, top_k=s.retrieval_top_k)
    index = SyncedIndex(load_bm25_index, retriever.install_bm25_index)
    with pool.connection() as conn:
        index.prepare(conn)()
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
        prepare_index=index.prepare,
        index_synced_at=lambda: index.synced_at,
        ops=PgOpsRepository(pool),
        playground=Playground(retriever),  # chỉ mục toàn bộ chunk chỉ dựng khi dùng tới
        chunks=PgChunkRepository(pool),
        reembedder=Reembedder(embedder, s.reembed_timeout_s),
        governance=PgGovernanceRepository(pool),
    )


def get_services(request: Request) -> Services:
    return request.app.state.services

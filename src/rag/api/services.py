"""Các dịch vụ dùng chung của API, dựng một lần khi khởi động (lifespan) rồi gắn vào `app.state.services`.

`build_services()` nạp sẵn bge-m3 và dựng chỉ mục BM25 trong RAM để request đầu tiên không bị cold-start.
Test truyền `Services` giả vào `create_app(services=...)` nên không cần DB, model hay Gemini.
"""
from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, Protocol

from fastapi import Request

from ..generation.pipeline import RAGPipeline
from ..generation.query_rewrite import QueryRewriter
from ..migrate import applied_versions, load_migrations
from .chat_gate import ChatGate
from .ingestion_service import IngestionService
from .model_worker import ModelWorker, Priority
from .playground import Playground
from .prompt_store import PromptStore
from .reembed import Reembedder
from .repository import ChatRepository
from .repository_admin import AdminRepository
from .repository_chunks import ChunkRepository
from .repository_governance import GovernanceRepository
from .repository_ops import OpsRepository

if TYPE_CHECKING:
    from .repository_users import PgUserRepository

logger = logging.getLogger(__name__)

WARMUP_TEXT = "khởi động"
DEFAULT_MAX_CHATS = 8


class BackgroundTask(Protocol):
    def start(self) -> None: ...

    def stop(self) -> None: ...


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
    users: PgUserRepository | None = None
    prompts: PromptStore | None = None
    ingestion: IngestionService | None = None
    chat_gate: ChatGate = field(default_factory=lambda: ChatGate(DEFAULT_MAX_CHATS))
    index_version: Callable[[], int | None] = lambda: None         # phiên bản BM25 ghi trong DB
    index_loaded_version: Callable[[], int | None] = lambda: None  # phiên bản tiến trình này đang dùng
    background: Sequence[BackgroundTask] = ()                      # lifespan khởi động và dừng

    @property
    def primary_provider(self) -> str | None:
        names = self.pipeline.llm.provider_names
        return names[0] if names else None


INDEX_VERSION_KEY = "bm25_index_version"


def read_index_version(conn) -> int | None:
    row = conn.execute("SELECT value FROM system_metadata WHERE key = %s", [INDEX_VERSION_KEY]).fetchone()
    return row and row[0]


def bump_index_version(conn) -> int:
    return conn.execute("INSERT INTO system_metadata (key, value) VALUES (%s, 1) ON CONFLICT (key) DO UPDATE "
                        "SET value = system_metadata.value + 1, updated_at = now() RETURNING value",
                        [INDEX_VERSION_KEY]).fetchone()[0]


class SyncedIndex:
    """Dựng BM25 và ghi nhớ thời điểm lần thay chỉ mục THÀNH CÔNG gần nhất.

    Tách hai bước để dựng ngay trong giao dịch của admin rồi chỉ thay chỉ mục sau khi commit; `/api/chat` luôn thấy một
    chỉ mục đầy đủ (cũ hoặc mới). `admin_service.ADMIN_LOCK` xếp hàng các lần dựng. Mốc thời gian chỉ nằm trong RAM.
    `bump` tăng `bm25_index_version` trong cùng giao dịch, để tiến trình API khác biết mà dựng lại (`refresh`).
    """

    def __init__(self, load: Callable[[Any], Any], install: Callable[[Any], None],
                 bump: Callable[[Any], int] | None = None) -> None:
        self._load = load
        self._install = install
        self._bump = bump
        self.synced_at: datetime | None = None
        self.version: int | None = None

    def _installer(self, index: Any, version: int | None) -> Callable[[], None]:
        def install() -> None:
            self._install(index)
            self.version = version
            self.synced_at = datetime.now(UTC)
        return install

    def prepare(self, conn) -> Callable[[], None]:
        # Tăng phiên bản TRƯỚC khi nạp: khóa dòng phiên bản bắt tiến trình ghi sau chờ tiến trình trước commit, nên
        # chỉ mục mang phiên bản mới hơn luôn thấy đủ thay đổi của bản cũ hơn.
        version = self._bump(conn) if self._bump else None
        return self._installer(self._load(conn), version)

    def refresh(self, conn) -> bool:
        """Nạp lại nếu DB có phiên bản khác bản đang dùng. Người gọi giữ ADMIN_LOCK."""
        version = read_index_version(conn)  # đọc trước khi nạp: lệch thì chỉ dựng thừa một lần, không bỏ sót
        if self.synced_at is not None and version == self.version:
            return False
        self._installer(self._load(conn), version)()
        return True


def require_schema(conn) -> None:
    """Dừng sớm, nói rõ việc cần làm, thay vì lỗi thiếu bảng sau khi đã nạp model."""
    applied = applied_versions(conn)
    if missing := [m.name for m in load_migrations() if m.version not in applied]:
        raise RuntimeError(f"DB còn thiếu migration {', '.join(missing)}. Sao lưu rồi chạy: python -m rag.migrate up")


def build_services() -> Services:
    import psycopg

    from ..config import get_settings
    from ..db import get_pool, healthcheck
    from ..embedder import BgeM3Embedder
    from ..generation.llm_client import build_llm_client
    from ..retrieval.bm25_search import load_bm25_index
    from ..retrieval.retriever import HybridRetriever
    from .admin_service import ADMIN_LOCK
    from .background import IngestionWorker, PeriodicSync
    from .prompt_store import PgPromptRepository
    from .repository import PgChatRepository
    from .repository_admin import PgAdminRepository
    from .repository_chunks import PgChunkRepository
    from .repository_governance import PgGovernanceRepository
    from .repository_ingestion import PgIngestionRepository
    from .repository_ops import PgOpsRepository
    from .repository_users import PgUserRepository

    s = get_settings()
    pool = get_pool()
    with pool.connection() as conn:
        require_schema(conn)
    model = ModelWorker(BgeM3Embedder(s.embedding_model, s.embedding_dim, s.embedding_batch_size))
    query_embedder = model.view(Priority.QUERY, s.embed_timeout_s)
    model.view(Priority.QUERY).encode([WARMUP_TEXT])  # tải model + chạy thử một lần, không tính hạn chờ
    retriever = HybridRetriever(pool, query_embedder, top_k=s.retrieval_top_k)
    playground = Playground(retriever)  # chỉ mục toàn bộ chunk chỉ dựng khi dùng tới
    index = SyncedIndex(load_bm25_index, retriever.install_bm25_index, bump_index_version)

    def sync_index() -> None:
        with ADMIN_LOCK, pool.connection() as conn:
            if index.refresh(conn):
                playground.reset()

    def db_index_version() -> int | None:
        with pool.connection() as conn:
            return read_index_version(conn)

    sync_index()
    prompts = PromptStore(PgPromptRepository(pool))
    prompts.start()
    ingestion = IngestionService(
        PgIngestionRepository(pool), model.view(Priority.EDIT), model.view(Priority.INGESTION), index.prepare,
        lambda: get_settings().chunks_path, s.ingest_batch_size, playground.reset)
    llm = build_llm_client(s)
    # Logger của uvicorn: logger "rag" không có handler ở mức INFO nên dòng này sẽ không hiện trong logs/api.log
    logging.getLogger("uvicorn.error").info("API sẵn sàng: %d chunk trong chỉ mục BM25, LLM %s",
                                            len(retriever.bm25_index), " -> ".join(llm.provider_names))
    return Services(
        pipeline=RAGPipeline(retriever, llm, threshold=s.similarity_threshold,
                             system_prompt=lambda: prompts.text("system_prompt")),
        rewriter=QueryRewriter(llm, max_turns=s.rewrite_history_turns, prompt=lambda: prompts.text("query_rewrite")),
        repo=PgChatRepository(pool),
        db_ok=healthcheck,
        index_size=lambda: len(retriever.bm25_index),
        rewrite_turns=s.rewrite_history_turns,
        admin=PgAdminRepository(pool),
        prepare_index=index.prepare,
        index_synced_at=lambda: index.synced_at,
        ops=PgOpsRepository(pool),
        playground=playground,
        chunks=PgChunkRepository(pool),
        reembedder=Reembedder(model.view(Priority.EDIT), s.reembed_timeout_s),
        governance=PgGovernanceRepository(pool),
        users=PgUserRepository(pool),
        prompts=prompts,
        ingestion=ingestion,
        chat_gate=ChatGate(s.max_concurrent_chats),
        index_version=db_index_version,
        index_loaded_version=lambda: index.version,
        background=(IngestionWorker(ingestion, lambda: psycopg.connect(s.dsn, autocommit=True)),
                    PeriodicSync(sync_index, prompts.refresh)),
    )


def get_services(request: Request) -> Services:
    return request.app.state.services

"""Đối tượng giả cho test API: kho dữ liệu trong bộ nhớ (cùng giao diện ChatRepository) và dựng Services giả.

Chỉ dùng văn bản [MOCK] (RULES.md §1).
"""
import os
import sys
import uuid
from datetime import date, datetime, timezone
from threading import Lock

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from generation_fakes import MOCK_SO_HIEU, FakeProvider, FakeRetriever, mock_chunk  # noqa: E402

from rag.api.repository import DocumentRecord, MessageRecord, SessionRecord  # noqa: E402
from rag.api.services import Services  # noqa: E402
from rag.generation.llm_client import FallbackLLMClient  # noqa: E402
from rag.generation.pipeline import RAGPipeline  # noqa: E402
from rag.generation.query_rewrite import QueryRewriter  # noqa: E402

GOOD_ANSWER = f"[MOCK] Ý trả lời [{MOCK_SO_HIEU} - Điều 1]."


class MemoryRepository:
    def __init__(self, documents=None):
        self.sessions: dict[str, SessionRecord] = {}
        self.messages: dict[str, list[MessageRecord]] = {}
        self.extras: list[dict] = []  # tham số đầy đủ của từng add_message, để test kiểm tra
        self.documents = documents or []
        self._ids = iter(range(1, 10_000))
        self._lock = Lock()
        self.fail_on = None  # tên phương thức sẽ ném lỗi

    def _maybe_fail(self, name):
        if self.fail_on == name:
            raise RuntimeError("[MOCK] lỗi DB")

    def create_session(self):
        self._maybe_fail("create_session")
        rec = SessionRecord(str(uuid.uuid4()), datetime.now(timezone.utc))
        self.sessions[rec.id] = rec
        self.messages[rec.id] = []
        return rec

    def get_session(self, session_id):
        return self.sessions.get(session_id)

    def recent_messages(self, session_id, limit):
        self._maybe_fail("recent_messages")
        return list(self.messages[session_id][-limit:])

    def count_messages(self, session_id):
        return len(self.messages[session_id])

    def session_messages(self, session_id):
        return list(self.messages[session_id])

    def add_message(self, session_id, role, content, **extra):
        self._maybe_fail("add_message:" + role)
        with self._lock:
            mid = next(self._ids)
        self.messages[session_id].append(
            MessageRecord(mid, role, content, extra.get("status"), extra.get("sources"), extra.get("warnings"),
                          datetime.now(timezone.utc))
        )
        self.extras.append({"session_id": session_id, "role": role, "content": content, **extra})
        return mid

    def list_documents(self):
        return list(self.documents)


def make_document(i=1):
    return DocumentRecord(f"mock_doc_{i:02d}", f"90{i}/QĐ-MOCK", f"[MOCK_DOC_{i:02d}] Văn bản giả lập",
                          "mock_chu_de", "[MOCK] từ năm học A", date(2026, 1, 1), 3)


def make_services(chunks=None, answer=GOOD_ANSWER, answer_provider=None, rewrite_text="[MOCK] câu độc lập",
                  threshold=0.5, repo=None, db_ok=True):
    """Trả (services, repo, answer_provider, rewrite_provider, retriever)."""
    chunks = [mock_chunk(article="Điều 1", chunk_id="c1")] if chunks is None else chunks
    answer_provider = answer_provider or FakeProvider("fake:answer", text=answer)
    rewrite_provider = FakeProvider("fake:rewrite", text=rewrite_text)
    retriever = FakeRetriever(chunks)
    repo = repo or MemoryRepository()
    svc = Services(
        pipeline=RAGPipeline(retriever, FallbackLLMClient([answer_provider]), threshold=threshold),
        rewriter=QueryRewriter(FallbackLLMClient([rewrite_provider]), max_turns=3),
        repo=repo,
        db_ok=lambda: db_ok,
        index_size=lambda: 42,
        rewrite_turns=3,
    )
    return svc, repo, answer_provider, rewrite_provider, retriever

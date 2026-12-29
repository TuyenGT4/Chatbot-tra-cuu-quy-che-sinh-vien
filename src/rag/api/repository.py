"""Truy cập DB đồng bộ (psycopg_pool) cho phiên chat, tin nhắn và danh sách văn bản.

Các hàm là đồng bộ: endpoint khai báo bằng `def` (hoặc generator của StreamingResponse) nên FastAPI/Starlette
chạy chúng trên threadpool, không chặn event loop. Toàn bộ truy vấn dùng tham số hóa (%s), không nối chuỗi.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Protocol

from psycopg.types.json import Jsonb

from ..generation.query_rewrite import Turn

ASSISTANT_ERROR = "error"
# Nội dung của lượt bị dừng. Trong DB lượt này vẫn mang status `error` (thống kê quản trị không đổi)
STOPPED_MESSAGE = "Phản hồi đã được dừng trước khi hoàn tất."
MAX_SESSION_MESSAGES = 200


@dataclass(frozen=True)
class SessionRecord:
    id: str
    created_at: datetime


@dataclass(frozen=True)
class MessageRecord:
    id: int
    role: str
    content: str
    status: str | None
    sources: list[dict[str, Any]] | None
    warnings: list[str] | None
    created_at: datetime


@dataclass(frozen=True)
class DocumentRecord:
    doc_id: str
    so_hieu: str | None
    doc_title: str | None
    chu_de: str | None
    ap_dung: str | None
    effective_date: date | None
    n_chunks: int


class ChatRepository(Protocol):
    def create_session(self) -> SessionRecord: ...

    def get_session(self, session_id: str) -> SessionRecord | None: ...

    def recent_messages(self, session_id: str, limit: int) -> list[MessageRecord]: ...

    def count_messages(self, session_id: str) -> int: ...

    def session_messages(self, session_id: str) -> list[MessageRecord]: ...

    def add_message(self, session_id: str, role: str, content: str, **extra: Any) -> int: ...

    def list_documents(self) -> list[DocumentRecord]: ...


def pair_turns(messages: Sequence[MessageRecord], max_turns: int) -> list[Turn]:
    """Ghép (câu hỏi user, câu trả lời assistant) liền kề thành lượt; bỏ lượt lỗi hoặc thiếu câu trả lời."""
    turns: list[Turn] = []
    pending: MessageRecord | None = None
    for m in messages:
        if m.role == "user":
            pending = m
        elif m.role == "assistant" and pending is not None:
            if m.status != ASSISTANT_ERROR:
                turns.append(Turn(pending.content, m.content))
            pending = None
    return turns[-max_turns:]


_MESSAGE_COLUMNS = "id, role, content, status, sources, warnings, created_at"
_DOCUMENTS_SQL = """
SELECT d.doc_id, d.so_hieu, d.doc_title, d.chu_de, d.ap_dung, d.effective_date,
       count(c.chunk_id) FILTER (WHERE c.tim_kiem_mac_dinh) AS n_chunks
FROM documents d LEFT JOIN chunks c ON c.doc_id = d.doc_id
WHERE d.is_active
GROUP BY d.doc_id
HAVING count(c.chunk_id) FILTER (WHERE c.tim_kiem_mac_dinh) > 0
ORDER BY d.so_hieu, d.doc_id
"""


def _message(row) -> MessageRecord:
    return MessageRecord(*row)


class PgChatRepository:
    def __init__(self, pool) -> None:
        self.pool = pool

    def create_session(self) -> SessionRecord:
        with self.pool.connection() as conn:
            row = conn.execute("INSERT INTO chat_sessions DEFAULT VALUES RETURNING id, created_at").fetchone()
        return SessionRecord(str(row[0]), row[1])

    def get_session(self, session_id: str) -> SessionRecord | None:
        with self.pool.connection() as conn:
            row = conn.execute("SELECT id, created_at FROM chat_sessions WHERE id = %s", [session_id]).fetchone()
        return SessionRecord(str(row[0]), row[1]) if row else None

    def recent_messages(self, session_id: str, limit: int) -> list[MessageRecord]:
        sql = (
            f"SELECT {_MESSAGE_COLUMNS} FROM (SELECT {_MESSAGE_COLUMNS} FROM chat_messages "
            "WHERE session_id = %s ORDER BY id DESC LIMIT %s) t ORDER BY id"
        )
        with self.pool.connection() as conn:
            return [_message(r) for r in conn.execute(sql, [session_id, limit]).fetchall()]

    def count_messages(self, session_id: str) -> int:
        with self.pool.connection() as conn:
            return conn.execute("SELECT count(*) FROM chat_messages WHERE session_id = %s", [session_id]).fetchone()[0]

    def session_messages(self, session_id: str) -> list[MessageRecord]:
        return self.recent_messages(session_id, MAX_SESSION_MESSAGES)

    def add_message(self, session_id: str, role: str, content: str, **extra: Any) -> int:
        """Lưu một tin nhắn và cập nhật last_active_at của phiên trong cùng giao dịch."""
        sql = (
            "INSERT INTO chat_messages (session_id, role, content, standalone_question, status, sources, "
            "warnings, top_score, provider, timings_ms, retrieval_trace) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id"
        )
        params = [
            session_id, role, content, extra.get("standalone_question"), extra.get("status"),
            _jsonb(extra.get("sources")), _jsonb(extra.get("warnings")), extra.get("top_score"),
            extra.get("provider"), _jsonb(extra.get("timings_ms")), _jsonb(extra.get("retrieval_trace")),
        ]
        with self.pool.connection() as conn:
            msg_id = conn.execute(sql, params).fetchone()[0]
            conn.execute("UPDATE chat_sessions SET last_active_at = now() WHERE id = %s", [session_id])
        return msg_id

    def list_documents(self) -> list[DocumentRecord]:
        with self.pool.connection() as conn:
            return [DocumentRecord(*r) for r in conn.execute(_DOCUMENTS_SQL).fetchall()]


def _jsonb(value: Any):
    return None if value is None else Jsonb(value)

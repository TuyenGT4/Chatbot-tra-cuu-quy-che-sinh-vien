"""Truy cập DB cho audit log, xuất golden set và dọn phiên chat."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any, Protocol

from psycopg.rows import dict_row

from .audit import Actor, AuditEntry, insert_audit, write_transaction
from .repository import MAX_SESSION_MESSAGES
from .repository_ops import LOCAL_TZ

NEAR_LIMIT_FROM = 180


@dataclass(frozen=True)
class AuditFilter:
    limit: int = 50
    offset: int = 0
    action: str | None = None
    admin_username: str | None = None
    target_type: str | None = None
    target_id: str | None = None
    date_from: date | None = None
    date_to: date | None = None


@dataclass(frozen=True)
class CleanupReport:
    sessions: int
    messages: int


class CleanupMismatch(Exception):
    """Số phiên sẽ xóa khác số admin đã thấy khi chạy thử."""

    def __init__(self, actual: int) -> None:
        super().__init__(actual)
        self.actual = actual


class GovernanceRepository(Protocol):
    def audit_logs(self, flt: AuditFilter) -> tuple[Sequence[Mapping[str, Any]], int]: ...

    def questions(self, message_ids: Sequence[int]) -> dict[int, str]: ...

    def chunk_refs(self, chunk_ids: Sequence[str]) -> dict[str, Mapping[str, Any]]: ...

    def session_stats(self) -> Mapping[str, Any]: ...

    def preview_cleanup(self, older_than_days: int) -> CleanupReport: ...

    def cleanup(self, older_than_days: int, expected_sessions: int, actor: Actor) -> CleanupReport: ...


def build_audit_where(flt: AuditFilter) -> tuple[str, list[Any]]:
    clauses, params = ["TRUE"], []
    for column in ("action", "admin_username", "target_type", "target_id"):
        if value := getattr(flt, column):
            clauses.append(f"{column} = %s")
            params.append(value)
    if flt.date_from:
        clauses.append(f"created_at >= (%s::date)::timestamp AT TIME ZONE '{LOCAL_TZ}'")
        params.append(flt.date_from)
    if flt.date_to:
        clauses.append(f"created_at < (%s::date + 1)::timestamp AT TIME ZONE '{LOCAL_TZ}'")
        params.append(flt.date_to)
    return " AND ".join(clauses), params


# Tính theo lần hoạt động cuối: phiên cũ nhưng vẫn đang dùng thì không bị xóa
_EXPIRED = "last_active_at < now() - make_interval(days => %s)"
_STATS_SQL = f"""
SELECT count(*) AS total_sessions, COALESCE(sum(m.n), 0)::bigint AS total_messages,
       count(*) FILTER (WHERE s.{_EXPIRED}) AS older_than_30_days,
       count(*) FILTER (WHERE s.{_EXPIRED}) AS older_than_90_days,
       count(*) FILTER (WHERE m.n >= %s) AS near_limit, min(s.last_active_at) AS oldest_active_at
FROM chat_sessions s
CROSS JOIN LATERAL (SELECT count(*) AS n FROM chat_messages c WHERE c.session_id = s.id) m
"""


class PgGovernanceRepository:
    def __init__(self, pool) -> None:
        self.pool = pool

    def audit_logs(self, flt: AuditFilter) -> tuple[Sequence[Mapping[str, Any]], int]:
        where, params = build_audit_where(flt)
        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            total = cur.execute(f"SELECT count(*) AS n FROM admin_audit_logs WHERE {where}", params).fetchone()["n"]
            rows = cur.execute(
                "SELECT id, created_at, admin_username, action, target_type, target_id, ip_address, before_json, "
                f"after_json FROM admin_audit_logs WHERE {where} ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s",
                [*params, flt.limit, flt.offset]).fetchall()
        return rows, total

    def questions(self, message_ids: Sequence[int]) -> dict[int, str]:
        """id lượt trả lời -> câu hỏi độc lập (bản viết lại nếu có, vì bộ đánh giá chấm từng câu riêng lẻ)."""
        sql = """
            SELECT a.id, q.question FROM chat_messages a
            CROSS JOIN LATERAL (
                SELECT COALESCE(u.standalone_question, u.content) AS question FROM chat_messages u
                WHERE u.session_id = a.session_id AND u.role = 'user' AND u.id < a.id ORDER BY u.id DESC LIMIT 1
            ) q WHERE a.role = 'assistant' AND a.id = ANY(%s)"""
        with self.pool.connection() as conn:
            return dict(conn.execute(sql, [list(message_ids)]).fetchall())

    def chunk_refs(self, chunk_ids: Sequence[str]) -> dict[str, Mapping[str, Any]]:
        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            rows = cur.execute("SELECT chunk_id, doc_id, citation, tim_kiem_mac_dinh FROM chunks "
                               "WHERE chunk_id = ANY(%s)", [list(chunk_ids)]).fetchall()
        return {r["chunk_id"]: r for r in rows}

    def session_stats(self) -> Mapping[str, Any]:
        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            stats = cur.execute(_STATS_SQL, [30, 90, NEAR_LIMIT_FROM]).fetchone()
        return {**stats, "near_limit_from": NEAR_LIMIT_FROM, "message_limit": MAX_SESSION_MESSAGES}

    def preview_cleanup(self, older_than_days: int) -> CleanupReport:
        sql = f"""
            SELECT count(DISTINCT s.id), count(m.id) FROM chat_sessions s
            LEFT JOIN chat_messages m ON m.session_id = s.id WHERE s.{_EXPIRED}"""
        with self.pool.connection() as conn:
            return CleanupReport(*conn.execute(sql, [older_than_days]).fetchone())

    def cleanup(self, older_than_days: int, expected_sessions: int, actor: Actor) -> CleanupReport:
        """Xóa phiên quá hạn (tin nhắn xóa theo khóa ngoại) và ghi audit trong một giao dịch."""
        with write_transaction(self.pool) as conn:
            ids = [r[0] for r in conn.execute(
                f"SELECT id FROM chat_sessions WHERE {_EXPIRED} FOR UPDATE", [older_than_days]).fetchall()]
            if len(ids) != expected_sessions:
                raise CleanupMismatch(len(ids))
            if not ids:
                return CleanupReport(0, 0)
            messages = conn.execute("SELECT count(*) FROM chat_messages WHERE session_id = ANY(%s)",
                                    [ids]).fetchone()[0]
            conn.execute("DELETE FROM chat_sessions WHERE id = ANY(%s)", [ids])
            # Không ghi id phiên: đó là mã truy cập của sinh viên
            insert_audit(conn, actor, AuditEntry("sessions.cleanup", "session", None,
                                                 {"sessions": len(ids), "messages": messages},
                                                 {"older_than_days": older_than_days, "deleted": True}))
        return CleanupReport(len(ids), messages)

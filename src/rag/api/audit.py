"""Nhật ký kiểm toán: mọi thao tác ghi của trang quản trị thêm một dòng vào `admin_audit_logs`.

`insert_audit` luôn chạy trên chính kết nối của thao tác, nên thay đổi và vết của nó cùng commit hoặc cùng hoàn tác.
"""
from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

from psycopg.types.json import Jsonb

WRITE_LOCK_TIMEOUT = "10s"  # không chờ vô hạn sau rag.ingest đang giữ khóa dòng (ADMIN_LOCK đang bị giữ lúc này)


@dataclass(frozen=True)
class Actor:
    username: str
    ip: str | None = None


@dataclass(frozen=True)
class AuditEntry:
    action: str
    target_type: str
    target_id: str | None
    before: Mapping[str, Any] | None
    after: Mapping[str, Any] | None


def insert_audit(conn, actor: Actor, entry: AuditEntry) -> None:
    conn.execute(
        "INSERT INTO admin_audit_logs (admin_username, action, target_type, target_id, before_json, after_json, "
        "ip_address) VALUES (%s, %s, %s, %s, %s, %s, %s)",
        [actor.username, entry.action, entry.target_type, entry.target_id,
         None if entry.before is None else Jsonb(dict(entry.before)),
         None if entry.after is None else Jsonb(dict(entry.after)), actor.ip])


@contextmanager
def write_transaction(pool) -> Iterator[Any]:
    """Một giao dịch ghi của admin; lỗi bên trong thì hoàn tác toàn bộ."""
    with pool.connection() as conn, conn.transaction():
        conn.execute(f"SET LOCAL lock_timeout = '{WRITE_LOCK_TIMEOUT}'")
        yield conn

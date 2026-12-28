"""Truy cập DB cho trang quản trị: tài khoản admin, danh mục văn bản, cờ tìm kiếm của chunk.

Nhật ký và thống kê hỏi đáp nằm ở `repository_ops.py`.

Đồng bộ (psycopg_pool), toàn bộ truy vấn tham số hóa. Mật khẩu chỉ ở dạng băm argon2 (RULES: không lưu mật khẩu thô).
"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Protocol

from .audit import Actor, AuditEntry, insert_audit, write_transaction


@dataclass(frozen=True)
class AdminUser:
    id: int
    username: str
    password_hash: str
    is_active: bool
    role: str = "super_admin"


@dataclass(frozen=True)
class AdminDocument:
    doc_id: str
    so_hieu: str | None
    doc_title: str | None
    ap_dung: str | None
    effective_date: date | None
    is_active: bool
    n_chunks: int
    n_searchable: int
    n_noisy: int = 0
    managed_by: str = "file"


@dataclass(frozen=True)
class LogEntry:
    id: int
    created_at: datetime
    question: str | None
    status: str | None
    top_score: float | None
    provider: str | None
    session_id: str | None = None
    rewritten: bool = False
    is_fallback: bool = False
    wall_ms: float | None = None
    warning_codes: tuple[str, ...] = ()


class AdminTx(Protocol):
    """Các thao tác trong một giao dịch ghi; ném lỗi thì hoàn tác tất cả."""

    conn: Any

    def set_document_active(self, doc_id: str, is_active: bool) -> bool | None: ...

    def inactive_doc_ids(self) -> set[str]: ...

    def manual_flags(self) -> dict[str, tuple[str, bool]]: ...

    def source_flags(self) -> dict[str, tuple[str, bool]]: ...

    def search_flags(self) -> dict[str, bool]: ...

    def searchable_in_inactive_docs(self) -> set[str]: ...

    def apply_search_flags(self, flags: Mapping[str, bool]) -> None: ...

    def audit(self, actor: Actor, entry: AuditEntry) -> None: ...


class AdminRepository(Protocol):
    def get_user(self, username: str) -> AdminUser | None: ...

    def touch_login(self, user_id: int) -> None: ...

    def create_user(self, username: str, password_hash: str, role: str) -> None: ...

    def set_password(self, username: str, password_hash: str) -> bool: ...

    def list_documents(self) -> list[AdminDocument]: ...

    def manual_flags(self) -> dict[str, tuple[str, bool]]: ...

    def source_flags(self) -> dict[str, tuple[str, bool]]: ...

    def transaction(self) -> AbstractContextManager[AdminTx]: ...


_DOCUMENTS_SQL = """
SELECT d.doc_id, d.so_hieu, d.doc_title, d.ap_dung, d.effective_date, d.is_active,
       count(c.chunk_id) AS n_chunks,
       count(c.chunk_id) FILTER (WHERE c.tim_kiem_mac_dinh) AS n_searchable,
       count(c.chunk_id) FILTER (WHERE c.ocr_noisy_table) AS n_noisy, d.managed_by
FROM documents d LEFT JOIN chunks c ON c.doc_id = d.doc_id
GROUP BY d.doc_id
ORDER BY d.so_hieu, d.doc_id
"""


def _manual_flags(conn) -> dict[str, tuple[str, bool]]:
    """chunk_id -> (doc_id, lựa chọn của admin) của các chunk đã sửa tay."""
    rows = conn.execute("SELECT chunk_id, doc_id, manual_search_flag FROM chunks WHERE manual_override").fetchall()
    return {cid: (doc_id, flag) for cid, doc_id, flag in rows}


def _source_flags(conn) -> dict[str, tuple[str, bool]]:
    """chunk_id -> (doc_id, cờ gốc) của các chunk nạp qua trang quản trị, không có trong chunks.jsonl."""
    rows = conn.execute("SELECT chunk_id, doc_id, source_search_flag FROM chunks "
                        "WHERE source_search_flag IS NOT NULL").fetchall()
    return {cid: (doc_id, flag) for cid, doc_id, flag in rows}


class PgAdminTx:
    def __init__(self, conn) -> None:
        self.conn = conn

    def set_document_active(self, doc_id: str, is_active: bool) -> bool | None:
        """Trả trạng thái TRƯỚC khi đổi, None nếu không có văn bản."""
        row = self.conn.execute("SELECT is_active FROM documents WHERE doc_id = %s FOR UPDATE", [doc_id]).fetchone()
        if row is None:
            return None
        self.conn.execute("UPDATE documents SET is_active = %s, updated_at = now() WHERE doc_id = %s",
                          [is_active, doc_id])
        return row[0]

    def inactive_doc_ids(self) -> set[str]:
        return {r[0] for r in self.conn.execute("SELECT doc_id FROM documents WHERE NOT is_active").fetchall()}

    def manual_flags(self) -> dict[str, tuple[str, bool]]:
        return _manual_flags(self.conn)

    def source_flags(self) -> dict[str, tuple[str, bool]]:
        return _source_flags(self.conn)

    def search_flags(self) -> dict[str, bool]:
        """Cờ `tim_kiem_mac_dinh` hiện tại của mọi chunk trong DB."""
        return dict(self.conn.execute("SELECT chunk_id, tim_kiem_mac_dinh FROM chunks").fetchall())

    def searchable_in_inactive_docs(self) -> set[str]:
        """Chunk còn tìm được dù văn bản đã tắt, kể cả chunk không còn trong chunks.jsonl."""
        return {r[0] for r in self.conn.execute(
            "SELECT c.chunk_id FROM chunks c JOIN documents d USING (doc_id) "
            "WHERE NOT d.is_active AND c.tim_kiem_mac_dinh").fetchall()}

    def apply_search_flags(self, flags: Mapping[str, bool]) -> None:
        with self.conn.cursor() as cur:
            cur.executemany("UPDATE chunks SET tim_kiem_mac_dinh = %s, updated_at = now() WHERE chunk_id = %s",
                            [(flag, chunk_id) for chunk_id, flag in flags.items()])

    def audit(self, actor: Actor, entry: AuditEntry) -> None:
        insert_audit(self.conn, actor, entry)


class PgAdminRepository:
    def __init__(self, pool) -> None:
        self.pool = pool

    def get_user(self, username: str) -> AdminUser | None:
        sql = "SELECT id, username, password_hash, is_active, role FROM admin_users WHERE username = %s"
        with self.pool.connection() as conn:
            row = conn.execute(sql, [username]).fetchone()
        return AdminUser(*row) if row else None

    def touch_login(self, user_id: int) -> None:
        with self.pool.connection() as conn:
            conn.execute("UPDATE admin_users SET last_login_at = now() WHERE id = %s", [user_id])

    def create_user(self, username: str, password_hash: str, role: str) -> None:
        with self.pool.connection() as conn:
            conn.execute("INSERT INTO admin_users (username, password_hash, role) VALUES (%s, %s, %s)",
                         [username, password_hash, role])

    def set_password(self, username: str, password_hash: str) -> bool:
        with self.pool.connection() as conn:
            cur = conn.execute("UPDATE admin_users SET password_hash = %s WHERE username = %s",
                               [password_hash, username])
        return cur.rowcount > 0

    def list_documents(self) -> list[AdminDocument]:
        with self.pool.connection() as conn:
            return [AdminDocument(*r) for r in conn.execute(_DOCUMENTS_SQL).fetchall()]

    def manual_flags(self) -> dict[str, tuple[str, bool]]:
        with self.pool.connection() as conn:
            return _manual_flags(conn)

    def source_flags(self) -> dict[str, tuple[str, bool]]:
        with self.pool.connection() as conn:
            return _source_flags(conn)

    @contextmanager
    def transaction(self):
        with write_transaction(self.pool) as conn:
            yield PgAdminTx(conn)

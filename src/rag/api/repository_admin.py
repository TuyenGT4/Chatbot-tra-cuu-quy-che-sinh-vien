"""Truy cập DB cho trang quản trị: tài khoản admin, danh mục văn bản, cờ tìm kiếm của chunk.

Nhật ký và thống kê hỏi đáp nằm ở `repository_ops.py`.

Đồng bộ (psycopg_pool), toàn bộ truy vấn tham số hóa. Mật khẩu chỉ ở dạng băm argon2 (RULES: không lưu mật khẩu thô).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol


@dataclass(frozen=True)
class AdminUser:
    id: int
    username: str
    password_hash: str
    is_active: bool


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


class AdminRepository(Protocol):
    def get_user(self, username: str) -> AdminUser | None: ...

    def touch_login(self, user_id: int) -> None: ...

    def create_user(self, username: str, password_hash: str) -> None: ...

    def set_password(self, username: str, password_hash: str) -> bool: ...

    def list_documents(self) -> list[AdminDocument]: ...

    def set_document_active(self, doc_id: str, is_active: bool) -> bool: ...

    def inactive_doc_ids(self) -> set[str]: ...

    def existing_chunk_ids(self) -> set[str]: ...

    def search_flags(self) -> dict[str, bool]: ...

    def apply_search_flags(self, flags: Mapping[str, bool]) -> int: ...


_DOCUMENTS_SQL = """
SELECT d.doc_id, d.so_hieu, d.doc_title, d.ap_dung, d.effective_date, d.is_active,
       count(c.chunk_id) AS n_chunks,
       count(c.chunk_id) FILTER (WHERE c.tim_kiem_mac_dinh) AS n_searchable,
       count(c.chunk_id) FILTER (WHERE c.ocr_noisy_table) AS n_noisy
FROM documents d LEFT JOIN chunks c ON c.doc_id = d.doc_id
GROUP BY d.doc_id
ORDER BY d.so_hieu, d.doc_id
"""


class PgAdminRepository:
    def __init__(self, pool) -> None:
        self.pool = pool

    def get_user(self, username: str) -> AdminUser | None:
        sql = "SELECT id, username, password_hash, is_active FROM admin_users WHERE username = %s"
        with self.pool.connection() as conn:
            row = conn.execute(sql, [username]).fetchone()
        return AdminUser(*row) if row else None

    def touch_login(self, user_id: int) -> None:
        with self.pool.connection() as conn:
            conn.execute("UPDATE admin_users SET last_login_at = now() WHERE id = %s", [user_id])

    def create_user(self, username: str, password_hash: str) -> None:
        with self.pool.connection() as conn:
            conn.execute("INSERT INTO admin_users (username, password_hash) VALUES (%s, %s)",
                         [username, password_hash])

    def set_password(self, username: str, password_hash: str) -> bool:
        with self.pool.connection() as conn:
            cur = conn.execute("UPDATE admin_users SET password_hash = %s WHERE username = %s",
                               [password_hash, username])
        return cur.rowcount > 0

    def list_documents(self) -> list[AdminDocument]:
        with self.pool.connection() as conn:
            return [AdminDocument(*r) for r in conn.execute(_DOCUMENTS_SQL).fetchall()]

    def set_document_active(self, doc_id: str, is_active: bool) -> bool:
        sql = "UPDATE documents SET is_active = %s, updated_at = now() WHERE doc_id = %s"
        with self.pool.connection() as conn:
            cur = conn.execute(sql, [is_active, doc_id])
        return cur.rowcount > 0

    def inactive_doc_ids(self) -> set[str]:
        with self.pool.connection() as conn:
            return {r[0] for r in conn.execute("SELECT doc_id FROM documents WHERE NOT is_active").fetchall()}

    def existing_chunk_ids(self) -> set[str]:
        with self.pool.connection() as conn:
            return {r[0] for r in conn.execute("SELECT chunk_id FROM chunks").fetchall()}

    def search_flags(self) -> dict[str, bool]:
        """Cờ `tim_kiem_mac_dinh` hiện tại của mọi chunk (để hoàn tác khi dựng BM25 lỗi)."""
        with self.pool.connection() as conn:
            return dict(conn.execute("SELECT chunk_id, tim_kiem_mac_dinh FROM chunks").fetchall())

    def apply_search_flags(self, flags: Mapping[str, bool]) -> int:
        """Đặt `tim_kiem_mac_dinh` theo `flags` trong MỘT giao dịch; chỉ chạm dòng thực sự đổi. Trả số dòng đổi."""
        sql = ("UPDATE chunks SET tim_kiem_mac_dinh = %s, updated_at = now() "
               "WHERE chunk_id = %s AND tim_kiem_mac_dinh IS DISTINCT FROM %s")
        changed = 0
        with self.pool.connection() as conn, conn.transaction(), conn.cursor() as cur:
            for chunk_id, flag in flags.items():
                cur.execute(sql, [flag, chunk_id, flag])
                changed += cur.rowcount
        return changed

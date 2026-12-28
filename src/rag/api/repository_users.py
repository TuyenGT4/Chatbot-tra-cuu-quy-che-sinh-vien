"""Tài khoản quản trị: danh sách, tạo, đổi quyền, khóa và mở khóa. Không bao giờ trả băm mật khẩu ra ngoài lớp này."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from psycopg.rows import dict_row

from .audit import Actor, AuditEntry, insert_audit, write_transaction

SUPER_ADMIN = "super_admin"
_COLUMNS = "username, role, is_active, created_at, last_login_at"


class UserRuleError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


class PgUserRepository:
    def __init__(self, pool) -> None:
        self.pool = pool

    def list(self) -> Sequence[Mapping[str, Any]]:
        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            return cur.execute(f"SELECT {_COLUMNS} FROM admin_users ORDER BY username").fetchall()

    def create(self, username: str, password_hash: str, role: str, actor: Actor) -> Mapping[str, Any]:
        """Ném psycopg UniqueViolation nếu trùng tên."""
        with write_transaction(self.pool) as conn, conn.cursor(row_factory=dict_row) as cur:
            user = cur.execute("INSERT INTO admin_users (username, password_hash, role) VALUES (%s, %s, %s) "
                               f"RETURNING {_COLUMNS}", [username, password_hash, role]).fetchone()
            insert_audit(conn, actor, AuditEntry("user.create", "user", username, None,
                                                 {"role": role, "is_active": True}))
        return user

    def update(self, username: str, changes: Mapping[str, Any], actor: Actor) -> Mapping[str, Any] | None:
        """Đổi `role` và/hoặc `is_active`. Trả None nếu không có tài khoản."""
        with write_transaction(self.pool) as conn, conn.cursor(row_factory=dict_row) as cur:
            # Khóa mọi super_admin theo cùng thứ tự: hai admin cùng hạ quyền nhau không thể làm mất người cuối cùng
            supers = {r["username"] for r in cur.execute(
                "SELECT username FROM admin_users WHERE role = %s AND is_active ORDER BY id FOR UPDATE",
                [SUPER_ADMIN]).fetchall()}
            before = cur.execute("SELECT role, is_active FROM admin_users WHERE username = %s FOR UPDATE",
                                 [username]).fetchone()
            if before is None:
                return None
            if actor.username not in supers:  # quyền của người thao tác vừa bị thu hồi
                raise UserRuleError("not_super_admin", "Tài khoản của bạn không còn quyền Super Admin.")
            after = {**before, **changes}
            if username == actor.username and not after["is_active"]:
                raise UserRuleError("self_lock", "Không thể tự khóa tài khoản đang đăng nhập.")
            if username in supers and supers == {username} and (after["role"], after["is_active"]) != (SUPER_ADMIN, True):
                raise UserRuleError("last_super_admin", "Đây là Super Admin cuối cùng đang hoạt động, "
                                                        "không thể khóa hoặc hạ quyền.")
            if after != before:
                cur.execute("UPDATE admin_users SET role = %s, is_active = %s WHERE username = %s",
                            [after["role"], after["is_active"], username])
                insert_audit(conn, actor, AuditEntry("user.update", "user", username, before, after))
            return cur.execute(f"SELECT {_COLUMNS} FROM admin_users WHERE username = %s", [username]).fetchone()

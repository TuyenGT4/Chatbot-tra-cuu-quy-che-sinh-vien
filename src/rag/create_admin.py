"""Tạo hoặc đặt lại mật khẩu tài khoản admin (không hardcode mật khẩu trong repo).

  PYTHONPATH=src uv run python -m rag.create_admin --username admin            # hỏi mật khẩu 2 lần, không hiện ký tự
  PYTHONPATH=src uv run python -m rag.create_admin --username admin --reset    # đặt lại mật khẩu tài khoản đã có
  echo "mật-khẩu" | PYTHONPATH=src uv run python -m rag.create_admin --username admin --password-stdin
  PYTHONPATH=src uv run python -m rag.create_admin --username gv --role viewer     # viewer | editor | super_admin
"""
from __future__ import annotations

import argparse
import getpass
import re
import sys

USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,64}$")
MIN_PASSWORD_CHARS = 10
ROLES = ("viewer", "editor", "super_admin")
DEFAULT_ROLE = "super_admin"


class AdminInputError(Exception):
    pass


def validate(username: str, password: str) -> None:
    if not USERNAME_RE.fullmatch(username):
        raise AdminInputError("Tên đăng nhập gồm 3-64 ký tự chữ, số, '.', '_' hoặc '-'.")
    if len(password) < MIN_PASSWORD_CHARS:
        raise AdminInputError(f"Mật khẩu phải có ít nhất {MIN_PASSWORD_CHARS} ký tự.")


def create_or_reset(repo, username: str, password: str, reset: bool, role: str = DEFAULT_ROLE) -> str:
    """Trả 'created' hoặc 'reset'. Ném AdminInputError nếu đầu vào sai hoặc trạng thái không khớp cờ --reset."""
    from .api.auth import hash_password

    validate(username, password)
    exists = repo.get_user(username) is not None
    if exists and not reset:
        raise AdminInputError("Tài khoản đã tồn tại; thêm --reset để đặt lại mật khẩu.")
    if not exists and reset:
        raise AdminInputError("Tài khoản chưa tồn tại; bỏ --reset để tạo mới.")
    digest = hash_password(password)
    if exists:
        repo.set_password(username, digest)
        return "reset"
    try:
        repo.create_user(username, digest, role)
    except Exception as exc:  # noqa: BLE001 — hai tiến trình cùng tạo một tên: vi phạm UNIQUE, báo gọn thay vì traceback
        if exc.__class__.__name__ == "UniqueViolation":
            raise AdminInputError("Tài khoản đã tồn tại; thêm --reset để đặt lại mật khẩu.") from None
        raise
    return "created"


def _read_password(from_stdin: bool) -> str:
    if from_stdin:
        return sys.stdin.readline().rstrip("\r\n")
    first = getpass.getpass("Mật khẩu: ")
    if first != getpass.getpass("Nhập lại mật khẩu: "):
        raise AdminInputError("Hai lần nhập mật khẩu không khớp.")
    return first


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--username", required=True)
    parser.add_argument("--reset", action="store_true", help="đặt lại mật khẩu tài khoản đã có")
    parser.add_argument("--role", choices=ROLES,
                        help=f"quyền của tài khoản mới (mặc định {DEFAULT_ROLE}); đổi quyền tài khoản đã có ở trang quản trị")
    parser.add_argument("--password-stdin", action="store_true", help="đọc mật khẩu từ stdin (dùng cho script)")
    args = parser.parse_args(argv)
    if args.reset and args.role:
        parser.error("--reset chỉ đặt lại mật khẩu, không đổi quyền; bỏ --role")
    try:
        password = _read_password(args.password_stdin)
        from .api.repository_admin import PgAdminRepository
        from .db import close_pool, get_pool

        try:
            result = create_or_reset(PgAdminRepository(get_pool()), args.username, password, args.reset,
                                     args.role or DEFAULT_ROLE)
        finally:
            close_pool()
    except AdminInputError as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    print("Đã tạo tài khoản admin." if result == "created" else "Đã đặt lại mật khẩu admin.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

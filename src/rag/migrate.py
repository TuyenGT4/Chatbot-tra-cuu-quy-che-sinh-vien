"""Migration có phiên bản: áp lần lượt `db/migrations/NNNN_ten.sql`, ghi vết vào bảng `schema_migrations`.

Dùng SQL thuần thay Alembic vì dự án không có model SQLAlchemy để autogenerate, còn DDL đặc thù (vector, HNSW,
partial index) đằng nào cũng phải viết tay. Mọi file chờ được áp trong MỘT giao dịch: lỗi ở đâu thì hoàn tác hết.
Vì vậy file migration không được chứa BEGIN/COMMIT hay CREATE INDEX CONCURRENTLY.

Chạy:  PYTHONPATH=src uv run python -m rag.migrate up       (áp các migration còn thiếu)
       PYTHONPATH=src uv run python -m rag.migrate status   (chỉ đọc)
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from .config import get_settings

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "db" / "migrations"
_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")
_LOCK_KEY = 7_201_001  # khóa advisory riêng của migration: hai tiến trình không áp cùng lúc
_LOCK_TIMEOUT = "10s"  # không chờ vô hạn sau các truy vấn đang giữ khóa bảng (vd API đang chạy)

_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version    TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    checksum   TEXT NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
)
"""


class MigrationError(Exception):
    """Thư mục migration không hợp lệ hoặc không khớp với lịch sử đã áp trong DB."""


@dataclass(frozen=True)
class Migration:
    version: str
    name: str
    sql: str
    checksum: str


def _checksum(sql: str) -> str:
    """SHA-256 sau khi quy về LF, để git đổi kiểu xuống dòng không bị coi là sửa nội dung."""
    return hashlib.sha256(sql.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def load_migrations(directory: str | Path = MIGRATIONS_DIR) -> list[Migration]:
    migrations: list[Migration] = []
    for path in sorted(Path(directory).glob("*.sql")):
        match = _NAME.match(path.name)
        if not match:
            raise MigrationError(f"Tên file migration sai dạng NNNN_ten.sql: {path.name}")
        if migrations and migrations[-1].version == match[1]:
            raise MigrationError(f"Trùng số migration {match[1]}: {migrations[-1].name}, {path.name}")
        sql = path.read_bytes().decode("utf-8")
        migrations.append(Migration(match[1], path.name, sql, _checksum(sql)))
    if not migrations:
        raise MigrationError(f"Không có file migration nào trong {directory}")
    return migrations


def pending_migrations(migrations: Sequence[Migration], applied: Mapping[str, str]) -> list[Migration]:
    """Các migration chưa áp. `applied`: version -> checksum. Ném MigrationError nếu lịch sử không khớp."""
    known = {m.version for m in migrations}
    if unknown := sorted(set(applied) - known):
        raise MigrationError(f"DB đã áp migration không có trong mã nguồn: {', '.join(unknown)} (mã nguồn cũ hơn DB?)")
    if changed := [m.name for m in migrations if applied.get(m.version, m.checksum) != m.checksum]:
        raise MigrationError(f"File đã áp bị sửa nội dung: {', '.join(changed)}. Hãy khôi phục và thêm file mới.")
    pending = [m for m in migrations if m.version not in applied]
    if pending and applied and pending[0].version < max(applied):
        raise MigrationError(f"{pending[0].name} có số nhỏ hơn migration mới nhất đã áp ({max(applied)}).")
    return pending


def applied_versions(conn) -> dict[str, str]:
    """version -> checksum đã áp; rỗng nếu chưa có bảng `schema_migrations`. Chỉ đọc."""
    if conn.execute("SELECT to_regclass('schema_migrations')").fetchone()[0] is None:
        return {}
    return dict(conn.execute("SELECT version, checksum FROM schema_migrations").fetchall())


def apply_migrations(conn, directory: str | Path = MIGRATIONS_DIR) -> list[str]:
    """Áp mọi migration còn thiếu trong một giao dịch; trả tên các file vừa áp."""
    migrations = load_migrations(directory)
    with conn.transaction():
        conn.execute(f"SET LOCAL lock_timeout = '{_LOCK_TIMEOUT}'")
        conn.execute("SELECT pg_advisory_xact_lock(%s)", [_LOCK_KEY])
        conn.execute(_TABLE_SQL)
        pending = pending_migrations(migrations, applied_versions(conn))
        for m in pending:
            conn.execute(m.sql)
            conn.execute("INSERT INTO schema_migrations (version, name, checksum) VALUES (%s, %s, %s)",
                         [m.version, m.name, m.checksum])
    return [m.name for m in pending]


def main() -> None:
    ap = argparse.ArgumentParser(description="Migration schema PostgreSQL")
    ap.add_argument("command", choices=("up", "status"))
    args = ap.parse_args()

    import psycopg

    s = get_settings()
    try:
        with psycopg.connect(s.dsn) as conn:
            if args.command == "up":
                done = apply_migrations(conn)
                print(f"'{s.postgres_db}': " + (f"đã áp {', '.join(done)}" if done else "schema đã mới nhất"))
                return
            migrations = load_migrations()
            pending = {m.version for m in pending_migrations(migrations, applied_versions(conn))}
            for m in migrations:
                print(f"{'chờ   ' if m.version in pending else 'đã áp '} {m.name}")
    except (MigrationError, psycopg.Error) as exc:
        sys.exit(f"Migration lỗi trên '{s.postgres_db}', không có thay đổi nào được ghi: {exc}")


if __name__ == "__main__":
    main()

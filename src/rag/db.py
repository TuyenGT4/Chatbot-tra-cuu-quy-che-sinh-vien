"""Pool kết nối PostgreSQL + pgvector dùng chung cho toàn ứng dụng.

Đặt trong package `rag` (src/rag/db.py) thay vì db/connection.py để import được
như `from rag.db import get_pool` (thư mục db/ chỉ chứa SQL).

Dùng với FastAPI lifespan (GĐ4):

    @asynccontextmanager
    async def lifespan(app):
        get_pool()          # mở pool khi khởi động
        yield
        close_pool()        # đóng pool khi tắt

DSN lấy từ get_settings(); không bao giờ log DSN vì chứa mật khẩu.
"""
from __future__ import annotations

import logging
import threading

from pgvector.psycopg import register_vector
from psycopg import Connection
from psycopg_pool import ConnectionPool

from .config import get_settings

logger = logging.getLogger(__name__)

POOL_MIN_SIZE = 1
POOL_MAX_SIZE = 10
POOL_OPEN_TIMEOUT_S = 10.0

_pool: ConnectionPool | None = None
_lock = threading.Lock()


def _configure(conn: Connection) -> None:
    """Callback chạy cho mỗi kết nối mới: đăng ký kiểu vector của pgvector."""
    register_vector(conn)


def get_pool() -> ConnectionPool:
    """Trả pool singleton; mở lần đầu và chờ kết nối sẵn sàng (lỗi rõ ràng nếu DB không chạy)."""
    global _pool
    if _pool is not None:
        return _pool
    with _lock:
        if _pool is None:
            pool = ConnectionPool(
                conninfo=get_settings().dsn,
                min_size=POOL_MIN_SIZE,
                max_size=POOL_MAX_SIZE,
                configure=_configure,
                open=False,
                name="rag_pool",
            )
            try:
                pool.open(wait=True, timeout=POOL_OPEN_TIMEOUT_S)
            except Exception:
                pool.close()
                logger.error("Không mở được pool kết nối PostgreSQL (kiểm tra container/.env)")
                raise
            _pool = pool
    return _pool


def close_pool() -> None:
    """Đóng pool nếu đang mở (an toàn khi gọi nhiều lần)."""
    global _pool
    with _lock:
        if _pool is not None:
            _pool.close()
            _pool = None


def healthcheck() -> bool:
    """True nếu chạy được `SELECT 1` qua pool; False (kèm log) nếu lỗi."""
    try:
        with get_pool().connection() as conn:
            row = conn.execute("SELECT 1").fetchone()
        return row is not None and row[0] == 1
    except Exception as exc:  # noqa: BLE001 — healthcheck không được ném lỗi ra ngoài
        logger.warning("Healthcheck DB thất bại: %s", type(exc).__name__)
        return False

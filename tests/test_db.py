"""Test src/rag/db.py: pool kết nối + healthcheck.

- Unit test (không cần DB): singleton, close_pool idempotent, healthcheck trả False khi lỗi.
- Integration test (cần DB thật, marker `db`): tự skip nếu không kết nối được PostgreSQL.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from rag import db  # noqa: E402


class FakePool:
    instances = 0

    def __init__(self, *args, **kwargs):
        FakePool.instances += 1
        self.kwargs = kwargs
        self.closed = False

    def open(self, wait=True, timeout=None):
        pass

    def close(self):
        self.closed = True


@pytest.fixture
def reset_pool():
    db.close_pool()
    yield
    db.close_pool()


def test_get_pool_returns_singleton_and_registers_vector(monkeypatch, reset_pool):
    # Arrange
    FakePool.instances = 0
    monkeypatch.setattr(db, "ConnectionPool", FakePool)
    # Act
    p1, p2 = db.get_pool(), db.get_pool()
    # Assert
    assert p1 is p2
    assert FakePool.instances == 1
    assert p1.kwargs["configure"] is db._configure


def test_close_pool_is_idempotent(monkeypatch, reset_pool):
    monkeypatch.setattr(db, "ConnectionPool", FakePool)
    pool = db.get_pool()
    db.close_pool()
    db.close_pool()
    assert pool.closed
    assert db._pool is None


def test_get_pool_closes_and_raises_when_open_fails(monkeypatch, reset_pool):
    class FailingPool(FakePool):
        def open(self, wait=True, timeout=None):
            raise TimeoutError("db down")

    monkeypatch.setattr(db, "ConnectionPool", FailingPool)
    with pytest.raises(TimeoutError):
        db.get_pool()
    assert db._pool is None


def test_healthcheck_returns_false_when_pool_unavailable(monkeypatch, reset_pool):
    def boom():
        raise ConnectionError("db down")

    monkeypatch.setattr(db, "get_pool", boom)
    assert db.healthcheck() is False


# ---------- Integration: cần PostgreSQL thật (container rag_postgres) ----------

def _db_available() -> bool:
    import psycopg

    from rag.config import get_settings

    try:
        with psycopg.connect(get_settings().dsn, connect_timeout=2):
            return True
    except Exception:
        return False


requires_db = pytest.mark.skipif(not _db_available(), reason="PostgreSQL không chạy / không kết nối được")


@pytest.mark.db
@requires_db
def test_healthcheck_real_db(reset_pool):
    assert db.healthcheck() is True


@pytest.mark.db
@requires_db
def test_pool_connection_has_vector_type_registered(reset_pool):
    from pgvector import Vector

    # Chưa register_vector thì psycopg trả chuỗi '[1,2,3]'; đã đăng ký thì trả Vector.
    with db.get_pool().connection() as conn:
        val = conn.execute("SELECT '[1,2,3]'::vector").fetchone()[0]
    assert isinstance(val, Vector)
    assert val.to_list() == [1.0, 2.0, 3.0]

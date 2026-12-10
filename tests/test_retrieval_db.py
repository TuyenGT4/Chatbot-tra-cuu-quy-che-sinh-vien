"""Integration test GĐ2 trên DB thật (marker `db`, tự skip nếu không kết nối được).

Không khẳng định nội dung quy chế; chỉ kiểm tra tính chất truy xuất (lọc hiệu lực, đủ ứng viên, tính bù điểm).
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from rag import db  # noqa: E402
from rag.retrieval.bm25_search import load_bm25_index  # noqa: E402
from rag.retrieval.retriever import HybridRetriever, fetch_details  # noqa: E402
from rag.retrieval.validity_filter import RetrievalFilter  # noqa: E402
from rag.retrieval.vector_search import vector_search  # noqa: E402


def _db_available() -> bool:
    import psycopg

    from rag.config import get_settings

    try:
        with psycopg.connect(get_settings().dsn, connect_timeout=2):
            return True
    except Exception:
        return False


pytestmark = [pytest.mark.db, pytest.mark.skipif(not _db_available(), reason="PostgreSQL không chạy")]


@pytest.fixture(scope="module")
def conn():
    with db.get_pool().connection() as c:
        yield c
    db.close_pool()


@pytest.fixture(scope="module")
def stored_vec(conn):
    """Dùng chính embedding của một chunk hợp lệ làm vector truy vấn (không cần tải model)."""
    cid, vec = conn.execute(
        "SELECT chunk_id, embedding FROM chunks WHERE tim_kiem_mac_dinh ORDER BY chunk_id LIMIT 1"
    ).fetchone()
    return cid, vec.to_list()


def test_vector_search_returns_full_candidates_and_self_first(conn, stored_vec):
    cid, vec = stored_vec
    res = vector_search(conn, vec, limit=20)
    assert len(res) == 20
    assert res[0].chunk_id == cid and res[0].score == pytest.approx(1.0, abs=1e-4)
    assert all(a.score >= b.score for a, b in zip(res, res[1:]))


def test_vector_search_never_returns_non_default_chunks(conn, stored_vec):
    ids = [c.chunk_id for c in vector_search(conn, stored_vec[1], limit=400)]
    bad = conn.execute(
        "SELECT count(*) FROM chunks WHERE chunk_id = ANY(%s) AND NOT tim_kiem_mac_dinh", [ids]
    ).fetchone()[0]
    assert bad == 0
    assert len(ids) == conn.execute("SELECT count(*) FROM chunks WHERE tim_kiem_mac_dinh").fetchone()[0]


def test_vector_search_optional_doc_filter(conn, stored_vec):
    doc = conn.execute("SELECT doc_id FROM chunks WHERE chunk_id = %s", [stored_vec[0]]).fetchone()[0]
    res = vector_search(conn, stored_vec[1], RetrievalFilter(doc_ids=(doc,)), limit=50)
    assert res and all(c.chunk_id.startswith(doc + "#") for c in res)


def test_bm25_index_from_db_only_default_chunks_and_grade_plus(conn):
    idx = load_bm25_index(conn)
    n_default = conn.execute("SELECT count(*) FROM chunks WHERE tim_kiem_mac_dinh").fetchone()[0]
    assert len(idx) == n_default
    res = idx.search("B+")
    if not res:
        pytest.skip("Không chunk hợp lệ nào chứa 'B+'")
    top = conn.execute("SELECT content FROM chunks WHERE chunk_id = %s", [res[0].chunk_id]).fetchone()[0]
    assert "B+" in top


def test_fetch_details_returns_metadata_and_cosine(conn, stored_vec):
    cid, vec = stored_vec
    d = fetch_details(conn, vec, [cid])[cid]
    assert d["dense_cosine"] == pytest.approx(1.0, abs=1e-4)
    assert "ap_dung" in d and d["citation"]


class _StoredEmbedder:
    dim = 1024

    def __init__(self, vec):
        self.vec = vec

    def encode(self, texts):
        return [self.vec for _ in texts]


def test_hybrid_retriever_end_to_end_without_model(stored_vec):
    cid, vec = stored_vec
    r = HybridRetriever(db.get_pool(), _StoredEmbedder(vec), top_k=5)
    res = r.retrieve("học bổng B+")
    assert 0 < len(res) <= 5
    assert all(isinstance(x.dense_score, float) for x in res)  # không còn None
    assert all(x.metadata["tim_kiem_mac_dinh"] for x in res)
    assert all("ap_dung" in x.metadata for x in res)

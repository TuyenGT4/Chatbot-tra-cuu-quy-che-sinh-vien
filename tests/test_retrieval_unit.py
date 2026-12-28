"""Unit test GĐ2 (không cần DB/model): validity_filter, tokenizer, BM25, RRF, finalize, retriever (fake).

Chỉ dùng văn bản giả lập [MOCK] (RULES.md §1).
"""
import os
import sys
from contextlib import contextmanager

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from rag.retrieval.bm25_search import BM25Index, index_text  # noqa: E402
from rag.retrieval.cli import format_result  # noqa: E402
from rag.retrieval.retriever import META_COLUMNS, HybridRetriever, finalize, with_metadata  # noqa: E402
from rag.retrieval.rrf import rrf_fuse  # noqa: E402
from rag.retrieval.tokenizer import tokenize  # noqa: E402
from rag.retrieval.types import Candidate, FusedResult  # noqa: E402
from rag.retrieval.validity_filter import DEFAULT_FILTER, RetrievalFilter  # noqa: E402

# ---------------- validity_filter ----------------

def test_default_filter_only_tim_kiem_mac_dinh():
    where, params = DEFAULT_FILTER.to_sql()
    assert where == "tim_kiem_mac_dinh = TRUE"
    assert params == []


def test_optional_filters_use_placeholders_not_string_concat():
    flt = RetrievalFilter(doc_ids=("x'; DROP TABLE chunks;--",), ap_dung=("[MOCK] khóa A",))
    where, params = flt.to_sql()
    assert "DROP" not in where
    assert where == "tim_kiem_mac_dinh = TRUE AND doc_id = ANY(%s) AND ap_dung = ANY(%s)"
    assert params == [["x'; DROP TABLE chunks;--"], ["[MOCK] khóa A"]]


@pytest.mark.parametrize(
    "meta,flt,expected",
    [
        ({"tim_kiem_mac_dinh": False, "doc_id": "a"}, DEFAULT_FILTER, False),  # mẫu biểu / bị sửa đổi
        ({"tim_kiem_mac_dinh": True, "doc_id": "a"}, DEFAULT_FILTER, True),
        ({"tim_kiem_mac_dinh": True, "doc_id": "a"}, RetrievalFilter(doc_ids=("b",)), False),
        ({"tim_kiem_mac_dinh": True, "chu_de": "hoc_bong"}, RetrievalFilter(chu_de=("hoc_bong",)), True),
        ({"tim_kiem_mac_dinh": True, "ap_dung": "x"}, RetrievalFilter(ap_dung=("y",)), False),
    ],
)
def test_filter_matches_same_semantics_as_sql(meta, flt, expected):
    assert flt.matches(meta) is expected


# ---------------- tokenizer ----------------

def test_tokenizer_keeps_grade_plus_tokens():
    toks = tokenize("Điểm B+, C+ và D+ khác điểm B")
    assert {"b+", "c+", "d+"} <= set(toks)
    assert "+" not in toks


def test_tokenizer_keeps_so_hieu_and_lowercases_with_diacritics():
    toks = tokenize("Theo Quyết định 1835/QĐ-ĐHĐL về Sinh viên")
    assert "1835/qđ-đhđl" in toks
    assert "sinh_viên" in toks
    assert all(t == t.lower() for t in toks)


def test_tokenizer_drops_punctuation_and_handles_empty():
    assert tokenize("") == []
    assert tokenize("  ?!  ") == []


def test_tokenizer_does_not_treat_word_suffix_plus_as_grade():
    # "AB+" không phải điểm chữ đứng riêng -> không sinh token "b+"
    assert "b+" not in tokenize("mã AB+ thử")


# ---------------- BM25 ----------------

def _rows():
    return [
        {"chunk_id": "m#1", "doc_id": "d1", "chu_de": "dao_tao", "ap_dung": "k1", "tim_kiem_mac_dinh": True,
         "so_hieu": "[MOCK]/QĐ", "article_title": "Thang điểm", "content": "[MOCK_DOC_01] Điều 1: điểm B+ giả lập"},
        {"chunk_id": "m#2", "doc_id": "d1", "chu_de": "dao_tao", "ap_dung": "k1", "tim_kiem_mac_dinh": True,
         "so_hieu": "[MOCK]/QĐ", "article_title": "Học phí", "content": "[MOCK_DOC_01] Điều 2: học phí giả lập"},
        {"chunk_id": "m#3", "doc_id": "d2", "chu_de": "hoc_bong", "ap_dung": "k2", "tim_kiem_mac_dinh": True,
         "so_hieu": "[MOCK]/QĐ", "article_title": "Học bổng", "content": "[MOCK_DOC_02] Điều 3: học bổng giả lập"},
    ]


def test_index_text_joins_available_parts():
    assert index_text({"so_hieu": "A", "article_title": None, "content": "C"}) == "A\nC"


def test_bm25_finds_grade_plus_chunk_first():
    idx = BM25Index.build(_rows())
    res = idx.search("điểm B+ là gì")
    assert res[0].chunk_id == "m#1"
    assert [c.rank for c in res] == list(range(1, len(res) + 1))
    assert len(idx) == 3


def test_bm25_applies_optional_filter_and_limit():
    idx = BM25Index.build(_rows())
    q = "học bổng học phí"
    assert {c.chunk_id for c in idx.search(q)} == {"m#2", "m#3"}
    assert [c.chunk_id for c in idx.search(q, RetrievalFilter(chu_de=("hoc_bong",)))] == ["m#3"]
    assert len(idx.search(q, limit=1)) == 1


def test_bm25_empty_query_and_no_match():
    idx = BM25Index.build(_rows())
    assert idx.search("???") == []
    assert idx.search("vũ trụ thiên hà") == []


def test_bm25_build_rejects_empty_corpus():
    with pytest.raises(ValueError):
        BM25Index.build([])


# ---------------- RRF ----------------

def test_rrf_combines_ranks_and_keeps_none_for_missing_branch():
    dense = [Candidate("a", 0.9, 1), Candidate("b", 0.8, 2)]
    sparse = [Candidate("c", 12.0, 1), Candidate("a", 7.0, 2)]
    out = rrf_fuse(dense, sparse, k=60)
    assert out[0].chunk_id == "a"  # có mặt ở cả hai nhánh
    assert out[0].rrf_score == pytest.approx(1 / 61 + 1 / 62)
    by_id = {r.chunk_id: r for r in out}
    assert by_id["c"].dense_score is None and by_id["c"].dense_rank is None  # KHÔNG gán 0
    assert by_id["b"].bm25_score is None


def test_rrf_tie_break_prefers_dense_score_then_id():
    out = rrf_fuse([Candidate("x", 0.7, 1)], [Candidate("y", 5.0, 1)])
    assert [r.chunk_id for r in out] == ["x", "y"]


def test_rrf_rejects_non_positive_k_and_handles_empty():
    with pytest.raises(ValueError):
        rrf_fuse([], [], k=0)
    assert rrf_fuse([], []) == []


# ---------------- finalize / retriever (fake) ----------------

def _detail(cid, cos):
    row = {c: None for c in META_COLUMNS}
    row.update(chunk_id=cid, citation=f"[MOCK] {cid}", content="[MOCK_DOC_01] nội dung giả lập",
               ap_dung="[MOCK] khóa", dense_cosine=cos, tim_kiem_mac_dinh=True)
    return row


def test_finalize_backfills_only_missing_dense_and_skips_vanished():
    fused = [
        FusedResult("a", 0.03, 0.81, None, 1, None),
        FusedResult("c", 0.02, None, 9.0, None, 1),
        FusedResult("gone", 0.01, 0.5, None, 2, None),
    ]
    out = finalize(fused, {"a": _detail("a", 0.10), "c": _detail("c", 0.42)})
    assert [r.chunk_id for r in out] == ["a", "c"]
    assert out[0].dense_score == 0.81 and out[0].dense_backfilled is False  # giữ điểm gốc
    assert out[1].dense_score == pytest.approx(0.42) and out[1].dense_backfilled is True
    assert out[1].metadata["ap_dung"] == "[MOCK] khóa"
    with pytest.raises(TypeError):
        out[1].metadata["ap_dung"] = "x"  # metadata chỉ đọc


def test_with_metadata_returns_copy():
    r = finalize([FusedResult("a", 0.1, 0.5, None, 1, None)], {"a": _detail("a", 0.5)})[0]
    r2 = with_metadata(r, extra=1)
    assert "extra" not in r.metadata and r2.metadata["extra"] == 1
    assert r2.content and r2.citation == "[MOCK] a"


class _FakeCursor:
    def __init__(self, rows, cols):
        self._rows = rows
        self.description = [type("D", (), {"name": c})() for c in cols]

    def fetchall(self):
        return self._rows


class _FakeConn:
    """Trả kết quả theo loại SQL: dense search / detail."""

    def __init__(self, dense_rows):
        self.dense_rows = dense_rows
        self.calls = []

    def execute(self, sql, params=None):
        self.calls.append(sql)
        if "WITH cand" in sql:
            return _FakeCursor(self.dense_rows, ["chunk_id", "score"])
        ids = params[1]
        cols = [*META_COLUMNS, "dense_cosine"]
        rows = [tuple(_detail(cid, 0.33)[c] for c in cols) for cid in ids]
        return _FakeCursor(rows, cols)


class _FakePool:
    def __init__(self, conn):
        self.conn = conn

    @contextmanager
    def connection(self):
        yield self.conn


class _FakeEmbedder:
    dim = 3

    def encode(self, texts):
        return [[1.0, 0.0, 0.0] for _ in texts]


def test_retriever_hybrid_backfills_bm25_only_chunk():
    conn = _FakeConn(dense_rows=[("m#2", 0.6)])
    r = HybridRetriever(_FakePool(conn), _FakeEmbedder(), BM25Index.build(_rows()), top_k=3)
    res = r.retrieve("điểm B+")
    ids = [x.chunk_id for x in res]
    assert "m#1" in ids and "m#2" in ids
    m1 = next(x for x in res if x.chunk_id == "m#1")
    assert m1.dense_backfilled and m1.dense_score == pytest.approx(0.33)


def test_retriever_modes_and_empty_query():
    conn = _FakeConn(dense_rows=[("m#2", 0.6)])
    r = HybridRetriever(_FakePool(conn), _FakeEmbedder(), BM25Index.build(_rows()))
    assert [x.chunk_id for x in r.retrieve("điểm B+", mode="dense")] == ["m#2"]
    assert all(x.bm25_rank is not None for x in r.retrieve("điểm B+", mode="bm25"))
    assert r.retrieve("   ") == []


def test_retriever_builds_bm25_lazily_from_db(monkeypatch):
    import rag.retrieval.retriever as mod

    built = []
    monkeypatch.setattr(mod, "load_bm25_index", lambda conn: built.append(1) or BM25Index.build(_rows()))
    r = HybridRetriever(_FakePool(_FakeConn([])), _FakeEmbedder())
    assert len(r.bm25_index) == 3 and len(r.bm25_index) == 3
    assert built == [1]  # chỉ dựng một lần


def test_format_result_marks_backfilled_dense():
    res = finalize([FusedResult("a", 0.02, None, 3.5, None, 1)], {"a": _detail("a", 0.4)})[0]
    text = format_result(1, res)
    assert "(bù)" in text and "bm25=3.50" in text and "[MOCK] a" in text


def test_cli_main_prints_results(monkeypatch, capsys):
    import rag.db as dbmod
    import rag.embedder as embmod
    import rag.retrieval.cli as cli
    import rag.retrieval.retriever as retmod

    res = finalize([FusedResult("a", 0.02, 0.6, None, 1, None)], {"a": _detail("a", 0.6)})

    class _Ret:
        def __init__(self, *a, **kw):
            pass

        def retrieve(self, q, k, mode):
            return res

    closed = []
    monkeypatch.setattr(retmod, "HybridRetriever", _Ret)
    monkeypatch.setattr(dbmod, "get_pool", lambda: None)
    monkeypatch.setattr(dbmod, "close_pool", lambda: closed.append(1))
    monkeypatch.setattr(embmod, "BgeM3Embedder", lambda *a: None)
    monkeypatch.setattr(sys, "argv", ["cli", "[MOCK] câu hỏi"])
    cli.main()
    assert "[MOCK] a" in capsys.readouterr().out and closed == [1]


def test_finalize_drops_chunks_flagged_out_of_default_search():
    """Sau khi admin tắt văn bản, chỉ mục BM25 cũ có thể còn chunk đó: DB là nguồn sự thật."""
    off = _detail("off", 0.9)
    off["tim_kiem_mac_dinh"] = False
    fused = [FusedResult("off", 0.03, 0.9, None, 1, None), FusedResult("on", 0.02, 0.8, None, 2, None)]
    out = finalize(fused, {"off": off, "on": _detail("on", 0.8)})
    assert [c.chunk_id for c in out] == ["on"]


def test_empty_bm25_index_returns_no_candidates_and_loader_builds_it():
    idx = BM25Index.empty()
    assert len(idx) == 0 and idx.search("điểm B+") == []

    class _Cur:
        description = [type("D", (), {"name": n})() for n in ("chunk_id", "doc_id", "chu_de", "ap_dung",
                                                              "tim_kiem_mac_dinh", "so_hieu", "article_title",
                                                              "content")]

        def fetchall(self):
            return []

    class _Conn:
        def execute(self, sql):
            return _Cur()

    from rag.retrieval.bm25_search import load_bm25_index

    assert len(load_bm25_index(_Conn())) == 0


def test_retriever_survives_concurrent_index_rebuilds(monkeypatch):
    import threading

    import rag.retrieval.retriever as mod

    indexes = [BM25Index.build(_rows()), BM25Index.empty()]
    flip = iter(range(10**9))
    monkeypatch.setattr(mod, "load_bm25_index", lambda conn: indexes[next(flip) % 2])
    r = HybridRetriever(_FakePool(_FakeConn([])), _FakeEmbedder(), BM25Index.build(_rows()))
    errors, stop = [], threading.Event()

    def reader():
        try:
            while not stop.is_set():
                r.retrieve("điểm B+", mode="bm25")
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=reader) for _ in range(4)]
    for t in threads:
        t.start()
    for _ in range(200):
        r.rebuild_bm25_index()
    stop.set()
    for t in threads:
        t.join()
    assert not errors


def test_bm25_rebuild_only_tokenizes_changed_chunks():
    from rag.retrieval.bm25_search import BM25Index

    seen = []

    def tokenizer(text):
        seen.append(text)
        return text.split()
    rows = [{"chunk_id": f"mock#{i}", "content": f"[MOCK] chunk {i}"} for i in range(3)]
    first = BM25Index.build(rows, tokenizer)
    second = BM25Index.build([*rows[:2], {**rows[2], "content": "[MOCK] đã sửa"}], tokenizer)
    assert len(seen) == 4 and seen[-1] == "[MOCK] đã sửa"
    assert first.bm25.doc_freqs[:2] == second.bm25.doc_freqs[:2] and "sửa" in second.bm25.doc_freqs[2]


def test_bm25_finds_new_words_after_chunk_text_changes():
    """Cache tách từ khóa theo toàn bộ văn bản: sửa nội dung cùng chunk_id thì từ mới tìm được, từ cũ hết khớp."""
    from rag.retrieval.bm25_search import BM25Index

    rows = [{"chunk_id": f"mock#{i}", "doc_id": "mock", "tim_kiem_mac_dinh": True,
             "content": f"[MOCK] mục{i} từcũ{i}"} for i in range(5)]
    before = BM25Index.build(rows)
    after = BM25Index.build([{**rows[0], "content": "[MOCK] mục0 từmới0"}, *rows[1:]])

    assert [c.chunk_id for c in before.search("từcũ0")] == ["mock#0"] and before.search("từmới0") == []
    assert [c.chunk_id for c in after.search("từmới0")] == ["mock#0"] and after.search("từcũ0") == []
    assert [c.chunk_id for c in after.search("từcũ3")] == ["mock#3"]

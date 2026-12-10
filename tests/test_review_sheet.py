"""Test phiếu duyệt golden set (dữ liệu giả lập, RULES.md §1)."""
from eval.build_review_sheet import build_sheet, snippet

CHUNKS = {
    "mock#a": {"citation": "[MOCK_DOC_01 - Điều 1]", "text": "[MOCK_DOC_01] Điều 1: Nội dung giả lập A"},
    "mock#b": {"citation": "[MOCK_DOC_01 - Điều 2]", "text": "[MOCK_DOC_01] Điều 2: Nội dung giả lập B"},
}
ITEMS = [
    {"id": "q001", "question": "Câu hỏi giả lập?", "expected_chunk_ids": ["mock#a"], "nhom": "dieu_khoan_le",
     "expected_citations": ["[MOCK_DOC_01 - Điều 1]"], "ghi_chu": "ghi chú giả lập",
     "in_scope": True, "split": "dev", "verified": False},
    {"id": "q002", "question": "Câu ngoài phạm vi?", "expected_chunk_ids": [], "type": "ngoai_pham_vi",
     "in_scope": False, "split": "test", "verified": True},
]
HYBRID = {"q001": (["mock#b", "mock#a"], 0.7), "q002": (["mock#b"], 0.4)}


def test_snippet_collapses_whitespace_and_truncates():
    assert snippet("a\n  b\tc", 100) == "a b c"
    assert snippet("x" * 20, 10) == "x" * 10 + "…"


def test_sheet_marks_labelled_chunks_in_top5():
    md = build_sheet(ITEMS, CHUNKS, HYBRID)
    assert "### q001" in md
    assert "2. ✅ `mock#a`" in md
    assert "1. ⬜ `mock#b`" in md
    assert "Nội dung giả lập A" in md


def test_sheet_shows_verified_state_and_out_of_scope_score():
    md = build_sheet(ITEMS, CHUNKS, HYBRID)
    assert "Đã duyệt: 1/2" in md
    assert "dense_score cao nhất 0.400" in md


def test_sheet_flags_unknown_chunk_id():
    items = [{**ITEMS[0], "expected_chunk_ids": ["mock#zzz"]}]
    md = build_sheet(items, CHUNKS, HYBRID)
    assert "KHÔNG TỒN TẠI" in md


def test_sheet_shows_group_citations_and_note():
    md = build_sheet(ITEMS, CHUNKS, HYBRID)
    assert "### q001 · dev · dieu_khoan_le" in md
    assert "Trích dẫn mong đợi: [MOCK_DOC_01 - Điều 1]" in md
    assert "*Ghi chú:* ghi chú giả lập" in md

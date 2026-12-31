"""Unit test GĐ3: prompt.py, threshold.py, citation.py. Chỉ dùng dữ liệu [MOCK] (RULES.md §1)."""
import os
import sys
import tracemalloc

import pytest

sys.path.insert(0, os.path.dirname(__file__))

from generation_fakes import MOCK_SO_HIEU, MOCK_SO_HIEU_2, mock_chunk, mock_meta  # noqa: E402

from rag.generation import citation as cit  # noqa: E402
from rag.generation.prompt import (  # noqa: E402
    DEFAULT_PROMPT_PATH,
    OCR_WARNING_LINE,
    REFUSAL_MESSAGE,
    REFUSAL_PLACEHOLDER,
    build_prompt,
    format_chunk,
    load_system_prompt,
)
from rag.generation.threshold import DEFAULT_SIMILARITY_THRESHOLD, check_threshold, top_dense_score  # noqa: E402

# ---------------- prompt.py ----------------


def test_system_prompt_file_exists_and_refusal_substituted():
    text = load_system_prompt(DEFAULT_PROMPT_PATH)
    assert REFUSAL_MESSAGE in text
    assert REFUSAL_PLACEHOLDER not in text
    # các ràng buộc bắt buộc của RULES.md §3 có mặt trong prompt
    for phrase in ("Chỉ dùng ngữ cảnh", "Không bịa số liệu", "Trích dẫn", "TRÙNG TỪ KHÓA", "Áp dụng", "nhiễu OCR"):
        assert phrase in text


def test_system_prompt_without_placeholder_rejected(tmp_path):
    p = tmp_path / "bad.md"
    p.write_text("[MOCK] prompt thiếu placeholder", encoding="utf-8")
    with pytest.raises(ValueError):
        load_system_prompt(p)


def test_format_chunk_contains_citation_title_ap_dung_page_and_text():
    block = format_chunk(2, mock_chunk(article="Điều 3", khoan="Khoản 1-2"))
    assert '<doan_trich so="2">' in block
    assert f"Trích dẫn: [{MOCK_SO_HIEU} - Điều 3, Khoản 1-2]" in block
    assert "Văn bản: [MOCK_DOC_01] Văn bản giả lập (901/QĐ-MOCK)" in block
    assert "Áp dụng: [MOCK] từ năm học A" in block
    assert "Hiệu lực: còn hiệu lực" in block
    assert "Trang: 3-4" in block
    assert "Nội dung giả lập" in block
    assert OCR_WARNING_LINE not in block


def test_format_chunk_flags_noisy_table_and_accepts_plain_dict():
    block = format_chunk(1, mock_meta(noisy=True))
    assert OCR_WARNING_LINE in block


def test_build_prompt_keeps_chunk_order_and_question():
    chunks = [mock_chunk(article="Điều 1"), mock_chunk(article="Điều 2", so_hieu=MOCK_SO_HIEU_2)]
    bundle = build_prompt("  [MOCK] câu hỏi?  ", chunks)
    assert bundle.context_citations == (f"[{MOCK_SO_HIEU} - Điều 1]", f"[{MOCK_SO_HIEU_2} - Điều 2]")
    assert bundle.user.index("Điều 1") < bundle.user.index("Điều 2")
    assert bundle.user.rstrip().endswith("CÂU HỎI: [MOCK] câu hỏi?")
    assert REFUSAL_MESSAGE in bundle.system


@pytest.mark.parametrize("question,chunks", [("", [object()]), ("   ", [object()]), ("[MOCK] q", [])])
def test_build_prompt_rejects_empty_question_or_context(question, chunks):
    with pytest.raises(ValueError):
        build_prompt(question, chunks)


# ---------------- threshold.py ----------------


def test_default_threshold_is_0_50():
    assert DEFAULT_SIMILARITY_THRESHOLD == 0.50


@pytest.mark.parametrize(
    "scores,expected",
    [([0.62, 0.48], True), ([0.49, 0.30], False), ([0.50], True), ([], False)],
)
def test_check_threshold_uses_max_dense_score(scores, expected):
    chunks = [mock_chunk(dense=s, article=f"Điều {i}") for i, s in enumerate(scores, start=1)]
    d = check_threshold(chunks, 0.50)
    assert d.passed is expected
    assert d.top_score == (max(scores) if scores else None)
    assert d.reason


def test_top_dense_score_ignores_none():
    class C:
        dense_score = None

    assert top_dense_score([C(), mock_chunk(dense=0.4)]) == 0.4


@pytest.mark.parametrize("bad", [-0.1, 1.5])
def test_threshold_out_of_range_rejected(bad):
    with pytest.raises(ValueError):
        check_threshold([mock_chunk()], bad)


# ---------------- citation.py ----------------


def test_extract_citations_splits_dedupes_and_ignores_non_citation_brackets():
    ans = (
        f"Ý A [{MOCK_SO_HIEU} - Điều 1]. Ý B [{MOCK_SO_HIEU} - Điều 1; {MOCK_SO_HIEU_2} - Điều 2]. "
        "Ô bảng [KHÔNG RÕ]. Thiếu số hiệu [Điều 9]."
    )
    assert cit.extract_citations(ans) == [
        f"{MOCK_SO_HIEU} - Điều 1",
        f"{MOCK_SO_HIEU_2} - Điều 2",
        "Điều 9",
    ]


@pytest.mark.parametrize(
    "text,expected",
    [("Khoản 3", ((3, 3),)), ("Khoản 1-3", ((1, 3),)), ("khoản 2, 4", ((2, 2), (4, 4))), ("Khoản 5–6", ((5, 6),)),
     ("Khoản 3-1", ((1, 3),)), ("Khoản 1-2 và 5", ((1, 2), (5, 5))), ("Điều 1", ())],
)
def test_parse_khoan(text, expected):
    assert cit.parse_khoan(text) == expected


@pytest.mark.parametrize("cited", ["Khoản 1-1000000", "Khoản 1-1000000000", "Khoản 2, 1-1000000000", "Khoản 1-" + "9" * 200])
@pytest.mark.parametrize("chunk_khoan", ["Khoản 5", None])
def test_absurd_khoan_range_is_invalid_and_uses_no_memory(cited, chunk_khoan):
    ch = mock_chunk(article="Điều 3", khoan=chunk_khoan)
    tracemalloc.start()
    try:
        rep = cit.verify_citations(f"x [{MOCK_SO_HIEU} - Điều 3, {cited}]", [ch])
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert rep.has_invalid and rep.sources == ()  # số Khoản không thể có thật: không coi là trích dẫn hợp lệ
    assert peak < 1_000_000


def test_normalize_so_hieu_tolerates_spacing_and_case():
    assert cit.normalize_so_hieu("901 / qđ - mock") == cit.normalize_so_hieu(MOCK_SO_HIEU)
    assert cit.normalize_so_hieu("không có") is None


def test_verify_exact_citation_returns_source_fields():
    ch = mock_chunk(article="Điều 3", khoan="Khoản 2", chunk_id="mock#3-2")
    rep = cit.verify_citations(f"Nội dung [{MOCK_SO_HIEU} - Điều 3, Khoản 2].", [ch])
    assert not rep.has_invalid
    assert rep.checks[0].exact and rep.checks[0].chunk_ids == ("mock#3-2",)
    s = rep.sources[0]
    assert (s.chunk_id, s.page, s.ap_dung, s.so_hieu) == ("mock#3-2", "3-4", "[MOCK] từ năm học A", MOCK_SO_HIEU)
    assert s.excerpt.startswith("[MOCK_DOC_01] Điều 3")  # đã bỏ dòng tiêu đề
    assert "Nội dung giả lập" in s.text


@pytest.mark.parametrize(
    "cited,chunk_khoan,valid",
    [
        ("Điều 3, Khoản 2", "Khoản 1-6", True),  # khoản nằm trong khoảng của chunk
        ("Điều 3", "Khoản 1-6", True),  # trích dẫn cấp Điều khớp chunk cấp Khoản
        ("Điều 3, Khoản 4", None, True),  # chunk cả Điều chứa mọi Khoản
        ("Điều 3, Khoản 7", "Khoản 1-6", False),  # khoản ngoài khoảng
        ("Điều 3, Khoản 5-9", "Khoản 1-6", True),  # hai khoảng giao nhau một phần
        ("Điều 3, Khoản 1, 3", "Khoản 2", False),  # danh sách rời, không lấp khoảng giữa
        ("Điều 4", "Khoản 1-6", False),  # sai Điều
        ("điều 3 khoản 2", "Khoản 2", True),  # viết thường, thiếu dấu phẩy
        ("Khoản 2 Điều 3", "Khoản 2", True),  # đảo thứ tự
        ("Điều 3, Khoản 2, điểm a", "Khoản 2", True),
    ],
)
def test_verify_partial_matching_rules(cited, chunk_khoan, valid):
    ch = mock_chunk(article="Điều 3", khoan=chunk_khoan)
    rep = cit.verify_citations(f"x [{MOCK_SO_HIEU} - {cited}]", [ch])
    assert rep.checks[0].valid is valid
    assert bool(rep.sources) is valid


def test_verify_flags_citation_not_in_context_and_wrong_document():
    ch = mock_chunk(article="Điều 3")
    rep = cit.verify_citations(f"a [{MOCK_SO_HIEU} - Điều 3] b [{MOCK_SO_HIEU_2} - Điều 3] c [Điều 9]", [ch])
    assert rep.has_invalid
    assert rep.invalid == (f"{MOCK_SO_HIEU_2} - Điều 3", "Điều 9")
    assert len(rep.sources) == 1


def test_verify_non_article_sections_and_leading_zeros():
    chunks = [
        mock_chunk(article="Mẫu số 05", chunk_id="mau"),
        mock_chunk(article="Chương I, Mục 1", chunk_id="muc"),
        mock_chunk(article="Phụ lục III", chunk_id="pl"),
    ]
    rep = cit.verify_citations(
        f"[{MOCK_SO_HIEU} - Mẫu số 5] [{MOCK_SO_HIEU} - Mục 1] [{MOCK_SO_HIEU} - Phụ lục III] [{MOCK_SO_HIEU} - Phụ lục II]",
        chunks,
    )
    assert [c.valid for c in rep.checks] == [True, True, True, False]
    assert [s.chunk_id for s in rep.sources] == ["mau", "muc", "pl"]


def test_verify_sources_deduplicated_in_citation_order_and_ocr_pages():
    a = mock_chunk(article="Điều 1", chunk_id="a")
    b = mock_chunk(article="Điều 2", chunk_id="b", noisy=True)
    rep = cit.verify_citations(f"[{MOCK_SO_HIEU} - Điều 2] [{MOCK_SO_HIEU} - Điều 1] [{MOCK_SO_HIEU} - Điều 2]", [a, b])
    assert [s.chunk_id for s in rep.sources] == ["b", "a"]
    assert rep.ocr_noisy_pages == (f"{MOCK_SO_HIEU} tr. 3-4",)


def test_verify_without_citations():
    rep = cit.verify_citations("[MOCK] trả lời không trích dẫn", [mock_chunk()])
    assert not rep.has_citations and not rep.has_invalid and rep.sources == ()


def test_chunk_key_falls_back_to_parsing_citation_when_metadata_missing():
    meta = {"chunk_id": "raw", "citation": f"[{MOCK_SO_HIEU} - Điều 8, Khoản 1-2]", "content": "[MOCK_DOC_01]"}
    rep = cit.verify_citations(f"[{MOCK_SO_HIEU} - Điều 8, Khoản 2]", [meta])
    assert rep.checks[0].valid


# ---------------- trích dẫn trong ngoặc tròn ----------------


def test_parenthesized_citation_is_verified_like_brackets():
    chunk = mock_chunk(article="Phụ lục II", chunk_id="p2")
    answer = (f"* **[MOCK] nhóm A:**\n  1. Đơn đề nghị (mẫu 1, Phụ lục III).\n  *({MOCK_SO_HIEU} - Phụ lục II)*\n"
              f"* **[MOCK] nhóm B:**\n  *({MOCK_SO_HIEU} – Phụ lục II)*")
    rep = cit.verify_citations(answer, [chunk])
    assert [s.chunk_id for s in rep.sources] == ["p2"] and not rep.has_invalid
    assert rep.checks[0].raw == f"{MOCK_SO_HIEU} - Phụ lục II" and rep.checks[0].exact


@pytest.mark.parametrize("prose", [
    "(thang điểm 4)", "(nếu có)", "(mẫu 1, Phụ lục III)", "(Khoản 2)", "(theo khoản 6 Điều 5 Quy định này)",
    f"({MOCK_SO_HIEU})", f"(Quyết định số {MOCK_SO_HIEU} ngày 01 tháng 01)", f"({MOCK_SO_HIEU}, áp dụng từ năm học A)",
    f"(ban hành kèm theo {MOCK_SO_HIEU}, xem Điều 3)",
])
def test_parenthesized_prose_is_not_a_citation(prose):
    assert cit.extract_citations(f"[MOCK] nội dung {prose} tiếp theo.") == []


@pytest.mark.parametrize("cited", [
    f"{MOCK_SO_HIEU} - Điều 99", f"{MOCK_SO_HIEU_2} - Điều 1", f"{MOCK_SO_HIEU} - Điều 1, Khoản 9",
    f"{MOCK_SO_HIEU} - Phụ lục 3"])
def test_wrong_parenthesized_citation_is_flagged(cited):
    rep = cit.verify_citations(f"[MOCK] ý ({cited}).", [mock_chunk(article="Điều 1", khoan="Khoản 1-3")])
    assert rep.invalid == (cited,) and rep.sources == ()


def test_mixed_bracket_and_parenthesis_citations_keep_order_without_double_count():
    answer = (f"a ({MOCK_SO_HIEU} - Điều 2) b [{MOCK_SO_HIEU} - Điều 1 (sửa đổi)] c ([{MOCK_SO_HIEU} - Điều 3]) "
              f"d ({MOCK_SO_HIEU} - Điều 4; {MOCK_SO_HIEU} - Điều 5, {MOCK_SO_HIEU_2} - Phụ lục 1)")
    assert cit.extract_citations(answer) == [
        f"{MOCK_SO_HIEU} - Điều 2", f"{MOCK_SO_HIEU} - Điều 1 (sửa đổi)", f"{MOCK_SO_HIEU} - Điều 3",
        f"{MOCK_SO_HIEU} - Điều 4", f"{MOCK_SO_HIEU} - Điều 5", f"{MOCK_SO_HIEU_2} - Phụ lục 1"]


def test_make_excerpt_truncates():
    assert cit.make_excerpt("[hdr]\n" + "a " * 400, limit=20).endswith("…")
    assert cit.make_excerpt("ngắn") == "ngắn"


@pytest.mark.parametrize(
    "answer,valid_cite,expected",
    [
        (REFUSAL_MESSAGE, False, True),
        (REFUSAL_MESSAGE.rstrip("."), False, True),
        (f"“{REFUSAL_MESSAGE}”", False, True),
        ("", False, True),
        (f"Theo văn bản thì... {REFUSAL_MESSAGE}", False, True),  # có câu từ chối, không trích dẫn hợp lệ
        (f"Ý A [{MOCK_SO_HIEU} - Điều 1]. Phần còn lại: {REFUSAL_MESSAGE}", True, False),  # trả lời một phần
        (f"Ý A [{MOCK_SO_HIEU} - Điều 1].", True, False),
    ],
)
def test_is_refusal(answer, valid_cite, expected):
    rep = cit.verify_citations(answer, [mock_chunk(article="Điều 1")]) if valid_cite else None
    assert cit.is_refusal(answer, rep) is expected

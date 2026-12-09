"""Unit test cho scripts/text_cleanup.py (bước làm sạch trước khi chunk/embedding).

Chỉ dùng chuỗi giả lập [MOCK] hoặc cụm từ ngắn để kiểm tra cơ chế, không chứa nội dung quy chế.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from text_cleanup import (  # noqa: E402
    OcrFixer,
    collapse_garbage_tokens,
    is_junk_line,
    is_title_continuation,
    normalize_mau_label,
    normalize_phuluc_label,
    split_units_by_tokens,
)

RULES = {
    "syllables": {"kêt": "kết", "quyét": "quyết"},
    "phrases": {"khiến trách": "khiển trách", "tô chức": "tổ chức", "kết quá": "kết quả"},
}


@pytest.fixture
def fixer():
    return OcrFixer(RULES)


class TestOcrFixer:
    def test_fixes_lowercase_phrase(self, fixer):
        line, n = fixer.fix("[MOCK] 1. Khiến trách. 2. tô chức họp")
        assert line == "[MOCK] 1. Khiển trách. 2. tổ chức họp"
        assert n == 2

    def test_preserves_all_caps(self, fixer):
        line, _ = fixer.fix("CHƯƠNG II - TÔ CHỨC THỰC HIỆN")
        assert line == "CHƯƠNG II - TỔ CHỨC THỰC HIỆN"

    def test_syllables_applied_before_phrases(self, fixer):
        # "kêt quá" -> syllable "kết quá" -> phrase "kết quả"
        line, n = fixer.fix("KÊT QUÁ rèn luyện")
        assert line == "KẾT QUẢ rèn luyện"
        assert n == 2

    def test_does_not_match_inside_longer_word(self, fixer):
        line, n = fixer.fix("ngôt chức")  # "tô chức" không đứng trọn từ
        assert line == "ngôt chức"
        assert n == 0

    def test_counts_are_tracked(self, fixer):
        fixer.fix("QUYÉT ĐỊNH")
        fixer.fix("quyét định")
        assert fixer.counts["quyét→quyết"] == 2


class TestIsJunkLine:
    @pytest.mark.parametrize("line", ["VÁ\\", "#,M //", "I*{", "Hí", "xxx", "‡NL", "\\Š 8ð ⁄z", "“", "N"])
    def test_detects_stamp_and_signature_noise(self, line):
        assert is_junk_line(line)

    @pytest.mark.parametrize(
        "line",
        [
            "2",
            "10",
            "4.1",
            "II",
            "CVHT",
            "(Ký, đóng dấu)",
            "| 1 | [MOCK] dòng bảng |",
            "a) Đối với cá nhân",
            "....................",
            "5_ | Từ 0 đến 5 điểm",
            "I|*|{",  # có '|' -> coi là dòng bảng, không tự bỏ
            "Giỏi ` 8.5—10 A 4.0",  # hàng bảng quy đổi điểm, OCR nhiễu nhẹ
            "Số QÐ, ngày QÐ",  # 'Ð' là OCR của 'Đ'
            "định này./ #",  # đuôi câu điều khoản + rác chữ ký: giữ vì có >=2 từ tiếng Việt
            "[MOCK] Căn cứ Quyết định số 03⁄NQ-HĐT ngày ... của Hội đồng trường",
        ],
    )
    def test_keeps_meaningful_lines(self, line):
        assert not is_junk_line(line)


class TestCollapseGarbageTokens:
    def test_replaces_corrupted_dot_leader(self):
        line, n = collapse_garbage_tokens("Họ tên: eeeeceeeeeseeseemeseesssasxyzabc nhà")
        assert line == "Họ tên: .......... nhà"
        assert n == 1

    def test_keeps_normal_text_and_urls(self):
        text = "[MOCK] xem https://example.edu.vn/page/van-ban-noi-bo-dai-hon"
        assert collapse_garbage_tokens(text) == (text, 0)

    def test_keeps_legal_citation_number(self):
        text = "Thông tư 01/2006/TTLT-BGD&ĐT-BNV-BTC ngày 23/01/2006"
        assert collapse_garbage_tokens(text) == (text, 0)

    def test_preserves_label_before_dot_leader(self):
        line, n = collapse_garbage_tokens("Số CCCD:.........................-.c-c-cccceeceee")
        assert line == "Số CCCD:.........."
        assert n == 1


class TestTitleContinuation:
    def test_lowercase_line_after_unfinished_title(self):
        assert is_title_continuation("[MOCK] Tổ chức kiểm tra và khiếu", "nại điểm")

    def test_list_item_is_not_continuation(self):
        assert not is_title_continuation("[MOCK] Tiêu chuẩn", "a) Có đủ điều kiện")

    def test_numbered_clause_is_not_continuation(self):
        assert not is_title_continuation("[MOCK] Tiêu chuẩn", "1. Sinh viên")

    def test_finished_title_is_not_continued(self):
        assert not is_title_continuation("[MOCK] Hình thức kỷ luật.", "và tiếp")


class TestLabels:
    def test_phuluc_roman_ocr_errors_inferred_from_sequence(self):
        assert normalize_phuluc_label("H", prev=1, prev_roman=True) == ("II", 2, True)
        assert normalize_phuluc_label("HH", prev=2, prev_roman=True) == ("III", 3, True)

    def test_phuluc_valid_labels_kept(self):
        assert normalize_phuluc_label("I", prev=0, prev_roman=False) == ("I", 1, True)
        assert normalize_phuluc_label("2", prev=1, prev_roman=False) == ("2", 2, False)
        assert normalize_phuluc_label("", prev=3, prev_roman=False) == ("", 3, False)

    def test_mau_extra_digit_removed_when_sequence_matches(self):
        assert normalize_mau_label("011", prev=0) == ("01", 1, True)
        assert normalize_mau_label("051", prev=4) == ("05", 5, True)

    def test_mau_extra_digit_removed_after_table_of_contents(self):
        # mục lục liệt kê Mẫu 01..14 trước, mẫu thật bắt đầu lại từ 01
        assert normalize_mau_label("011", prev=14) == ("01", 1, True)

    def test_mau_valid_kept(self):
        assert normalize_mau_label("02", prev=1) == ("02", 2, False)
        assert normalize_mau_label("9", prev=8) == ("9", 9, False)


class TestSplitUnitsByTokens:
    @staticmethod
    def count(text):
        return len(text.split())

    def test_small_part_unchanged(self):
        units = [("a b", 0, 3), ("c d", 4, 7)]
        assert split_units_by_tokens(units, "H", self.count, budget=10) == [units]

    @staticmethod
    def _squash(groups):
        return "".join("".join(u[0].split()) for g in groups for u in g)

    def test_splits_on_sentence_boundaries_within_budget(self):
        units = [(f"w{i} x y.", i * 10, i * 10 + 7) for i in range(6)]  # mỗi câu kết thúc bằng '.'
        groups = split_units_by_tokens(units, "H", self.count, budget=8)
        assert all(self.count("H\n" + "\n".join(u[0] for u in g)) <= 8 for g in groups)
        assert self._squash(groups) == "".join(f"w{i}xy." for i in range(6))

    def test_prefers_cut_before_new_clause_over_mid_sentence(self):
        units = [
            ("1. a b c d", 0, 10),
            ("e f g.", 11, 17),
            ("2. h i j", 18, 26),
            ("k l m n", 27, 34),  # tiếp câu của khoản 2 (ngắt dòng cứng)
            ("o p.", 35, 39),
        ]
        groups = split_units_by_tokens(units, "H", self.count, budget=13)
        assert any(g[0][0].startswith("2.") for g in groups)   # ranh giới khoản được giữ làm chỗ cắt
        assert self._squash(groups) == "1.abcdefg.2.hijklmno p.".replace(" ", "")

    def test_short_tail_borrows_lines_from_previous_group(self):
        units = [(("x " * 40).strip() + ".", i * 100, i * 100 + 80) for i in range(3)] + [("tail.", 400, 405)]
        groups = split_units_by_tokens(units, "H", self.count, budget=121)
        assert len(groups) >= 2
        # nhóm cuối không còn là mảnh vụn "tail." lẻ loi
        assert sum(len(u[0]) for u in groups[-1]) >= 150

    def test_repeats_markdown_table_header(self):
        hdr = [("| TT | Nội dung |", 0, 17), ("|---|---|", 18, 27)]
        rows = [(f"| {i} | r r r |", 28 + i * 15, 40 + i * 15) for i in range(6)]
        groups = split_units_by_tokens(hdr + rows, "H", self.count, budget=20)
        assert len(groups) > 1
        for g in groups[1:]:
            assert g[0][0] == hdr[0][0] and g[1][0] == hdr[1][0]
            assert g[0][1] is None  # header lặp lại không có offset gốc

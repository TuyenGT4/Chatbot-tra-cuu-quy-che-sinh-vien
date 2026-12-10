"""Kiểm thử dữ liệu sau khi tích hợp bảng/công thức chép tay (P2) vào chunks.jsonl.

Chỉ kiểm tra cấu trúc/ký hiệu của bản chép tay đã đối chiếu PDF; không chứa nội dung quy chế tự soạn.
"""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from chunk import apply_patches  # noqa: E402
from text_cleanup import split_units_by_tokens  # noqa: E402

CHUNKS = ROOT / "dataset_processed" / "chunks.jsonl"
needs_chunks = pytest.mark.skipif(not CHUNKS.exists(), reason="chưa chạy scripts/chunk.py")


@pytest.fixture(scope="module")
def chunks():
    return [json.loads(l) for l in CHUNKS.open(encoding="utf-8")]


def _text(c):
    return c.get("text") or c.get("content") or ""


def _joined(chunks, prefix):
    return "\n".join(_text(c) for c in chunks if c["chunk_id"].startswith(prefix))


D1835 = "1835_2024_quy_che_dao_tao#vb-d"
REVIEW_MARKERS = ["STATUS", "DRAFT", "CẦN ĐỐI CHIẾU", "CHỜ DUYỆT", "manual_table:", "<!--", "-->"]


@needs_chunks
def test_no_review_notes_in_chunks(chunks):
    bad = [(c["chunk_id"], m) for c in chunks for m in REVIEW_MARKERS if m in _text(c)]
    assert not bad, bad[:5]


@needs_chunks
def test_no_superscript_or_unicode_subscript_symbols(chunks):
    bad = [c["chunk_id"] for c in chunks if re.search(r"[BCD]⁺|[₀-₉]", _text(c))]
    assert not bad, bad[:5]


@needs_chunks
def test_no_noisy_chunk_is_searchable_by_default(chunks):
    bad = [c["chunk_id"] for c in chunks if c["ocr_noisy_table"] and c["tim_kiem_mac_dinh"]]
    assert not bad, bad


@needs_chunks
def test_noisy_flag_only_remains_for_331(chunks):
    assert {c["doc_id"] for c in chunks if c["ocr_noisy_table"]} <= {"331_2024_danh_gia_ren_luyen"}


@needs_chunks
def test_1835_dieu20_keeps_all_khoan(chunks):
    t = _joined(chunks, D1835 + "20")
    assert "a = (a_1*3 + a_2*7)/10" in t and "a = (a_1*5 + a_2*5)/10" in t
    assert "| 8.5 – 10 | A | 4.0 |" in t
    assert "B+" in t and "D+" in t
    assert "điểm I sẽ được chuyển thành điểm F" in t
    assert re.search(r"30\s*%", t), "mất quy định cấm thi 30%"


@needs_chunks
def test_1835_dieu23_keeps_definitions_and_tables(chunks):
    t = _joined(chunks, D1835 + "23")
    assert "B+ tương ứng với 3,5" in t
    assert "A = (Σ(i=1..N) a_i * n_i) / (Σ(i=1..N) n_i)" in t
    assert "| Từ 3,60 đến 4,0 | Xuất sắc |" in t
    assert "| Năm thứ năm | 4M ≤ N < 5M | Từ 128 trở lên |" in t
    assert re.search(r"6\.\s+Điểm trung bình tích lũy", t), "mất định nghĩa ĐTB tích lũy (khoản 6)"


@needs_chunks
def test_1835_dieu23_second_table_does_not_inherit_first_table_header(chunks):
    for c in chunks:
        if c["chunk_id"].startswith(D1835 + "23"):
            lines = _text(c).split("\n")
            first_nam = next((i for i, l in enumerate(lines) if l.startswith("| Năm thứ")), None)
            if first_nam is not None:       # hàng khoản 9 phải đứng sau header "| Trình độ |" của chính bảng đó
                assert "| Trình độ | Số tín chỉ tích lũy | Chi tiết - Kĩ sư | Chi tiết - Cử nhân |" in lines[:first_nam], c["chunk_id"]


@needs_chunks
def test_1835_dieu24_typos_fixed(chunks):
    t = _joined(chunks, D1835 + "24")
    assert "xử lú" not in t and "cho sinh về" not in t
    assert "phương án xử lý học tập theo tín chỉ; tờ trình" in t
    assert "Thông báo cho sinh viên về kết quả xử lý học tập theo tín chỉ" in t


@needs_chunks
def test_1089_pl2_group_headings_not_orphaned(chunks):
    pl2 = [c for c in chunks if c["chunk_id"].startswith("1089_2026_mien_giam_hoc_phi#pl-phulucii")]
    assert len(pl2) > 1
    for c in pl2:
        last = [l for l in _text(c).split("\n") if l.strip()][-1]
        assert not re.match(r"^\|\s*[IVX]+\.\s", last), (c["chunk_id"], last[:60])
    # mỗi tiêu đề nhóm đi liền một hàng dữ liệu
    t = "\n".join(_text(c) for c in pl2)
    assert re.search(r"\| II\. SINH VIÊN[^\n]*\n\| \d+ \|", t)


@needs_chunks
def test_1089_pl3_is_form_and_labelled(chunks):
    c = next(c for c in chunks if "MẪU ĐƠN ĐỀ NGHỊ HƯỚNG CHÍNH SÁCH" in _text(c) and c["chunk_id"].startswith("1089"))
    assert c["article"] == "Phụ lục III"
    assert c["loai_noi_dung"] == "mau_bieu" and c["tim_kiem_mac_dinh"] is False


@needs_chunks
def test_every_chunk_has_ap_dung_key_and_clean_article_title(chunks):
    assert all("ap_dung" in c for c in chunks)
    assert any(c["ap_dung"] for c in chunks)
    d20 = next(c for c in chunks if c["chunk_id"].startswith(D1835 + "20"))
    assert d20["article_title"] and not re.search(r"['\"’”:;\-–]\s*$", d20["article_title"])


@needs_chunks
def test_1835_dieu24_keeps_table_and_khoan4(chunks):
    t = _joined(chunks, D1835 + "24")
    assert "Rà soát, đánh giá và tổng hợp dữ liệu điểm trung bình học kỳ" in t
    m = re.search(r"4\.\s+Một số lưu ý khi xử lý kết quả học tập theo tín chỉ(.*)", t, re.S)
    assert m, "mất khoản 4 Điều 24"
    points = re.findall(r"^-?([a-zđ]\))", m.group(1), re.M)
    assert points == ["a)", "b)", "c)", "đ)"], points      # bản in: a, b, c, đ (không có d)


@needs_chunks
def test_1835_formulas_and_thresholds(chunks):
    assert "TCHP_i * MHP_i" in _joined(chunks, D1835 + "4")
    assert "b = (b_1*3 + b_2*7)/10" in _joined(chunks, D1835 + "26")
    assert "≥ 3,60" in _joined(chunks, D1835 + "28")


@needs_chunks
def test_1800_oneuni_and_email(chunks):
    t = _joined(chunks, "1800_2026_van_hoa_hoc_duong")
    assert "(App OneUni)" in t and "cthssv@epu.edu.vn" in t


@needs_chunks
def test_1018_has_kkht_not_kkhit(chunks):
    t = _joined(chunks, "1018_2026_hoc_bong")
    assert "KKHIT" not in t and "KKHT" in t


@needs_chunks
def test_2022_abbreviation_table_has_cvht(chunks):
    assert "| 2 | CVHT | Cố vấn học tập. |" in _joined(chunks, "2022_2026_quy_trinh_ky_luat")


@needs_chunks
def test_543_tail_and_pl2_present(chunks):
    t = _joined(chunks, "543_2026_dieu_chinh_danh_gia_ren_luyen")
    assert "ngày 12 tháng 3 năm 2026" in t
    assert "HƯỚNG DẪN CHẤM" in t
    assert "chịu trách nhiệm thi hành Quyết định" in t


# ---------- đơn vị: patch không có end_re (vùng thay kéo dài tới hết văn bản) ----------
def test_patch_without_end_re_replaces_until_eof(tmp_path):
    f = tmp_path / "block.md"
    f.write_text("<!-- ghi chú -->\n[MOCK] khối thay thế\n", encoding="utf-8")
    items = [("PAGE", 1), (1, "[MOCK_DOC_01] Điều 1"), (1, "[MOCK] đoạn A"), ("PAGE", 2), (2, "[MOCK] đoạn B")]
    patches = [{"doc_id": "d", "start_re": r"^\[MOCK\] đoạn A", "start_inclusive": True,
                "blocks": [{"kind": "inline", "file": str(f), "page_end": 2}]}]

    out = apply_patches(items, "d", patches)

    manual = [it for it in out if it[0] == "MANUAL"]
    assert len(manual) == 1 and manual[0][1]["text"] == "[MOCK] khối thay thế"
    assert (1, "[MOCK] đoạn A") not in out and (2, "[MOCK] đoạn B") not in out
    assert (1, "[MOCK_DOC_01] Điều 1") in out


def test_patch_with_missing_start_exits(tmp_path):
    with pytest.raises(SystemExit):
        apply_patches([(1, "[MOCK] x")], "d", [{"doc_id": "d", "start_re": r"^không có", "blocks": []}])


# ---------- đơn vị: mỗi bảng lặp header của chính nó khi bị tách ----------
def test_split_repeats_header_of_the_table_being_split():
    rows = ["| H1a | H1b |", "|---|---|", "| x1 | y1 |", "9. Tiêu đề bảng hai",
            "| H2a | H2b |", "|---|---|"] + [f"| r{i} | " + "w " * 30 + "|" for i in range(12)]
    units = [(t, i * 1000, i * 1000 + len(t)) for i, t in enumerate(rows)]

    groups = split_units_by_tokens(units, "hdr", lambda s: len(s.split()), 60)

    assert len(groups) > 1
    for g in groups[1:]:
        texts = [u[0] for u in g]
        if any(t.startswith("| r") for t in texts):
            assert "| H1a | H1b |" not in texts
    assert any(g[0][0] == "| H2a | H2b |" and g[0][1] is None for g in groups[1:])

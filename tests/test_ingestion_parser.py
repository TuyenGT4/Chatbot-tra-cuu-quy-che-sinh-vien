"""Parser dùng chung: khóa byte của chunks.jsonl, bản xem trước, đọc file nguồn. Chỉ dùng văn bản [MOCK]."""
import hashlib
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from conftest import CHUNK_INPUTS, CHUNK_SCRIPT, DATASET, ROOT, _tokenizer_available  # noqa: E402

from rag.ingestion import source  # noqa: E402
from rag.ingestion.preview import DocumentMeta, ExistingDocument, build_plan, detect_start_part  # noqa: E402

# Đầu ra của scripts/chunk.py trước khi tách parser. Đổi quy tắc cắt chunk CÓ CHỦ ĐÍCH thì mới cập nhật các giá trị này.
GOLDEN_SHA256 = {
    "chunks.jsonl": "92493b72222df5c3ca9d3f7b0ae855a29fbd9ba60a128202a1ca4938a689b9b2",
    "chunks_stats.json": "461d55cb97dab708162b87ee568ec71b4c0e81476fa36d2fbac77fdd7889bc94",
    "chunks_warnings.txt": "3869f50f8b985c2df1011627fc402dca9e50ec4816ef43e20d89d7c6908e09fb",
    "chunks_preview.md": "6222391f297de9344e3e9c61decc16834bdde1df19c1b396c7de47691b7d9a1e",
    "ocr_cleanup_report.json": "5bc77cc2669aacb5ccae1e0a8174cfda52d7a6dfb8f7b3b5429701d914a37956",
}

NOW = datetime(2026, 12, 28, tzinfo=UTC)
META = DocumentMeta("mock_2026", "901/QĐ-MOCK", "[MOCK_DOC_01]".strip("[]"))
TEXT = "\n".join([
    "Điều 1. MOCK phạm vi", "Nội dung giả lập alpha.",
    "Điều 2. MOCK đối tượng", "1. Khoản giả lập beta.", "2. Khoản giả lập gamma.",
])


def count(text):
    return len(text.split())


def plan(text=TEXT, existing=None, meta=META):
    return build_plan(meta, text, existing, count)


def as_rows(p, **over):
    """Bản đang có trong DB, dựng từ một kế hoạch."""
    return [{"chunk_id": c.data["chunk_id"], "article": c.data["article"], "citation": c.data["citation"],
             "content": c.data["text"], "hieu_luc": c.data["hieu_luc"], "bi_sua_doi_boi": c.data["bi_sua_doi_boi"],
             "updated_at": NOW, "ocr_noisy_table": False, "loai_noi_dung": c.data["loai_noi_dung"], "manual_override": False,
             "search_choice": c.data["tim_kiem_mac_dinh"], **over} for c in p.chunks]


def test_chunk_script_output_is_byte_identical(tmp_path):
    if reason := _tokenizer_available():
        pytest.skip(reason)
    for name in CHUNK_INPUTS:
        src = DATASET / name
        shutil.copytree(src, tmp_path / name) if src.is_dir() else shutil.copy2(src, tmp_path / name)
    subprocess.run([sys.executable, str(CHUNK_SCRIPT), str(tmp_path)], check=True, capture_output=True, cwd=ROOT)
    actual = {n: hashlib.sha256((tmp_path / n).read_bytes()).hexdigest() for n in GOLDEN_SHA256}
    assert actual == GOLDEN_SHA256


# ---------------- xem trước ----------------

def test_plan_for_new_document_marks_all_added_and_has_no_page():
    p = plan()
    assert [c.data["article"] for c in p.chunks] == ["Điều 1", "Điều 2"]
    assert {c.change for c in p.chunks} == {"added"} and all(c.data["tim_kiem_mac_dinh"] for c in p.chunks)
    assert all(c.data[k] is None for c in p.chunks for k in ("page", "page_start", "page_end"))
    assert p.stats()["total"] == 2 and p.stats()["searchable"] == 2 and p.unplaced_lines == []
    assert any("số trang" in w for w in p.warnings)


def test_plan_keeps_page_numbers_from_markers():
    p = plan("===== PAGE 1 =====\n" + TEXT.replace("Điều 2.", "===== PAGE 2 =====\nĐiều 2."))
    assert [c.data["page"] for c in p.chunks] == ["1-2", "2"]  # như chunk.py: trang kết thúc tính cả mốc trang kế


def test_plan_diff_against_existing_version():
    rows = as_rows(plan())
    assert plan(existing=ExistingDocument(True, "file", rows)).counts()["unchanged"] == 2
    p = plan(TEXT.replace("alpha", "omega") + "\nĐiều 3. MOCK mới\nNội dung thêm.", ExistingDocument(True, "file", rows))
    assert [c.change for c in p.chunks] == ["changed", "unchanged", "added"]
    assert "alpha" in p.chunks[0].old_text and "omega" in p.chunks[0].data["text"]
    p = plan(TEXT.split("Điều 2.")[0], ExistingDocument(True, "file", rows))
    assert [r["article"] for r in p.removed] == ["Điều 2"] and p.counts()["removed"] == 1


def test_plan_reports_manual_overrides():
    rows = as_rows(plan(), manual_override=True)
    p = plan(TEXT.split("Điều 2.")[0], ExistingDocument(True, "file", rows))
    assert p.chunks[0].change == "kept_manual"
    assert (p.counts()["manual_override"], p.counts()["manual_removed"]) == (2, 1)


def test_amended_flag_and_template_are_inherited_and_never_searchable():
    rows = as_rows(plan())
    rows[0] |= {"hieu_luc": "bi_sua_doi", "bi_sua_doi_boi": "902/QĐ-MOCK", "search_choice": False}
    rows[1] |= {"loai_noi_dung": "mau_bieu", "search_choice": True}
    first, second = (c.data for c in plan(existing=ExistingDocument(True, "file", rows)).chunks)
    assert (first["hieu_luc"], first["bi_sua_doi_boi"], first["tim_kiem_mac_dinh"]) == ("bi_sua_doi", "902/QĐ-MOCK", False)
    assert (second["loai_noi_dung"], second["tim_kiem_mac_dinh"]) == ("mau_bieu", False)


def test_document_without_searchable_chunks_stays_hidden():
    rows = as_rows(plan(), search_choice=False)
    p = plan(existing=ExistingDocument(True, "file", rows))
    assert p.stats()["searchable"] == 0 and any("giữ như vậy" in w for w in p.warnings)


def test_amended_document_is_not_searchable():
    meta = DocumentMeta("mock_2026", "901/QĐ-MOCK", "MOCK", hieu_luc="bi_sua_doi", bi_sua_doi_boi="902/QĐ-MOCK")
    chunks = [c.data for c in plan(meta=meta).chunks]
    assert {(c["bi_sua_doi_boi"], c["tim_kiem_mac_dinh"]) for c in chunks} == {("902/QĐ-MOCK", False)}


def test_digest_covers_input_and_db_state_but_not_active_flag():
    rows = as_rows(plan())
    base = plan(existing=ExistingDocument(True, "file", rows)).digest
    assert plan(existing=ExistingDocument(False, "file", rows)).digest == base
    edited = [rows[0] | {"manual_override": True}, rows[1]]
    assert plan(existing=ExistingDocument(True, "file", edited)).digest != base
    assert plan(TEXT + " thêm", ExistingDocument(True, "file", rows)).digest != base
    assert plan().digest != base


def test_decision_articles_are_detected_and_hidden():
    text = "QUYẾT ĐỊNH:\nĐiều 1. MOCK ban hành\nNội dung quyết định."
    assert detect_start_part(text) == 1 and detect_start_part(TEXT) == 2
    assert plan(text).stats()["searchable"] == 0


def test_text_without_structure_yields_no_chunk():
    p = plan("Một đoạn giả lập không có tiêu đề nào cả.")
    assert not p.chunks and "Không nhận ra Điều" in p.warnings[0]


def test_lines_outside_every_chunk_are_listed():
    p = plan("MOCK lời nói đầu\n" + TEXT + "\nNơi nhận:\n- MOCK nơi A")
    assert p.unplaced_lines == ["MOCK lời nói đầu", "Nơi nhận:", "- MOCK nơi A"]
    assert any("3 dòng" in w for w in p.warnings)


# ---------------- đọc nguồn ----------------

def make_pdf(*pages, image=False):
    import pymupdf
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
        if image:
            pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 8, 8))
            pix.clear_with(200)
            page.insert_image(page.rect, pixmap=pix, keep_proportion=False)
    return doc.tobytes()


def test_read_pdf_text_layer_adds_page_markers_and_table_warning():
    out = source.read_upload("a.PDF", make_pdf("Mock page one content", "Mock page two content"))
    assert "===== PAGE 2 =====\nMock page two content" in out.text and out.warnings == (source.TABLE_WARNING,)


@pytest.mark.parametrize("data", [make_pdf("", image=True), make_pdf("Mock page one content", "", image=True), make_pdf("")])
def test_scanned_or_empty_pdf_is_rejected(data):
    with pytest.raises(source.SourceError, match="OCR"):
        source.read_pdf(data)


def test_ocr_layer_over_full_page_image_is_flagged():
    out = source.read_pdf(make_pdf("Mock page one content with text", image=True))
    assert any("OCR" in w for w in out.warnings)


@pytest.mark.parametrize("name, data, message", [
    ("a.docx", b"x", "Chỉ nhận"), ("a.txt", "é".encode("latin-1"), "UTF-8"), ("a.txt", b"  \n", "không có nội dung"),
    ("a.md", b"a\x00b", "NUL"), ("a.pdf", b"MOCK", "PDF hợp lệ"), ("a.pdf", b"%PDF-1.7 hong", "file hỏng"),
])
def test_bad_uploads_are_rejected(name, data, message):
    with pytest.raises(source.SourceError, match=message) as exc:
        source.read_upload(name, data)
    assert not exc.value.too_large


@pytest.mark.parametrize("name, size", [("a.txt", source.MAX_TEXT_BYTES + 1), ("a.pdf", source.MAX_PDF_BYTES + 1)])
def test_oversized_uploads_are_flagged_too_large(name, size):
    with pytest.raises(source.SourceError) as exc:
        source.read_upload(name, b"a" * size)
    assert exc.value.too_large


def test_text_upload_strips_bom_and_normalizes_unicode():
    out = source.read_upload("a.txt", "\ufeffĐiều 1\r\nabc".encode())  # chữ "ề" dạng tổ hợp
    assert out.text == "Điều 1\nabc"

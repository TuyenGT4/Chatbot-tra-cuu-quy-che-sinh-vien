"""Đọc nội dung văn bản admin đưa lên: .txt, .md hoặc PDF có lớp chữ. Không OCR; bản scan bị từ chối."""
from __future__ import annotations

import threading
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import PurePath

from .parser import PAGE_RE, PAGENUM_RE, nfc

MB = 1024 * 1024
MAX_PDF_BYTES = 15 * MB
MAX_TEXT_BYTES = 2 * MB
MAX_PDF_PAGES = 300
MIN_PAGE_CHARS = 20          # trang có ảnh mà ít chữ hơn mức này là trang scan
FULL_PAGE_IMAGE = 0.8        # ảnh phủ từ 80% trang mà vẫn có chữ: lớp chữ có thể do OCR sinh ra

TABLE_WARNING = ("PDF không giữ cấu trúc bảng: số liệu trong bảng có thể bị xáo dòng, cột. "
                 "Hãy đối chiếu từng bảng với bản gốc trước khi bật văn bản.")
_PDF_LOCK = threading.Lock()  # MuPDF không an toàn khi nhiều luồng cùng dùng


class SourceError(ValueError):
    """Không dùng được nội dung đưa lên; thông báo hiển thị được cho admin."""

    def __init__(self, message: str, too_large: bool = False) -> None:
        super().__init__(message)
        self.too_large = too_large


@dataclass(frozen=True)
class SourceText:
    text: str                     # PDF: có dòng "===== PAGE n =====" trước mỗi trang
    warnings: tuple[str, ...] = ()


def _check_size(n_bytes: int, limit: int, label: str) -> None:
    if n_bytes > limit:
        raise SourceError(f"{label} vượt giới hạn {limit // MB} MB.", too_large=True)


def clean_text(text: str) -> str:
    """Chỉ chuẩn hóa Unicode và xuống dòng; không sửa câu chữ (RULES.md §1)."""
    if "\x00" in text:
        raise SourceError("Nội dung chứa ký tự NUL, không phải văn bản thuần.")
    _check_size(len(text.encode("utf-8", "surrogatepass")), MAX_TEXT_BYTES, "Nội dung văn bản")
    out = nfc(text.replace("\r\n", "\n").replace("\r", "\n")).strip("\n")
    if not out.strip():
        raise SourceError("Văn bản không có nội dung.")
    return out


def _page_text(page) -> tuple[str, bool]:
    """(chữ của trang, trang có ảnh phủ gần kín)."""
    area = abs(page.rect.width * page.rect.height) or 1
    covered = max((abs((b[2] - b[0]) * (b[3] - b[1])) for b in (i["bbox"] for i in page.get_image_info())), default=0)
    text = page.get_text("text").replace("\x00", "")
    if covered and len("".join(text.split())) < MIN_PAGE_CHARS:
        raise SourceError(f"Trang {page.number + 1} là ảnh scan, không có lớp chữ. Hệ thống không tự OCR: hãy dùng PDF "
                          "gốc có lớp chữ hoặc dán văn bản đã đối chiếu.")
    return text.strip(), covered / area >= FULL_PAGE_IMAGE


def read_pdf(data: bytes) -> SourceText:
    import pymupdf

    _check_size(len(data), MAX_PDF_BYTES, "File PDF")
    if not data.startswith(b"%PDF-"):
        raise SourceError("File không phải PDF hợp lệ.")
    with _PDF_LOCK:
        try:
            with pymupdf.open(stream=data, filetype="pdf") as doc:
                if doc.needs_pass:
                    raise SourceError("PDF có mật khẩu, không đọc được.")
                if doc.page_count > MAX_PDF_PAGES:
                    raise SourceError(f"PDF dài quá {MAX_PDF_PAGES} trang.", too_large=True)
                pages, size = [], 0
                for page in doc:
                    pages.append(_page_text(page))
                    size += len(pages[-1][0].encode("utf-8", "replace"))
                    _check_size(size, MAX_TEXT_BYTES, "Phần chữ của PDF")
        except SourceError:
            raise
        except Exception as exc:  # noqa: BLE001 — MuPDF ném nhiều loại lỗi khác nhau với file hỏng
            raise SourceError("Không đọc được PDF (file hỏng hoặc sai định dạng).") from exc
    if not any(text for text, _ in pages):
        raise SourceError("PDF không có lớp chữ. Hệ thống không tự OCR: hãy dùng PDF gốc có lớp chữ hoặc dán văn bản.")
    warnings = [TABLE_WARNING]
    if scanned := [str(i) for i, (_, full) in enumerate(pages, 1) if full]:
        warnings.append(f"Trang {', '.join(scanned[:20])} là ảnh kèm lớp chữ, có thể do OCR sinh ra: "
                        "cần đối chiếu câu chữ, dấu và số liệu với bản gốc.")
    text = "\n".join(f"===== PAGE {i} =====\n{t}" for i, (t, _) in enumerate(pages, 1))
    return SourceText(clean_text(text), tuple(warnings))


def read_upload(filename: str, data: bytes) -> SourceText:
    suffix = PurePath(filename or "").suffix.lower()
    if suffix == ".pdf":
        return read_pdf(data)
    if suffix not in (".txt", ".md"):
        raise SourceError("Chỉ nhận file .txt, .md hoặc .pdf có lớp chữ.")
    _check_size(len(data), MAX_TEXT_BYTES, "File văn bản")
    try:
        return SourceText(clean_text(data.decode("utf-8-sig")))
    except UnicodeDecodeError:
        raise SourceError("File văn bản phải dùng bảng mã UTF-8.") from None


@dataclass(frozen=True)
class SourceLines:
    items: Sequence[tuple]        # [(trang, dòng)] và ("PAGE", n), đầu vào của parse_document
    dropped: Sequence[str]        # số trang in ở đầu trang
    has_pages: bool


def to_lines(text: str) -> SourceLines:
    """Tách dòng cho parser. Khác chunk.py: không sửa dấu, không lọc "dòng rác", vì đây không phải bản OCR."""
    items, dropped, page, first, has_pages = [], [], 1, False, False
    for raw in text.split("\n"):
        line = raw.strip()
        if m := PAGE_RE.match(line):
            page, first, has_pages = int(m.group(1)), True, True
            items.append(("PAGE", page))
            continue
        if not line:
            continue
        if first and PAGENUM_RE.match(line):
            dropped.append(line)
        else:
            items.append((page, line))
        first = False
    return SourceLines(items, dropped, has_pages)

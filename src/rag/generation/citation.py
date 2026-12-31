"""Hậu kiểm trích dẫn: tách trích dẫn [..] và (..) trong câu trả lời, đối chiếu với citation của các chunk đã đưa vào ngữ cảnh.

Quy tắc khớp (một trích dẫn hợp lệ nếu khớp ít nhất một chunk trong ngữ cảnh):
- cùng số hiệu văn bản (so sánh sau chuẩn hóa: "1030/QĐ-ĐHĐL", "1030 / qđ - đhđl" là một);
- cùng mục cấp Điều (hoặc Phụ lục / Mẫu số / Mục / Chương / Phần mở đầu);
- Khoản: nếu cả trích dẫn lẫn chunk đều ghi Khoản thì hai tập Khoản phải giao nhau
  (chunk "Khoản 1-6" khớp trích dẫn "Khoản 2"; chunk cả Điều khớp mọi Khoản của Điều đó);
- trích dẫn có số Khoản lớn hơn MAX_KHOAN (ví dụ "Khoản 1-1000000") luôn không hợp lệ: LLM bịa ra, dù khoảng đó
  về hình thức có giao với chunk.
Ngoặc vuông không chứa số hiệu và không nhắc Điều/Khoản/Phụ lục/Mẫu (ví dụ "[KHÔNG RÕ]") bị bỏ qua.
Prompt yêu cầu ngoặc vuông nhưng LLM đôi khi viết ngoặc tròn. Ngoặc tròn chỉ là trích dẫn khi mở đầu bằng số hiệu và ngay
sau đó là Điều/Khoản/Phụ lục/...; "(nếu có)", "(mẫu 1, Phụ lục III)", "(Quyết định số ... ngày ...)" là văn xuôi, bỏ qua.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .prompt import REFUSAL_MESSAGE

EXCERPT_CHARS = 300
MAX_KHOAN = 100  # Khoản lớn nhất trong kho hiện là 17

KhoanRanges = tuple[tuple[int, int], ...]  # các khoảng [đầu, cuối], gồm cả hai đầu

# Một biểu thức chung, quét từ trái sang: ngoặc tròn nằm trong [..] thuộc về trích dẫn ngoặc vuông, không tách riêng
_BRACKET_RE = re.compile(r"\[([^\[\]\n]{2,300})\]|\(([^()\[\]\n]{2,300})\)")
_SO_HIEU_RE = re.compile(r"(\d+)\s*/\s*([^\W\d_]+)\s*-\s*([^\W\d_]+)", re.UNICODE)
_PAREN_CITATION_RE = re.compile(  # áp dụng trên chuỗi đã _norm
    _SO_HIEU_RE.pattern + r"\s*[-,:]?\s*(?:điều|khoản|phụ lục|mẫu|mục|chương|phần)\b")
_PAREN_SPLIT_RE = re.compile(r"\s*;\s*|\s*,\s*(?=" + _SO_HIEU_RE.pattern.replace("(", "(?:") + ")")
_DIEU_RE = re.compile(r"điều\s+(\d+)")
_KHOAN_RE = re.compile(r"khoản\s+(\d+(?:\s*(?:-|–|,|và)\s*\d+)*)")
_DIEM_RE = re.compile(r",?\s*điểm\s+[a-zđ](?:\s*(?:,|và)\s*[a-zđ])*\b")
_LOCATOR_HINT_RE = re.compile(r"điều|khoản|phụ lục|mẫu số|mục\s+\d|chương")


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").casefold()
    text = text.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", text).strip()


def normalize_so_hieu(text: str) -> str | None:
    m = _SO_HIEU_RE.search(unicodedata.normalize("NFC", text or ""))
    if not m:
        return None
    return f"{int(m.group(1))}/{m.group(2)}-{m.group(3)}".casefold()


def parse_khoan(text: str) -> KhoanRanges:
    """'Khoản 1-3' → ((1, 3),); 'Khoản 2, 4' → ((2, 2), (4, 4)); không có → ().

    Giữ dạng khoảng, không bung từng số: số trong câu trả lời do LLM viết nên có thể lớn tùy ý.
    """
    m = _KHOAN_RE.search(_norm(text))
    if not m:
        return ()
    out: list[tuple[int, int]] = []
    for part in re.split(r"\s*(?:,|và)\s*", m.group(1)):
        if "-" in part:
            lo, hi = (int(x) for x in re.split(r"\s*-\s*", part)[:2])
            out.append((min(lo, hi), max(lo, hi)))
        elif part.strip().isdigit():
            out.append((int(part), int(part)))
    return tuple(out)


def _overlaps(a: KhoanRanges, b: KhoanRanges) -> bool:
    return any(lo1 <= hi2 and lo2 <= hi1 for lo1, hi1 in a for lo2, hi2 in b)


def section_key(text: str) -> str:
    """Khóa mục cấp Điều: 'điều 28' hoặc nhãn khác đã chuẩn hóa ('mẫu số 5', 'chương i, mục 1')."""
    t = _norm(text)
    m = _DIEU_RE.search(t)
    if m:
        return f"điều {int(m.group(1))}"
    t = _KHOAN_RE.sub("", t)
    t = _DIEM_RE.sub("", t)
    t = re.sub(r"\b0+(\d)", r"\1", t)  # 'Mẫu số 05' ~ 'Mẫu số 5'
    return t.strip(" ,;:-")


@dataclass(frozen=True)
class CitationRef:
    raw: str
    so_hieu: str | None
    section: str
    khoan: KhoanRanges


def parse_citation(raw: str) -> CitationRef:
    text = raw.strip().strip("[]").strip()
    so_hieu = normalize_so_hieu(text)
    rest = _SO_HIEU_RE.sub("", unicodedata.normalize("NFC", text), count=1) if so_hieu else text
    rest = rest.strip(" -:,")
    return CitationRef(raw=text, so_hieu=so_hieu, section=section_key(rest), khoan=parse_khoan(rest))


def _paren_citations(content: str) -> list[str]:
    segments = (seg.strip() for seg in _PAREN_SPLIT_RE.split(content))
    return [seg for seg in segments if _PAREN_CITATION_RE.match(_norm(seg))]


def extract_citations(answer: str) -> list[str]:
    """Các trích dẫn trong câu trả lời (theo thứ tự, bỏ trùng); tách '[A; B]' thành A, B."""
    seen: dict[str, None] = {}
    for m in _BRACKET_RE.finditer(answer or ""):
        if m.group(2) is not None:
            seen.update(dict.fromkeys(_paren_citations(m.group(2))))
            continue
        for seg in re.split(r"\s*;\s*", m.group(1)):
            seg = seg.strip()
            if not seg:
                continue
            if normalize_so_hieu(seg) or _LOCATOR_HINT_RE.search(_norm(seg)):
                seen.setdefault(seg, None)
    return list(seen)


@dataclass(frozen=True)
class Source:
    chunk_id: str
    citation: str
    doc_title: str
    so_hieu: str
    page: str
    ap_dung: str
    ocr_noisy_table: bool
    excerpt: str
    text: str


@dataclass(frozen=True)
class CitationCheck:
    raw: str
    valid: bool
    exact: bool
    chunk_ids: tuple[str, ...]


@dataclass(frozen=True)
class CitationReport:
    sources: tuple[Source, ...]
    checks: tuple[CitationCheck, ...]

    @property
    def invalid(self) -> tuple[str, ...]:
        return tuple(c.raw for c in self.checks if not c.valid)

    @property
    def has_invalid(self) -> bool:
        return any(not c.valid for c in self.checks)

    @property
    def has_citations(self) -> bool:
        return bool(self.checks)

    @property
    def ocr_noisy_pages(self) -> tuple[str, ...]:
        return tuple(f"{s.so_hieu} tr. {s.page}" if s.page else s.citation.strip("[]") for s in self.sources if s.ocr_noisy_table)


def _meta(chunk: Any) -> Mapping[str, Any]:
    return getattr(chunk, "metadata", chunk)


def make_excerpt(content: str, limit: int = EXCERPT_CHARS) -> str:
    lines = (content or "").strip().splitlines()
    if lines and lines[0].startswith("["):  # bỏ dòng tiêu đề "[Số QĐ - tên văn bản] | Điều …"
        lines = lines[1:]
    flat = " ".join(" ".join(lines).split())
    return flat if len(flat) <= limit else flat[:limit].rstrip() + "…"


def _to_source(m: Mapping[str, Any]) -> Source:
    content = str(m.get("content") or m.get("text") or "")
    return Source(
        chunk_id=str(m.get("chunk_id", "")),
        citation=str(m.get("citation", "")),
        doc_title=str(m.get("doc_title") or ""),
        so_hieu=str(m.get("so_hieu") or ""),
        page=str(m.get("page") or ""),
        ap_dung=str(m.get("ap_dung") or ""),
        ocr_noisy_table=bool(m.get("ocr_noisy_table")),
        excerpt=make_excerpt(content),
        text=content,
    )


@dataclass(frozen=True)
class _ChunkKey:
    meta: Mapping[str, Any]
    exact: str
    so_hieu: str | None
    section: str
    khoan: KhoanRanges


def _chunk_key(chunk: Any) -> _ChunkKey:
    m = _meta(chunk)
    citation = str(m.get("citation", ""))
    if m.get("so_hieu") and m.get("article"):
        so_hieu = normalize_so_hieu(str(m["so_hieu"]))
        section = section_key(str(m["article"]))
        khoan = parse_khoan(str(m.get("khoan") or ""))
    else:
        ref = parse_citation(citation)
        so_hieu, section, khoan = ref.so_hieu, ref.section, ref.khoan
    return _ChunkKey(m, _norm(citation.strip("[] ")), so_hieu, section, khoan)


def _matches(ref: CitationRef, key: _ChunkKey) -> bool:
    if ref.so_hieu is None or ref.so_hieu != key.so_hieu or not ref.section:
        return False
    same_section = ref.section == key.section or key.section.endswith(", " + ref.section)
    if not same_section:
        return False
    if any(hi > MAX_KHOAN for _, hi in ref.khoan):
        return False
    return not ref.khoan or not key.khoan or _overlaps(ref.khoan, key.khoan)


def verify_citations(answer: str, chunks: Sequence[Any]) -> CitationReport:
    keys = [_chunk_key(c) for c in chunks]
    checks: list[CitationCheck] = []
    sources: dict[str, Source] = {}
    for raw in extract_citations(answer):
        ref = parse_citation(raw)
        matched = [k for k in keys if _matches(ref, k)]
        exact = any(k.exact == _norm(ref.raw) for k in matched)
        checks.append(CitationCheck(raw, bool(matched), exact, tuple(str(k.meta.get("chunk_id")) for k in matched)))
        for k in matched:
            cid = str(k.meta.get("chunk_id"))
            if cid not in sources:
                sources[cid] = _to_source(k.meta)
    return CitationReport(sources=tuple(sources.values()), checks=tuple(checks))


_REFUSAL_CORE = _norm(REFUSAL_MESSAGE).rstrip(".")


def is_refusal(answer: str, report: CitationReport | None = None) -> bool:
    """Lớp 2: LLM từ chối = câu trả lời chính là câu từ chối, hoặc có câu từ chối mà không có trích dẫn hợp lệ."""
    norm = _norm(answer).strip(" .\"'“”")
    if not norm:
        return True
    if norm == _REFUSAL_CORE:
        return True
    if _REFUSAL_CORE in norm:
        has_valid = report is not None and any(c.valid for c in report.checks)
        return not has_valid
    return False

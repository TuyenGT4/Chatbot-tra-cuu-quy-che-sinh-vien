"""Dựng bản xem trước khi nạp một văn bản: cắt chunk, kế thừa cờ an toàn từ DB, so với bản đang có. Không ghi gì.

Bản xem trước và lúc job chạy dùng chung `build_plan`, nên thứ admin đã duyệt chính là thứ được ghi; `digest` khóa
cả đầu vào, kết quả cắt chunk lẫn trạng thái của văn bản trong DB lúc xem.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any, Literal

from .parser import DIEU_RE, MAX_TOKENS, disambiguate_ids, parse_document
from .source import to_lines

StartPart = Literal["auto", "decision", "body"]
Change = Literal["added", "changed", "unchanged", "kept_manual"]
_NEARBY_CHARS = 20_000  # khoảng dò quanh chỗ khớp gần nhất khi tìm dòng bị sót
AMENDED, TEMPLATE = "bi_sua_doi", "mau_bieu"
NO_STRUCTURE = ("Không nhận ra Điều, Chương hay Phụ lục nào nên không cắt được chunk. "
                "Mỗi tiêu đề phải nằm ở đầu một dòng riêng, ví dụ \"Điều 1. ...\".")
_DECISION_RE = re.compile(r"^\s*QUYẾT\s+ĐỊNH\s*:?\s*$")
_STRUCTURED = ("Điều ", "Mục ", "Phụ lục", "Mẫu số", "Chương ")


@dataclass(frozen=True)
class DocumentMeta:
    doc_id: str
    so_hieu: str
    doc_title: str
    chu_de: str | None = None
    doi_tuong: str | None = None
    ap_dung: str | None = None
    effective_date: date | None = None
    ngay_ban_hanh: date | None = None
    nam: int | None = None
    hieu_luc: str = "con_hieu_luc"
    bi_sua_doi_boi: str | None = None
    source_file: str | None = None
    start_part: StartPart = "auto"

    def as_json(self) -> dict[str, Any]:
        return {k: v.isoformat() if isinstance(v, date) else v for k, v in vars(self).items()}

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> DocumentMeta:
        dates = {k: date.fromisoformat(data[k]) if data.get(k) else None for k in ("effective_date", "ngay_ban_hanh")}
        return cls(**{**data, **dates})


@dataclass(frozen=True)
class ExistingDocument:
    """Bản đang có trong DB. `rows` gồm cả `search_choice`: cờ tìm kiếm khi văn bản được bật."""

    is_active: bool
    managed_by: str
    rows: Sequence[Mapping[str, Any]] = ()


@dataclass(frozen=True)
class PlannedChunk:
    data: Mapping[str, Any]        # cùng các khóa với một dòng của chunks.jsonl
    change: Change
    old_text: str | None = None
    manual_override: bool = False


@dataclass(frozen=True)
class Plan:
    chunks: Sequence[PlannedChunk]
    removed: Sequence[Mapping[str, Any]]  # dòng trong DB không còn trong bản mới
    warnings: Sequence[str]
    unplaced_lines: Sequence[str]         # dòng của văn bản không nằm trong chunk nào
    start_part: int
    state_key: str                        # trạng thái của văn bản trong DB lúc cắt
    digest: str

    def counts(self) -> dict[str, int]:
        by = Counter(c.change for c in self.chunks)
        manual_removed = sum(bool(r["manual_override"]) for r in self.removed)
        return {"added": by["added"], "changed": by["changed"], "unchanged": by["unchanged"],
                "kept_manual": by["kept_manual"], "removed": len(self.removed), "manual_removed": manual_removed,
                "manual_override": sum(c.manual_override for c in self.chunks) + manual_removed}

    def stats(self) -> dict[str, Any]:
        tokens = sorted(c.data["n_tokens"] for c in self.chunks)

        def at(q: float) -> int:
            return tokens[min(len(tokens) - 1, int(q * len(tokens)))]
        return {"total": len(self.chunks), "searchable": sum(c.data["tim_kiem_mac_dinh"] for c in self.chunks),
                "over_limit": sum(t > MAX_TOKENS for t in tokens), "max_tokens": MAX_TOKENS,
                "tokens": {"min": tokens[0], "p50": at(0.5), "p95": at(0.95), "max": tokens[-1]}}


def detect_start_part(text: str) -> int:
    """1 nếu file mở đầu bằng quyết định ban hành (có dòng "QUYẾT ĐỊNH:" trước Điều đầu tiên), không thì 2."""
    for line in text.split("\n"):
        if _DECISION_RE.match(line):
            return 1
        if DIEU_RE.match(line):
            break
    return 2


def _amended_articles(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Điều mà MỌI chunk trong DB đều bị cùng một văn bản sửa đổi: cho parser ghi chú vào dòng tiêu đề như chunk.py."""
    by_article: dict[str, set] = defaultdict(set)
    for r in rows:
        by_article[r["article"]].add(r["bi_sua_doi_boi"] if r["hieu_luc"] == AMENDED else None)
    return [{"articles": [article], "by": next(iter(by))} for article, by in by_article.items()
            if article and len(by) == 1 and None not in by]


def _template_articles(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    """Phụ lục, mẫu mà mọi chunk trong DB đều là mẫu biểu: phần mới thêm của nó cũng là mẫu biểu."""
    template, other = set(), set()
    for r in rows:
        (template if r["loai_noi_dung"] == TEMPLATE else other).add(r["article"])
    return sorted(a for a in template - other if a)


def _inherit(chunk: dict[str, Any], old: Mapping[str, Any] | None, meta: DocumentMeta) -> dict[str, Any]:
    """Cờ an toàn của chunk trong DB không bị mất khi nạp bản mới (RULES.md §2)."""
    out = dict(chunk)
    if meta.hieu_luc == AMENDED:
        out |= {"hieu_luc": AMENDED, "bi_sua_doi_boi": out["bi_sua_doi_boi"] or meta.bi_sua_doi_boi}
    if old:
        if old["hieu_luc"] == AMENDED and out["hieu_luc"] != AMENDED:
            out |= {"hieu_luc": AMENDED, "bi_sua_doi_boi": old["bi_sua_doi_boi"]}
        if old["loai_noi_dung"] == TEMPLATE:
            out["loai_noi_dung"] = TEMPLATE
        if old["ocr_noisy_table"]:
            out["ocr_noisy_table"] = True
    if out["hieu_luc"] == AMENDED or out["loai_noi_dung"] == TEMPLATE:
        out["tim_kiem_mac_dinh"] = False
    return out


def _normalized(text: str) -> str:
    return " ".join(text.split()).casefold()


def _unplaced(items: Sequence[tuple], chunks: Sequence[Mapping[str, Any]]) -> list[str]:
    """Dòng nguồn không nằm trong chunk nào. Chunk giữ thứ tự nguồn nên tìm tiếp từ chỗ khớp gần nhất; tìm lại từ đầu cho
    từng dòng thì văn bản 2 MB chiếm luồng model hàng chục giây."""
    blob, pos, out = _normalized(" ".join(c["text"] for c in chunks)), 0, []
    for page, line in items:
        key = "" if page == "PAGE" else _normalized(line).strip(" .:;,'\"-–")
        if not key:
            continue
        found = blob.find(key, pos, pos + _NEARBY_CHARS)
        if found < 0:
            found = blob.find(key)
        if found < 0:
            out.append(line)
        else:
            pos = found
    return out


def _warnings(chunks: Sequence[Mapping[str, Any]], meta: DocumentMeta, has_pages: bool) -> list[str]:
    out = []
    if over := [c["chunk_id"] for c in chunks if c["n_tokens"] > MAX_TOKENS]:
        out.append(f"{len(over)} chunk vượt {MAX_TOKENS} token, phần cuối có thể bị cắt khi trả lời: {', '.join(over[:5])}")
    if vague := [c["chunk_id"] for c in chunks if not c["article"].startswith(_STRUCTURED)]:
        out.append(f"{len(vague)} chunk không gắn được với Điều, Mục, Phụ lục hay Chương nào: {', '.join(vague[:5])}")
    if not any(c["tim_kiem_mac_dinh"] for c in chunks):
        out.append("Không chunk nào vào tìm kiếm mặc định, chatbot sẽ không dùng văn bản này.")
    if not has_pages:
        out.append("Nguồn không có số trang: trích dẫn sẽ chỉ có số hiệu và Điều, Khoản.")
    if meta.hieu_luc == AMENDED:
        out.append("Văn bản khai là đã bị sửa đổi nên toàn bộ chunk không vào tìm kiếm mặc định.")
    return out


def state_key(existing: ExistingDocument | None) -> str:
    """Dấu vết những gì trong DB ảnh hưởng tới kết quả nạp. Bật/tắt văn bản không tính, vì trạng thái đó được giữ."""
    state = None if existing is None else [existing.managed_by, sorted(
        [r["chunk_id"], hashlib.sha256(r["content"].encode()).hexdigest(), r["search_choice"],
         r["updated_at"].isoformat() if r["manual_override"] else None,  # lần sửa tay admin đã thấy lúc xem trước
         r["hieu_luc"], r["bi_sua_doi_boi"], r["ocr_noisy_table"], r["loai_noi_dung"]] for r in existing.rows)]
    return hashlib.sha256(json.dumps(state, ensure_ascii=False).encode()).hexdigest()


def _digest(meta: DocumentMeta, text: str, chunks: Sequence[PlannedChunk], state: str) -> str:
    payload = json.dumps([meta.as_json(), text, [[c.change, dict(c.data)] for c in chunks], state],
                         ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def build_plan(meta: DocumentMeta, text: str, existing: ExistingDocument | None,
               count_tokens: Callable[[str], int]) -> Plan:
    lines = to_lines(text)
    start = {"decision": 1, "body": 2}.get(meta.start_part) or detect_start_part(text)
    old = {r["chunk_id"]: r for r in existing.rows} if existing else {}
    doc = {"doc_id": meta.doc_id, "so_hieu": meta.so_hieu, "tieu_de": meta.doc_title, "nam": meta.nam,
           "chu_de": meta.chu_de, "doi_tuong": meta.doi_tuong, "hieu_luc": meta.hieu_luc, "ap_dung": meta.ap_dung,
           "ngay_ban_hanh": meta.ngay_ban_hanh and meta.ngay_ban_hanh.isoformat(),
           "effective_date": meta.effective_date and meta.effective_date.isoformat()}
    parsed = parse_document(doc, list(lines.items), count_tokens, MAX_TOKENS, start_part=start,
                            man={"sua_doi_boi": {meta.doc_id: _amended_articles(list(old.values()))},
                                 "phu_luc_mau_bieu": {meta.doc_id: _template_articles(list(old.values()))}})
    chunks = [_inherit(c, old.get(c["chunk_id"]), meta) for c in disambiguate_ids(parsed.chunks)]
    if not chunks:
        return Plan((), list(old.values()), (NO_STRUCTURE,), (), start, state_key(existing), "")
    warnings = [*parsed.warnings]
    if duplicated := [cid for cid, n in Counter(c["chunk_id"] for c in chunks).items() if n > 1]:
        raise ValueError(f"Văn bản có nhiều phần trùng số nên trùng mã chunk: {', '.join(duplicated[:5])}")
    if not lines.has_pages:  # không bịa số trang khi nguồn không có
        chunks = [{**c, "page": None, "page_start": None, "page_end": None} for c in chunks]
    if old and not any(r["search_choice"] for r in old.values()):
        chunks = [{**c, "tim_kiem_mac_dinh": False} for c in chunks]
        warnings.append("Bản đang có của văn bản này không có chunk nào được tìm kiếm, nên bản mới cũng giữ như vậy.")

    planned = []
    for c in chunks:
        row = old.get(c["chunk_id"])
        if row is None:
            planned.append(PlannedChunk(c, "added"))
        elif row["manual_override"]:
            planned.append(PlannedChunk(c, "kept_manual", row["content"], True))
        else:
            same = row["content"] == c["text"]
            planned.append(PlannedChunk(c, "unchanged" if same else "changed", None if same else row["content"]))
    new_ids, state = {c["chunk_id"] for c in chunks}, state_key(existing)
    unplaced = [*lines.dropped, *_unplaced(lines.items, chunks)]
    if unplaced:
        warnings.append(f"{len(unplaced)} dòng của văn bản không nằm trong chunk nào (thường là quốc hiệu, nơi nhận, chữ "
                        "ký). Hãy xem danh sách để chắc chắn không sót nội dung.")
    return Plan(planned, [r for cid, r in old.items() if cid not in new_ids],
                [*_warnings(chunks, meta, lines.has_pages), *warnings],
                unplaced, start, state, _digest(meta, text, planned, state))

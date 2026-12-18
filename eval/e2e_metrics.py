"""Tổng hợp chỉ số đánh giá toàn trình GĐ6 từ các bản ghi checkpoint (không gọi DB/LLM, test được độc lập).

Bản ghi (một dòng JSONL mỗi câu) có các khóa: id, split, nhom, in_scope, known_gap, question, status, answer,
provider, top_score, threshold, retrieved_ids, sources[{chunk_id,...}], citations[{raw,valid,exact,chunk_ids}],
warnings, timings_ms{retrieve,ttft,llm,total}. Câu `known_gap` (q040) luôn tách khỏi số đo chính.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from eval.metrics import percentile

ANSWERED, UNVERIFIED, REFUSED_L1, REFUSED_L2, ERROR = (
    "answered", "unverified", "refused_threshold", "refused_llm", "error")
SENSITIVITY_THRESHOLDS = (0.50, 0.55, 0.57)

_CITATION_BRACKET = re.compile(r"\[[^\]]*\]")
_LIST_MARKER = re.compile(r"(?m)^\s*(?:[-*•]\s*)?\d+[.)]\s+")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_THOUSANDS = re.compile(r"^\d{1,3}(?:\.\d{3})+$")


# ---------------------------- đọc dữ liệu ----------------------------

def load_records(path: str | Path) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.is_file():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_chunk_index(path: str | Path) -> dict[str, dict[str, Any]]:
    with Path(path).open(encoding="utf-8") as fh:
        return {c["chunk_id"]: c for c in map(json.loads, (ln for ln in fh if ln.strip()))}


def fmt_pct(n: int, d: int) -> str:
    return "—" if d == 0 else f"{n}/{d} ({n / d:.1%})"


def main_records(records: Iterable[dict], want_in_scope: bool) -> list[dict]:
    """Câu đã có kết quả cuối (không lỗi), không phải known_gap, theo phạm vi."""
    return [r for r in records if r["status"] != ERROR and not r.get("known_gap") and r["in_scope"] is want_in_scope]


# ---------------------------- 1 & 2: trả lời / từ chối ----------------------------

def count_outcomes(rows: Sequence[dict]) -> dict[str, int]:
    counts = {k: 0 for k in (ANSWERED, UNVERIFIED, REFUSED_L1, REFUSED_L2)}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    counts["n"] = len(rows)
    return counts


def in_scope_by_group(records: Sequence[dict]) -> dict[str, dict[str, int]]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in main_records(records, True):
        groups[r.get("nhom") or "(không nhóm)"].append(r)
    out = {g: count_outcomes(rows) for g, rows in sorted(groups.items())}
    out["TẤT CẢ"] = count_outcomes(main_records(records, True))
    return out


def out_scope_summary(records: Sequence[dict]) -> dict[str, int]:
    c = count_outcomes(main_records(records, False))
    c["rejected"] = c[REFUSED_L1] + c[REFUSED_L2]
    return c


# ---------------------------- 3: trích dẫn & số liệu ----------------------------

def _norm_text(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", s).strip(" []").casefold().split())


def canonical_number(token: str) -> str:
    """Chuẩn hóa để so khớp: '3,50' và '3.5' như nhau; '1.000.000' → '1000000'."""
    if _THOUSANDS.match(token):
        return token.replace(".", "")
    token = token.replace(",", ".")
    if "." in token:
        token = token.rstrip("0").rstrip(".")
    return token


def extract_numbers(text: str) -> list[str]:
    """Số liệu trong câu trả lời, bỏ phần trong ngoặc trích dẫn `[...]` và số thứ tự đầu dòng."""
    text = _LIST_MARKER.sub("", _CITATION_BRACKET.sub(" ", text))
    return [canonical_number(m) for m in _NUMBER.findall(text)]


def unsupported_numbers(answer: str, context_texts: Iterable[str]) -> list[str]:
    context = {canonical_number(m) for t in context_texts for m in _NUMBER.findall(t)}
    seen: dict[str, None] = {}
    for n in extract_numbers(answer):
        if n not in context:
            seen[n] = None
    return list(seen)


# Các trường metadata mà prompt đưa cho LLM cùng nội dung chunk (xem rag.generation.prompt.format_chunk);
# số năm/ngày trong "Áp dụng: ..." hợp lệ nên không được báo là số lạ.
PROMPT_METADATA_FIELDS = ("citation", "doc_title", "so_hieu", "ap_dung", "effective_date")


def chunk_context(chunk: Mapping[str, Any]) -> str:
    parts = [str(chunk.get(f) or "") for f in PROMPT_METADATA_FIELDS]
    return "\n".join([*parts, str(chunk.get("text") or "")])


def citation_row(rec: Mapping[str, Any], item: Mapping[str, Any], chunks: Mapping[str, Mapping[str, Any]]) -> dict:
    expected_ids = set(item.get("expected_chunk_ids") or ())
    expected_cites = {_norm_text(c) for c in item.get("expected_citations") or ()}
    checks = rec.get("citations") or []
    cited = {cid for c in checks if c["valid"] for cid in c["chunk_ids"]}
    context = [chunk_context(chunks[cid]) for cid in rec.get("retrieved_ids") or () if cid in chunks]
    return {
        "id": rec["id"], "n_checks": len(checks), "n_valid": sum(bool(c["valid"]) for c in checks),
        "all_valid": bool(checks) and all(c["valid"] for c in checks),
        "has_citation": bool(checks),
        "id_hit": bool(cited & expected_ids),
        "id_recall": len(cited & expected_ids) / len(expected_ids) if expected_ids else None,
        "text_hit": any(_norm_text(c["raw"]) in expected_cites for c in checks if c["valid"]),
        "retrieved_hit": bool(set(rec.get("retrieved_ids") or ()) & expected_ids),
        "bad_numbers": unsupported_numbers(rec.get("answer", ""), context),
    }


def citation_summary(records: Sequence[dict], items: Mapping[str, dict], chunks: Mapping[str, dict]) -> dict[str, Any]:
    rows = [citation_row(r, items[r["id"]], chunks) for r in main_records(records, True)
            if r["status"] in (ANSWERED, UNVERIFIED)]
    recalls = [r["id_recall"] for r in rows if r["id_recall"] is not None]
    return {
        "rows": rows, "n_answers": len(rows),
        "n_checks": sum(r["n_checks"] for r in rows), "n_valid": sum(r["n_valid"] for r in rows),
        "answers_all_valid": sum(r["all_valid"] for r in rows),
        "answers_no_citation": sum(not r["has_citation"] for r in rows),
        "id_hit": sum(r["id_hit"] for r in rows), "text_hit": sum(r["text_hit"] for r in rows),
        "retrieved_hit": sum(r["retrieved_hit"] for r in rows),
        "mean_id_recall": sum(recalls) / len(recalls) if recalls else None,
        "answers_with_bad_numbers": sum(bool(r["bad_numbers"]) for r in rows),
    }


# ---------------------------- 4: bẫy QĐ 331 và q040 ----------------------------

def trap_leaks(records: Sequence[dict], items: Mapping[str, dict]) -> dict[str, Any]:
    n, retrieved_leaks, cited_leaks = 0, [], []
    for r in records:
        traps = set(items[r["id"]].get("trap_chunk_ids") or ())
        if not traps or r["status"] == ERROR:
            continue
        n += 1
        if traps & set(r.get("retrieved_ids") or ()):
            retrieved_leaks.append(r["id"])
        if traps & {s["chunk_id"] for s in r.get("sources") or ()}:
            cited_leaks.append(r["id"])
    return {"n": n, "retrieved": retrieved_leaks, "cited": cited_leaks}


_SEMESTER_2 = re.compile(r"(học\s*k[ỳìy]|hk)\s*(2|ii|hai)\b", re.IGNORECASE)
_YEAR_2025_2026 = re.compile(r"2025\s*[-–/]\s*2026")


def mentions_semester_2_2025_2026(answer: str) -> dict[str, bool]:
    """Kiểm tra bề mặt: câu trả lời có nêu 'học kỳ 2' và 'năm học 2025-2026' (chỉ gợi ý, cần người đọc xác nhận)."""
    text = unicodedata.normalize("NFC", answer)
    return {"hoc_ky_2": bool(_SEMESTER_2.search(text)), "nam_hoc_2025_2026": bool(_YEAR_2025_2026.search(text))}


# ---------------------------- 5: độ trễ ----------------------------

def _dist(values: Sequence[float]) -> dict[str, float | int | None]:
    return {"n": len(values), "p50": percentile(values, 50) if values else None,
            "p95": percentile(values, 95) if values else None}


def latency_summary(records: Sequence[dict], primary_provider: str) -> dict[str, dict]:
    done = [r for r in records if r["status"] != ERROR]
    primary = [r for r in done if r.get("provider") == primary_provider and r["status"] != REFUSED_L1]
    return {
        "retrieve_all": _dist([r["timings_ms"]["retrieve"] for r in done if "retrieve" in r["timings_ms"]]),
        "ttft": _dist([r["timings_ms"]["ttft"] for r in primary if "ttft" in r["timings_ms"]]),
        "total": _dist([r["timings_ms"]["total"] for r in primary if "total" in r["timings_ms"]]),
        "other_provider": {"n": sum(1 for r in done if r.get("provider") not in (None, primary_provider))},
    }


# ---------------------------- 6: độ nhạy ngưỡng ngoại tuyến ----------------------------

def outcome_at_threshold(rec: Mapping[str, Any], threshold: float) -> str | None:
    """Kết quả nếu chạy với ngưỡng `threshold`, dùng lại kết quả Lớp 2 đã lưu. None = không suy ra được
    (ngưỡng thấp hơn ngưỡng lúc chạy nên câu bị Lớp 1 chặn chưa từng được gửi LLM)."""
    top = rec.get("top_score") or 0.0
    if top < threshold:
        return REFUSED_L1
    if rec["status"] == REFUSED_L1:
        return None
    return rec["status"]


def sensitivity_table(records: Sequence[dict], thresholds: Sequence[float] = SENSITIVITY_THRESHOLDS) -> list[dict]:
    out = []
    for t in thresholds:
        row: dict[str, Any] = {"threshold": t}
        for scope, key in ((True, "in"), (False, "out")):
            outcomes = [outcome_at_threshold(r, t) for r in main_records(records, scope)]
            known = [o for o in outcomes if o is not None]
            row[key] = {"n": len(known), "unknown": len(outcomes) - len(known),
                        **{k: sum(o == k for o in known) for k in (ANSWERED, UNVERIFIED, REFUSED_L1, REFUSED_L2)}}
        out.append(row)
    return out


def coverage(records: Sequence[dict], items: Sequence[dict]) -> dict[str, tuple[int, int]]:
    done = {r["id"] for r in records if r["status"] != ERROR}
    out = {}
    for split in ("test", "dev"):
        ids = {it["id"] for it in items if it["split"] == split}
        out[split] = (len(ids & done), len(ids))
    out["all"] = (len(done & {it["id"] for it in items}), len(items))
    return out

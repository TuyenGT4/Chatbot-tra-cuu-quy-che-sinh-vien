"""Chạy thử GĐ3 thật (DB + bge-m3 + Gemini) trên một nhóm câu của golden set v1.

Mặc định: 10 câu ngoài phạm vi (q049–q058) + 5 câu tra bảng/số liệu (q001, q008, q021, q031, q037).
    PYTHONPATH=src:. uv run python -m eval.run_generation_trial [--ids q001 q050] [--pause 2]
Ghi eval/results_generation_trial.json (đủ câu trả lời để đọc lại) và docs/gd3_trial_results.md (bảng tổng hợp).
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_IDS = [f"q{n:03d}" for n in range(49, 59)] + ["q001", "q008", "q021", "q031", "q037"]
GOLDEN = Path("eval/golden_set.json")
OUT_JSON = Path("eval/results_generation_trial.json")
OUT_MD = Path("docs/gd3_trial_results.md")


def judge(item: dict, res: dict) -> str:
    """Nhận định tự động: ngoài phạm vi phải từ chối; trong phạm vi phải trả lời có trích dẫn hợp lệ."""
    status = res["status"]
    if status == "error":
        return "LỖI LLM (chưa đánh giá)"
    if not item["in_scope"]:
        return "đúng (từ chối)" if status.startswith("refused") else "SAI (không từ chối)"
    if status != "answered":
        return f"SAI ({status})"
    cites = res["citations"]
    if not cites:
        return "cần xem (không trích dẫn)"
    if any(not c["valid"] for c in cites):
        return "cần xem (có trích dẫn ngoài ngữ cảnh)"
    expected = set(item.get("expected_chunk_ids") or [])
    cited_ids = {s["chunk_id"] for s in res["sources"]}
    return "đúng (trích dẫn hợp lệ, có chunk kỳ vọng)" if expected & cited_ids else "cần xem (thiếu chunk kỳ vọng)"


def pct(values, q):
    if not values:
        return None
    s = sorted(values)
    return s[min(len(s) - 1, int(round(q * (len(s) - 1))))]


def render_md(rows: list[dict], meta: dict) -> str:
    out_scope = [r for r in rows if not r["in_scope"]]
    in_scope = [r for r in rows if r["in_scope"]]
    l1 = sum(r["status"] == "refused_threshold" for r in out_scope)
    l2 = sum(r["status"] == "refused_llm" for r in out_scope)
    ok_in = sum(r["verdict"].startswith("đúng") for r in in_scope)
    n_cites = sum(len(r["citations"]) for r in in_scope)
    n_valid = sum(c["valid"] for r in in_scope for c in r["citations"])
    errors = [r for r in rows if r["status"] == "error"]
    llm_rows = [r for r in rows if "llm" in r["timings_ms"] and r["status"] != "error"]
    ttft = [r["timings_ms"]["ttft"] for r in llm_rows if "ttft" in r["timings_ms"]]
    total = [r["timings_ms"]["total"] for r in llm_rows]
    fell_back = [r for r in llm_rows if r["provider"] and r["provider"] != meta["providers"].split(" → ")[0]]
    l1_total = [r["timings_ms"]["total"] for r in rows if r["status"] == "refused_threshold"]

    def fmt(v):
        return "—" if v is None else f"{v / 1000:.2f}"

    lines = [
        "# Chạy thử GĐ3: sinh câu trả lời, trích dẫn, từ chối 2 lớp",
        "",
        f"- Thời điểm: {meta['timestamp']}",
        f"- Model: {meta['providers']}; ngưỡng Lớp 1 SIMILARITY_THRESHOLD = {meta['threshold']:.2f}; top-k = {meta['top_k']}",
        f"- Câu hỏi: {len(rows)} câu của `eval/golden_set.json` (v1 đã duyệt): {len(out_scope)} ngoài phạm vi, "
        f"{len(in_scope)} trong phạm vi (tra bảng/số liệu)",
        "- Chế độ streaming; thời gian tính cả bước nhúng câu hỏi bge-m3 trên CPU",
        "",
        "## Tổng hợp",
        "",
        f"- Câu ngoài phạm vi bị từ chối: **{l1 + l2}/{len(out_scope)}** (Lớp 1 ngưỡng: {l1}, Lớp 2 LLM: {l2})",
        f"- Câu trong phạm vi được trả lời với trích dẫn hợp lệ và có chunk kỳ vọng: **{ok_in}/{len(in_scope)}**",
        f"- Trích dẫn hợp lệ (nằm trong ngữ cảnh) ở câu trong phạm vi: **{n_valid}/{n_cites}**",
        f"- Độ trễ có gọi LLM ({len(llm_rows)} câu): TTFT trung vị {fmt(statistics.median(ttft) if ttft else None)} s, "
        f"p90 {fmt(pct(ttft, 0.9))} s; tổng trung vị {fmt(statistics.median(total) if total else None)} s, "
        f"p90 {fmt(pct(total, 0.9))} s",
        f"- Độ trễ khi Lớp 1 chặn ({len(l1_total)} câu, không gọi LLM): trung vị "
        f"{fmt(statistics.median(l1_total) if l1_total else None)} s",
        f"- Câu phải dùng model dự phòng: {len(fell_back)}; câu lỗi LLM (hết hạn mức, chưa đánh giá): {len(errors)}",
        "",
        "## Chi tiết",
        "",
        "| ID | Phạm vi | Câu hỏi | dense max | Trạng thái | Trích dẫn (hợp lệ/tổng) | TTFT (s) | Tổng (s) | Model | Nhận định |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        t = r["timings_ms"]
        n_ok = sum(c["valid"] for c in r["citations"])
        score = f"{r['top_score']:.3f}" if r["top_score"] is not None else "—"
        lines.append(
            f"| {r['id']} | {'trong' if r['in_scope'] else 'ngoài'} | {r['question']} | {score} | {r['status']} | "
            f"{n_ok}/{len(r['citations'])} | {fmt(t.get('ttft'))} | {fmt(t.get('total'))} | {r['provider'] or '—'} | "
            f"{r['verdict']} |"
        )
    lines += ["", "Câu trả lời đầy đủ, nguồn và cảnh báo: `eval/results_generation_trial.json`.", ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Chạy thử GĐ3 trên golden set")
    ap.add_argument("--ids", nargs="*", default=DEFAULT_IDS)
    ap.add_argument("--pause", type=float, default=2.0, help="Nghỉ giữa các câu (giây) để tránh 429")
    ap.add_argument("--merge", action="store_true", help="Gộp vào kết quả cũ (thay các câu chạy lại theo id)")
    args = ap.parse_args()

    from rag.cli import build_pipeline, result_to_json
    from rag.db import close_pool

    items = {it["id"]: it for it in json.loads(GOLDEN.read_text(encoding="utf-8"))["items"]}
    missing = [i for i in args.ids if i not in items]
    if missing:
        raise SystemExit(f"Không có trong golden set: {missing}")

    pipeline = build_pipeline()
    rows = []
    try:
        for n, qid in enumerate(args.ids):
            item = items[qid]
            if n:
                time.sleep(args.pause)
            result = None
            for ev in pipeline.stream(item["question"]):
                if ev.kind == "done":
                    result = ev.result
            res = result_to_json(result)
            res.update(id=qid, in_scope=item["in_scope"], expected_chunk_ids=item.get("expected_chunk_ids") or [])
            res["verdict"] = judge(item, res)
            rows.append(res)
            print(f"{qid} {res['status']:<18} {res['verdict']}", flush=True)
    finally:
        close_pool()

    meta = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "providers": " → ".join(pipeline.llm.provider_names),
        "threshold": pipeline.threshold,
        "top_k": pipeline.retriever.top_k,
    }
    if args.merge and OUT_JSON.exists():
        new = {r["id"]: r for r in rows}
        old = json.loads(OUT_JSON.read_text(encoding="utf-8"))["results"]
        rows = [new.pop(r["id"], r) for r in old] + list(new.values())
    OUT_JSON.write_text(json.dumps({"meta": meta, "results": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_MD.write_text(render_md(rows, meta), encoding="utf-8")
    print(f"Đã ghi {OUT_JSON} và {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Đánh giá truy xuất trên eval/golden_set.json: so sánh dense / BM25 / hybrid và gợi ý ngưỡng.

Chạy: PYTHONPATH=src uv run python -m eval.run_eval [--top-k 5] [--out docs/eval/eval_retrieval.md]
"""
from __future__ import annotations

import argparse
import json
import time
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from eval.metrics import (
    choose_threshold,
    evaluate_threshold,
    hit_at_k,
    mean,
    mrr_at_k,
    ndcg_at_k,
    percentile,
    recall_at_k,
)

MODES = ("dense", "bm25", "hybrid")
KS = (1, 3, 5)


def load_golden(path: str | Path) -> list[dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    items = data["items"]
    ids = [it["id"] for it in items]
    if len(ids) != len(set(ids)):
        raise ValueError("id trong golden set bị trùng")
    for it in items:
        if it["in_scope"] and not it["expected_chunk_ids"]:
            raise ValueError(f"{it['id']}: câu trong phạm vi thiếu expected_chunk_ids")
    return items


def score_ranking(ranked: Sequence[str], relevant: Sequence[str]) -> dict[str, float]:
    row = {f"recall@{k}": recall_at_k(ranked, relevant, k) for k in KS}
    row["hit@5"] = hit_at_k(ranked, relevant, 5)
    row["mrr@5"] = mrr_at_k(ranked, relevant, 5)
    row["ndcg@5"] = ndcg_at_k(ranked, relevant, 5)
    return row


def run(retriever, items: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
    """Chạy mọi câu hỏi qua 3 chế độ; trả bản ghi thô từng (câu, chế độ)."""
    records = []
    for it in items:
        for mode in MODES:
            t0 = time.perf_counter()
            res = retriever.retrieve(it["question"], top_k=top_k, mode=mode)
            ms = (time.perf_counter() - t0) * 1000
            records.append({
                "id": it["id"], "mode": mode, "split": it["split"], "in_scope": it["in_scope"],
                "ranked": [r.chunk_id for r in res], "latency_ms": ms,
                "max_dense": max((r.dense_score for r in res), default=0.0),
            })
    return records


def summarize(records: list[dict[str, Any]], items: list[dict[str, Any]], split: str | None,
              group: str | None = None) -> dict[str, dict[str, float]]:
    """Số đo truy xuất trên câu trong phạm vi; bỏ câu `known_gap` (kiểm thử lỗ hổng metadata, không phải lỗi thuật toán)."""
    gold = {it["id"]: it for it in items}
    out = {}
    for mode in MODES:
        rows = [r for r in records if r["mode"] == mode and r["in_scope"] and (split is None or r["split"] == split)
                and not gold[r["id"]].get("known_gap") and (group is None or gold[r["id"]].get("nhom") == group)]
        scored = [score_ranking(r["ranked"], gold[r["id"]]["expected_chunk_ids"]) for r in rows]
        lat = [r["latency_ms"] for r in records if r["mode"] == mode and (split is None or r["split"] == split)]
        summary = {key: mean([s[key] for s in scored]) for key in (scored[0] if scored else {})}
        summary.update(n=len(rows), latency_p50=percentile(lat, 50), latency_p95=percentile(lat, 95))
        out[mode] = summary
    return out


def _metrics_table(summary: dict[str, dict[str, float]]) -> list[str]:
    lines = ["| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for mode in MODES:
        s = summary[mode]
        lines.append(
            f"| {mode} | {s['n']} | {s.get('recall@1', 0):.3f} | {s.get('recall@3', 0):.3f} | {s.get('recall@5', 0):.3f} "
            f"| {s.get('hit@5', 0):.3f} | {s.get('mrr@5', 0):.3f} | {s.get('ndcg@5', 0):.3f} "
            f"| {s['latency_p50']:.0f} | {s['latency_p95']:.0f} |"
        )
    return lines


def _group_table(records, items) -> list[str]:
    """Hybrid theo nhóm câu hỏi (chỉ có ở golden set v2, có trường `nhom`)."""
    groups = list(dict.fromkeys(it["nhom"] for it in items if it["in_scope"] and it.get("nhom")))
    if not groups:
        return []
    lines = ["## Hybrid theo nhóm câu hỏi", "",
             "| Nhóm | n | Recall@5 | Hit@5 | MRR@5 |", "|---|---|---|---|---|"]
    for g in groups:
        s = summarize(records, items, None, g)["hybrid"]
        lines.append(f"| {g} | {s['n']} | {s.get('recall@5', 0):.3f} | {s.get('hit@5', 0):.3f} | {s.get('mrr@5', 0):.3f} |")
    return lines + [""]


def _trap_and_gap_sections(records, items) -> list[str]:
    gold = {it["id"]: it for it in items}
    hyb = [r for r in records if r["mode"] == "hybrid"]
    lines = []
    trapped = [(r["id"], sorted(set(r["ranked"]) & set(gold[r["id"]].get("trap_chunk_ids", ()))))
               for r in hyb if gold[r["id"]].get("trap_chunk_ids")]
    if trapped:
        bad = [(i, t) for i, t in trapped if t]
        lines += ["## Chunk bẫy (QĐ 331 đã bị QĐ 543 sửa đổi) lọt vào top-5", "",
                  f"- Số câu có bẫy: {len(trapped)}; số câu để lọt chunk bẫy: {len(bad)}"
                  + ("" if not bad else " — " + "; ".join(f"{i}: {', '.join(t)}" for i, t in bad)), ""]
    gaps = [r for r in hyb if gold[r["id"]].get("known_gap")]
    if gaps:
        lines += ["## Câu kiểm thử lỗ hổng metadata (`known_gap`, KHÔNG tính vào số đo ở trên)", "",
                  "Chunk đáp án có `tim_kiem_mac_dinh = false` nên truy xuất mặc định trượt là điều dự kiến, không phải lỗi "
                  "thuật toán; các câu này dùng cho đánh giá toàn trình.", ""]
        for r in gaps:
            it = gold[r["id"]]
            hit = hit_at_k(r["ranked"], it["expected_chunk_ids"], 5)
            lines.append(f"- {r['id']} ({r['split']}): {it['question']} — Hit@5 = {hit:.0f}; "
                         f"top-5: {', '.join(r['ranked']) or '(rỗng)'}")
        lines.append("")
    return lines


def _dist(values: Sequence[float]) -> str:
    if not values:
        return "—"
    return (f"min {min(values):.3f} · p10 {percentile(values, 10):.3f} · trung vị {percentile(values, 50):.3f} "
            f"· p90 {percentile(values, 90):.3f} · max {max(values):.3f}")


def render_report(records, items, top_k: int, n_verified: int, current_threshold: float = 0.50) -> str:
    hyb = [r for r in records if r["mode"] == "hybrid"]
    def scores(split, in_scope):
        return [r["max_dense"] for r in hyb if r["split"] == split and r["in_scope"] is in_scope]
    dev_choice = choose_threshold(scores("dev", True), scores("dev", False))
    test_eval = evaluate_threshold(dev_choice.threshold, scores("test", True), scores("test", False))
    current = evaluate_threshold(current_threshold, scores("test", True), scores("test", False))
    all_in = [r["max_dense"] for r in hyb if r["in_scope"]]
    all_out = [r["max_dense"] for r in hyb if not r["in_scope"]]
    all_choice = choose_threshold(all_in, all_out)
    n_in = sum(it["in_scope"] for it in items)
    n_gap = sum(bool(it.get("known_gap")) for it in items)
    official = n_verified == len(items)
    status = (
        f"> **CHÍNH THỨC.** Golden set đã được người dùng đối chiếu văn bản gốc và duyệt {n_verified}/{len(items)} câu "
        "(`verified=true`)."
        if official else
        f"> **SƠ BỘ — chưa phải kết quả chính thức.** Mới {n_verified}/{len(items)} câu được người dùng xác nhận "
        "(`verified=true`); số liệu sẽ thay đổi sau khi đối chiếu văn bản gốc."
    )
    lines = [
        f"# Đánh giá truy xuất GĐ2 ({'CHÍNH THỨC' if official else 'SƠ BỘ'})",
        "",
        status,
        "",
        f"- Thời điểm: {datetime.now(UTC).isoformat(timespec='seconds')}",
        f"- Golden set: {len(items)} câu ({n_in} trong phạm vi, {len(items) - n_in} ngoài phạm vi), chia dev/test"
        + (f"; {n_gap} câu `known_gap` tách khỏi số đo" if n_gap else ""),
        f"- top-k = {top_k}; ứng viên mỗi nhánh = 20; RRF k = 60; pre-filter `tim_kiem_mac_dinh = TRUE`",
        "- Độ trễ đo cả bước nhúng câu hỏi bằng bge-m3 trên CPU (trừ BM25 cũng nhúng để tính bù dense_score)",
        "",
        "## Toàn bộ câu trong phạm vi", "", *_metrics_table(summarize(records, items, None)), "",
        "## Tập dev", "", *_metrics_table(summarize(records, items, "dev")), "",
        "## Tập test", "", *_metrics_table(summarize(records, items, "test")), "",
        *_group_table(records, items),
        *_trap_and_gap_sections(records, items),
        "## Phân bố dense_score cao nhất trong top-k (hybrid)", "",
        f"- Trong phạm vi: {_dist([r['max_dense'] for r in hyb if r['in_scope']])}",
        f"- Ngoài phạm vi: {_dist([r['max_dense'] for r in hyb if not r['in_scope']])}",
        "",
        "## Gợi ý ngưỡng SIMILARITY_THRESHOLD (chọn trên dev, kiểm trên test)", "",
        "| Ngưỡng | Tập | Giữ câu trong phạm vi | Chặn câu ngoài phạm vi | Balanced acc. |",
        "|---|---|---|---|---|",
        f"| {dev_choice.threshold:.2f} (gợi ý) | dev | {dev_choice.in_scope_pass:.2f} | {dev_choice.out_scope_reject:.2f} | {dev_choice.balanced_accuracy:.2f} |",
        f"| {dev_choice.threshold:.2f} (gợi ý) | test | {test_eval.in_scope_pass:.2f} | {test_eval.out_scope_reject:.2f} | {test_eval.balanced_accuracy:.2f} |",
        f"| {current_threshold:.2f} (hiện tại) | test | {current.in_scope_pass:.2f} | {current.out_scope_reject:.2f} | {current.balanced_accuracy:.2f} |",
        f"| {all_choice.threshold:.2f} (tham khảo, chọn trên toàn bộ) | dev+test | {all_choice.in_scope_pass:.2f} "
        f"| {all_choice.out_scope_reject:.2f} | {all_choice.balanced_accuracy:.2f} |",
        "",
        "## Câu trong phạm vi hybrid trượt top-5 (cần xem lại nhãn hoặc truy xuất)", "",
    ]
    gold = {it["id"]: it for it in items}
    misses = [r for r in hyb if r["in_scope"] and not gold[r["id"]].get("known_gap") and hit_at_k(r["ranked"], gold[r["id"]]["expected_chunk_ids"], 5) == 0]
    lines += [f"- {r['id']} ({r['split']}): {gold[r['id']]['question']}" for r in misses] or ["- (không có)"]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="Đánh giá truy xuất GĐ2")
    ap.add_argument("--golden", default="eval/golden_set.json")
    ap.add_argument("--top-k", type=int, default=5)
    ap.add_argument("--out", default="docs/eval/eval_retrieval.md")
    ap.add_argument("--raw", default="eval/results_retrieval.json")
    ap.add_argument("--notes", default="eval/notes_retrieval.md", help="Nhận xét viết tay, nối vào cuối báo cáo nếu có")
    args = ap.parse_args()

    from rag.config import get_settings
    from rag.db import close_pool, get_pool
    from rag.embedder import BgeM3Embedder
    from rag.retrieval.retriever import HybridRetriever

    items = load_golden(args.golden)
    s = get_settings()
    retriever = HybridRetriever(get_pool(), BgeM3Embedder(s.embedding_model, s.embedding_dim, s.embedding_batch_size))
    try:
        retriever.retrieve("khởi động", top_k=1)  # làm nóng model + chỉ mục BM25, không tính vào độ trễ
        records = run(retriever, items, args.top_k)
    finally:
        close_pool()
    Path(args.raw).write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    report = render_report(records, items, args.top_k, sum(it.get("verified", False) for it in items),
                           s.similarity_threshold)
    notes = Path(args.notes)
    if notes.exists():
        report += "\n" + notes.read_text(encoding="utf-8")
    Path(args.out).write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()

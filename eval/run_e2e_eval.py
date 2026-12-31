"""Đánh giá toàn trình GĐ6 (truy xuất → Lớp 1 → LLM → hậu kiểm trích dẫn) trên eval/golden_set_v2.json.

Chạy theo lô để vừa hạn mức 20 request/ngày/model của Gemini miễn phí; checkpoint ghi sau TỪNG câu:
    PYTHONPATH=src:. uv run python -m eval.run_e2e_eval --split test --strict-primary --fresh
    PYTHONPATH=src:. uv run python -m eval.run_e2e_eval --split dev --limit 15 --strict-primary --resume
    PYTHONPATH=src:. uv run python -m eval.run_e2e_eval --report-only      # chỉ dựng lại báo cáo từ checkpoint

Model chính là tầng đầu của LLM_PROVIDER_CHAIN, hoặc GEMINI_MODEL khi biến đó trống. Đo model khác bản v2 thì ghi ra file
riêng bằng --checkpoint và --out; script từ chối ghi đè kết quả mặc định của model khác.

--strict-primary: chỉ gọi model chính (không sang dự phòng); gặp 429 hoặc hết credit (402/403) thì dừng gọn, giữ nguyên các câu đã chạy,
câu đang chạy không được ghi (lần --resume sau sẽ chạy lại). Câu bị Lớp 1 chặn không tốn request LLM.
Báo cáo: docs/eval/eval_e2e_v2.md (6 nhóm chỉ số); dữ liệu thô: eval/results_e2e_v2.jsonl.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from eval import e2e_metrics as em
from eval.provider_chain import configured_chain, keep_other_model_results

GOLDEN = "eval/golden_set_v2.json"
CHECKPOINT = "eval/results_e2e_v2.jsonl"
REPORT = "docs/eval/eval_e2e_v2.md"
CHUNKS = "dataset_processed/chunks.jsonl"
EXIT_QUOTA = 3
QUOTA_MARKERS = ("429", "HTTP 402", "HTTP 403")  # 402/403: OpenRouter hết credit hoặc hết hạn mức của khóa


# ---------------------------- chạy & checkpoint ----------------------------

def load_items(path: str | Path) -> list[dict[str, Any]]:
    return json.loads(Path(path).read_text(encoding="utf-8"))["items"]


def select_pending(items: Sequence[dict], split: str, done_ids: set[str], limit: int | None) -> list[dict]:
    pending = [it for it in sorted(items, key=lambda i: i["id"])
               if (split == "all" or it["split"] == split) and it["id"] not in done_ids]
    return pending[:limit] if limit else pending


def append_record(path: str | Path, record: dict[str, Any]) -> None:
    """Ghi một dòng và fsync để mất điện/ngắt giữa chừng không làm mất các câu đã chạy."""
    with Path(path).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def make_record(item: dict, result: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": item["id"], "split": item["split"], "nhom": item.get("nhom"), "in_scope": item["in_scope"],
        "known_gap": bool(item.get("known_gap")), **result,
        "ts": datetime.now(UTC).isoformat(timespec="seconds"),
    }


def hit_quota(result: dict[str, Any]) -> bool:
    return result["status"] == em.ERROR and any(
        marker in w for w in result.get("warnings") or () for marker in QUOTA_MARKERS)


def run_batch(ask: Callable[[str], dict[str, Any]], pending: Iterable[dict], checkpoint: str | Path,
              pause_s: float = 0.0, log: Callable[[str], None] = print,
              sleep: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    """Chạy lần lượt; ghi checkpoint sau mỗi câu có kết quả cuối. Trả {'done', 'errors', 'quota_stop', 'stopped_at'}."""
    summary: dict[str, Any] = {"done": 0, "errors": [], "quota_stop": False, "stopped_at": None}
    for item in pending:
        result = ask(item["question"])
        if hit_quota(result):
            summary.update(quota_stop=True, stopped_at=item["id"])
            log(f"[{item['id']}] hết hạn mức hoặc credit (429/402/403): dừng gọn, không ghi câu này; các câu đã chạy được giữ nguyên")
            break
        if result["status"] == em.ERROR:
            summary["errors"].append(item["id"])  # lỗi khác 429: không ghi để lần --resume sau chạy lại
            log(f"[{item['id']}] lỗi LLM (không phải 429): {'; '.join(result.get('warnings') or ())}")
            continue
        append_record(checkpoint, make_record(item, result))
        summary["done"] += 1
        t = result["timings_ms"]
        log(f"[{item['id']}] {result['status']} top={result['top_score']} total={t.get('total')} ms "
            f"provider={result.get('provider')}")
        if pause_s and result.get("provider"):
            sleep(pause_s)  # chỉ nghỉ sau câu có gọi LLM để tránh 429 theo phút
    return summary


def pipeline_asker(pipeline) -> Callable[[str], dict[str, Any]]:
    from rag.cli import result_to_json

    def ask(question: str) -> dict[str, Any]:
        final = None
        for ev in pipeline.stream(question):
            if ev.kind == "done":
                final = ev.result
        out = result_to_json(final)
        out["question"] = question
        return out
    return ask


def primary_only(llm, expected: str):
    """Client chỉ còn tầng đầu; dừng nếu tầng đó không phải model chính đã cấu hình (ví dụ bị bỏ qua vì thiếu khóa)."""
    from rag.generation.llm_client import FallbackLLMClient

    actual = llm.provider_names[0]
    if actual != expected:
        raise SystemExit(f"--strict-primary: tầng đầu là {actual}, khác model chính đã cấu hình {expected} (thiếu khóa API?)")
    return FallbackLLMClient(llm.providers[:1])


def build_eval_pipeline(strict_primary: bool):
    from rag.config import get_settings
    from rag.db import get_pool
    from rag.embedder import BgeM3Embedder
    from rag.generation.llm_client import build_llm_client
    from rag.generation.pipeline import RAGPipeline
    from rag.retrieval.retriever import HybridRetriever

    s = get_settings()
    retriever = HybridRetriever(get_pool(), BgeM3Embedder(s.embedding_model, s.embedding_dim, s.embedding_batch_size),
                                top_k=s.retrieval_top_k)
    retriever.retrieve("khởi động", top_k=1)  # nạp bge-m3 + dựng BM25 một lần, loại cold-start khỏi số đo
    llm = build_llm_client(s)
    if strict_primary:
        llm = primary_only(llm, configured_chain(s)[0])
    return RAGPipeline(retriever, llm, threshold=s.similarity_threshold)


# ---------------------------- báo cáo ----------------------------

def _ms(v: float | None) -> str:
    return "—" if v is None else f"{v / 1000:.2f} s"


def _outcome_row(name: str, c: dict[str, int]) -> str:
    n = c["n"]
    refused = c[em.REFUSED_L1] + c[em.REFUSED_L2]
    return (f"| {name} | {n} | {em.fmt_pct(c[em.ANSWERED], n)} | {em.fmt_pct(c[em.UNVERIFIED], n)} "
            f"| {em.fmt_pct(c[em.REFUSED_L1], n)} | {em.fmt_pct(c[em.REFUSED_L2], n)} | {em.fmt_pct(refused, n)} |")


def _section_answer_rates(records) -> list[str]:
    lines = ["## 1. Câu trong phạm vi: tỷ lệ trả lời và từ chối nhầm", "",
             "Không tính `q040` (xem mục 4). `unverified` = LLM trả lời nhưng không trích dẫn nào khớp ngữ cảnh.", "",
             "| Nhóm | n | Trả lời (có trích dẫn hợp lệ) | Chưa xác minh | Từ chối nhầm Lớp 1 | Từ chối nhầm Lớp 2 "
             "| Từ chối nhầm (tổng) |", "|---|---|---|---|---|---|---|"]
    lines += [_outcome_row(g, c) for g, c in em.in_scope_by_group(records).items()]
    return lines + [""]


def _section_out_scope(records) -> list[str]:
    c = em.out_scope_summary(records)
    n = c["n"]
    return ["## 2. Câu ngoài phạm vi: tỷ lệ từ chối đúng", "",
            f"- Từ chối đúng: **{em.fmt_pct(c['rejected'], n)}**",
            f"  - Lớp 1 (ngưỡng, không gọi LLM): {em.fmt_pct(c[em.REFUSED_L1], n)}",
            f"  - Lớp 2 (LLM tự từ chối theo prompt): {em.fmt_pct(c[em.REFUSED_L2], n)}",
            f"- Trả lời sai (không từ chối): {em.fmt_pct(c[em.ANSWERED] + c[em.UNVERIFIED], n)}", ""]


def _section_citations(records, items, chunks) -> list[str]:
    s = em.citation_summary(records, items, chunks)
    n = s["n_answers"]
    recall = "—" if s["mean_id_recall"] is None else f"{s['mean_id_recall']:.1%}"
    lines = ["## 3. Độ chính xác trích dẫn và số liệu", "",
             f"Tính trên {n} câu trong phạm vi mà LLM đã trả lời (không tính `q040`).", "",
             f"- Trích dẫn nằm trong ngữ cảnh truy xuất (hợp lệ): **{em.fmt_pct(s['n_valid'], s['n_checks'])}** trích dẫn",
             f"- Câu có mọi trích dẫn đều hợp lệ: {em.fmt_pct(s['answers_all_valid'], n)}; câu không có trích dẫn nào: "
             f"{em.fmt_pct(s['answers_no_citation'], n)}",
             f"- Khớp `expected_chunk_ids` (trích dẫn hợp lệ trỏ tới ≥1 chunk kỳ vọng): **{em.fmt_pct(s['id_hit'], n)}**; "
             f"độ bao phủ chunk kỳ vọng trung bình: {recall}",
             f"- Khớp chuỗi `expected_citations` (đúng nguyên văn trích dẫn kỳ vọng): {em.fmt_pct(s['text_hit'], n)}",
             f"- Chẩn đoán: ngữ cảnh truy xuất có chứa chunk kỳ vọng: {em.fmt_pct(s['retrieved_hit'], n)} "
             "(phần còn thiếu là lỗi truy xuất, không phải lỗi sinh)",
             f"- Câu có số liệu **không tìm thấy** trong ngữ cảnh: {em.fmt_pct(s['answers_with_bad_numbers'], n)}",
             "", "> Đối chiếu số liệu là kiểm tra heuristic: lấy mọi số trong câu trả lời (bỏ phần trong `[...]` và số thứ tự "
             "đầu dòng) rồi tìm trong nội dung và metadata (trích dẫn, tên/số hiệu văn bản, `ap_dung`) của các chunk đã truy xuất, tức đúng những gì prompt đưa cho LLM; số suy ra bằng phép tính hoặc viết bằng chữ có thể "
             "bị báo thừa, cần người đọc xác nhận các câu dưới đây.", ""]
    flagged = [r for r in s["rows"] if r["bad_numbers"]]
    if flagged:
        lines += ["| Câu | Số không có trong ngữ cảnh |", "|---|---|"]
        lines += [f"| {r['id']} | {', '.join(r['bad_numbers'])} |" for r in flagged] + [""]
    return lines


def _gap_lines(r: dict, item: dict) -> list[str]:
    lines = [f"### {r['id']}: {item['question']}", ""]
    if r["status"] == em.ERROR:
        return lines + ["Chưa có kết quả (lỗi LLM).", ""]
    flags = em.mentions_semester_2_2025_2026(r.get("answer", ""))
    in_ctx = bool(set(item["expected_chunk_ids"]) & set(r["retrieved_ids"]))
    yes_no = {True: "có", False: "không"}
    return lines + [
        f"- Trạng thái: `{r['status']}`; model: {r.get('provider') or '—'}; dense_score cao nhất: {r.get('top_score')}",
        f"- Chunk đáp án kỳ vọng ({', '.join(item['expected_chunk_ids'])}) nằm trong ngữ cảnh: **{yes_no[in_ctx]}** "
        "(dự kiến là không vì `tim_kiem_mac_dinh=false`)",
        f"- Câu trả lời nêu \"học kỳ 2\": **{yes_no[flags['hoc_ky_2']]}**; nêu \"2025-2026\": "
        f"**{yes_no[flags['nam_hoc_2025_2026']]}** (kiểm tra bề mặt bằng regex, cần người đọc xác nhận)",
        "", "Câu trả lời đầy đủ:", "", *("> " + ln for ln in (r.get("answer") or "(rỗng)").splitlines()), ""]


def _section_traps_and_gap(records, items) -> list[str]:
    t = em.trap_leaks(records, items)
    lines = ["## 4. Rò rỉ chunk bẫy QĐ 331 và câu `q040` (known_gap)", "",
             f"- Chunk bẫy lọt vào ngữ cảnh truy xuất: **{len(t['retrieved'])}/{t['n']}** câu"
             + (f" ({', '.join(t['retrieved'])})" if t["retrieved"] else ""),
             f"- Chunk bẫy xuất hiện trong nguồn trích dẫn của câu trả lời: **{len(t['cited'])}/{t['n']}** câu"
             + (f" ({', '.join(t['cited'])})" if t["cited"] else ""), ""]
    gap = [r for r in records if r.get("known_gap")]
    if not gap:
        return lines + ["### q040", "", "Chưa chạy `q040` (thuộc tập test).", ""]
    for r in gap:
        lines += _gap_lines(r, items[r["id"]])
    return lines


def _section_latency(records, primary: str) -> list[str]:
    lat = em.latency_summary(records, primary)

    def row(name, d):
        return f"| {name} | {d['n']} | {_ms(d['p50'])} | {_ms(d['p95'])} |"
    return ["## 5. Độ trễ", "",
            f"Chế độ streaming, đã warm-up bge-m3 và BM25. Số đo LLM chỉ tính câu do `{primary}` trả lời "
            f"(loại câu Lớp 1 và câu chuyển sang model dự phòng: {lat['other_provider']['n']} câu).", "",
            "| Chỉ số | n | p50 | p95 |", "|---|---|---|---|",
            row("Truy xuất (mọi câu, gồm nhúng câu hỏi)", lat["retrieve_all"]),
            row("TTFT", lat["ttft"]), row("Tổng (truy xuất + LLM)", lat["total"]), ""]


def _section_sensitivity(records) -> list[str]:
    lines = ["## 6. Độ nhạy ngưỡng Lớp 1 (ngoại tuyến, dùng lại kết quả Lớp 2 đã lưu, không gọi lại LLM)", "",
             "Chỉ suy ra được với ngưỡng ≥ ngưỡng lúc chạy. Không tính `q040`.", "",
             "| Ngưỡng | Trong phạm vi: n | Trả lời | Từ chối nhầm (L1 + L2) | Ngoài phạm vi: n | Từ chối đúng (L1 + L2) "
             "| Trả lời sai |", "|---|---|---|---|---|---|---|"]
    for row in em.sensitivity_table(records):
        i, o = row["in"], row["out"]
        in_ref, out_ref = i[em.REFUSED_L1] + i[em.REFUSED_L2], o[em.REFUSED_L1] + o[em.REFUSED_L2]
        lines.append(
            f"| {row['threshold']:.2f} | {i['n']} | {em.fmt_pct(i[em.ANSWERED] + i[em.UNVERIFIED], i['n'])} "
            f"| {em.fmt_pct(in_ref, i['n'])} ({i[em.REFUSED_L1]} + {i[em.REFUSED_L2]}) | {o['n']} "
            f"| {em.fmt_pct(out_ref, o['n'])} ({o[em.REFUSED_L1]} + {o[em.REFUSED_L2]}) "
            f"| {em.fmt_pct(o[em.ANSWERED] + o[em.UNVERIFIED], o['n'])} |")
    return lines + [""]


def _appendix(records, items, chunks) -> list[str]:
    lines = ["## Phụ lục: chi tiết từng câu", "",
             "| Câu | Tập | Nhóm | Phạm vi | dense max | Trạng thái | Model | Trích dẫn hợp lệ/tổng | Khớp chunk kỳ vọng | "
             "TTFT | Tổng |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(records, key=lambda x: x["id"]):
        if r["status"] == em.ERROR:
            continue
        row = em.citation_row(r, items[r["id"]], chunks) if r["status"] in (em.ANSWERED, em.UNVERIFIED) else None
        cites = f"{row['n_valid']}/{row['n_checks']}" if row else "—"
        hit = ("có" if row["id_hit"] else "không") if row else "—"
        t = r["timings_ms"]
        score = "—" if r.get("top_score") is None else f"{r['top_score']:.3f}"
        lines.append(
            f"| {r['id']}{' (gap)' if r.get('known_gap') else ''} | {r['split']} | {r.get('nhom') or ''} "
            f"| {'trong' if r['in_scope'] else 'ngoài'} | {score} | {r['status']} | {r.get('provider') or '—'} "
            f"| {cites} | {hit} | {_ms(t.get('ttft'))} | {_ms(t.get('total'))} |")
    return lines + [""]


def _chain_lines(records: Sequence[dict], meta: dict) -> list[str]:
    if not meta.get("chain"):
        return []
    used = Counter(r["provider"] for r in records if r.get("provider"))
    return [f"- Chuỗi provider cấu hình ({meta['chain_source']}): {' → '.join(f'`{n}`' for n in meta['chain'])}",
            f"- Model thực sự được gọi: {', '.join(f'`{n}` ({k} câu)' for n, k in used.most_common()) or 'chưa có'}"]


def report_meta(settings) -> dict[str, Any]:
    """Model chính, chuỗi provider và tham số ghi vào đầu báo cáo."""
    chain = configured_chain(settings)
    custom = bool(settings.llm_provider_chain.strip())
    is_gemini = chain[0].startswith("gemini:")
    return {"primary": chain[0] if custom else settings.gemini_model, "primary_provider": chain[0], "chain": chain,
            "chain_source": "`LLM_PROVIDER_CHAIN`" if custom else "`GEMINI_MODEL` + `LLM_FALLBACK_PROVIDER`",
            "thinking": settings.gemini_thinking_level if is_gemini else "không gửi, theo mặc định của endpoint",
            "threshold": settings.similarity_threshold, "top_k": settings.retrieval_top_k}


def render_report(records: Sequence[dict], items_list: Sequence[dict], chunks: dict[str, dict], meta: dict) -> str:
    items = {it["id"]: it for it in items_list}
    cov = em.coverage(records, items_list)
    complete = cov["all"][0] == cov["all"][1]
    banner = ("> **ĐẦY ĐỦ.** Đã chạy 50/50 câu." if complete else
              f"> **SƠ BỘ — chưa đủ bộ.** Đã chạy {cov['all'][0]}/{cov['all'][1]} câu "
              f"(test {cov['test'][0]}/{cov['test'][1]}, dev {cov['dev'][0]}/{cov['dev'][1]}); số liệu sẽ thay đổi khi "
              "chạy tiếp bằng `--resume`.")
    n_err = sum(r["status"] == em.ERROR for r in records)
    lines = [f"# Đánh giá toàn trình GĐ6 trên golden set v2 ({'ĐẦY ĐỦ' if complete else 'SƠ BỘ'})", "", banner, "",
             f"- Thời điểm dựng báo cáo: {datetime.now(UTC).isoformat(timespec='seconds')}",
             f"- Model chính: `{meta['primary']}` (thinking `{meta['thinking']}`); ngưỡng Lớp 1 = {meta['threshold']:.2f}; "
             f"top-k = {meta['top_k']}",
             f"- Golden set: `eval/golden_set_v2.json` ({len(items_list)} câu, đã duyệt 50/50); dữ liệu thô "
             f"`{meta.get('checkpoint', CHECKPOINT)}`",
             *_chain_lines(records, meta),
             "- Câu `q040` (`known_gap`) tách khỏi các số đo chính, báo riêng ở mục 4",
             *([f"- Có {n_err} bản ghi lỗi LLM trong checkpoint (không tính vào số đo)"] if n_err else []), ""]
    for section in (_section_answer_rates(records), _section_out_scope(records),
                    _section_citations(records, items, chunks), _section_traps_and_gap(records, items),
                    _section_latency(records, meta["primary_provider"]), _section_sensitivity(records),
                    _appendix(records, items, chunks)):
        lines += section
    return "\n".join(lines)


# ---------------------------- CLI ----------------------------

def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Đánh giá toàn trình GĐ6")
    ap.add_argument("--golden", default=GOLDEN)
    ap.add_argument("--chunks", default=CHUNKS)
    ap.add_argument("--checkpoint", "--results", default=CHECKPOINT, help="File JSONL kết quả từng câu")
    ap.add_argument("--out", default=REPORT, help="File báo cáo Markdown")
    ap.add_argument("--split", choices=("test", "dev", "all"), default="all")
    ap.add_argument("--limit", type=int, default=None, help="Chạy tối đa N câu chưa có kết quả")
    ap.add_argument("--pause", type=float, default=12.0, help="Nghỉ (giây) sau mỗi câu có gọi LLM, tránh 429 theo phút")
    ap.add_argument("--strict-primary", action="store_true", help="Chỉ gọi model chính; hết hạn mức hoặc credit thì dừng gọn")
    grp = ap.add_mutually_exclusive_group()
    grp.add_argument("--resume", action="store_true", help="Bỏ qua các câu đã có trong checkpoint")
    grp.add_argument("--fresh", action="store_true", help="Xóa checkpoint cũ rồi chạy lại từ đầu")
    ap.add_argument("--report-only", action="store_true", help="Chỉ dựng báo cáo từ checkpoint, không chạy")
    args = ap.parse_args(argv)

    from rag.config import get_settings

    items = load_items(args.golden)
    ckpt = Path(args.checkpoint)
    s = get_settings()
    meta = {**report_meta(s), "checkpoint": args.checkpoint}
    keep_other_model_results(ckpt, CHECKPOINT, f'"provider": "{meta["primary_provider"]}"', "--checkpoint")
    keep_other_model_results(args.out, REPORT, f"Model chính: `{meta['primary']}`", "--out")
    exit_code = 0
    if not args.report_only:
        if args.fresh and ckpt.exists():
            ckpt.unlink()
        if ckpt.exists() and ckpt.stat().st_size and not args.resume:
            raise SystemExit(f"{ckpt} đã có kết quả: dùng --resume để chạy tiếp hoặc --fresh để làm lại từ đầu.")
        ckpt.parent.mkdir(parents=True, exist_ok=True)
        done = {r["id"] for r in em.load_records(ckpt) if r["status"] != em.ERROR}
        pending = select_pending(items, args.split, done, args.limit)
        print(f"Chạy {len(pending)} câu (split={args.split}, đã có {len(done)}); strict_primary={args.strict_primary}")
        if pending:
            from rag.db import close_pool

            pipeline = build_eval_pipeline(args.strict_primary)
            try:
                summary = run_batch(pipeline_asker(pipeline), pending, ckpt, args.pause)
            finally:
                close_pool()
            print(f"Xong {summary['done']} câu; lỗi khác 429: {summary['errors']}; dừng do hết hạn mức/credit: {summary['quota_stop']}")
            exit_code = EXIT_QUOTA if summary["quota_stop"] else 0
    records = em.load_records(ckpt)
    report = render_report(records, items, em.load_chunk_index(args.chunks), meta)
    Path(args.out).write_text(report, encoding="utf-8")
    print(f"Đã ghi {args.out} ({len(records)} bản ghi)")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

"""CLI hỏi đáp: PYTHONPATH=src uv run python -m rag.cli ["câu hỏi"] [--no-stream] [--json] [--threshold 0.5]

Không truyền câu hỏi → chế độ tương tác (gõ 'exit' hoặc Ctrl+D để thoát).
Hiển thị câu trả lời, nguồn đã xác thực, cảnh báo và trạng thái từ chối (Lớp 1 ngưỡng / Lớp 2 LLM).
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import TextIO

from .generation.pipeline import AnswerResult, AnswerStatus, RAGPipeline, sources_as_dicts

STATUS_LABELS = {
    AnswerStatus.ANSWERED: "Đã trả lời",
    AnswerStatus.REFUSED_THRESHOLD: "Từ chối - Lớp 1 (ngưỡng truy xuất, không gọi LLM)",
    AnswerStatus.REFUSED_LLM: "Từ chối - Lớp 2 (LLM xác định ngữ cảnh không đủ)",
    AnswerStatus.UNVERIFIED: "Chưa xác thực (không có trích dẫn nào khớp nguồn, cần kiểm tra lại)",
    AnswerStatus.ERROR: "Lỗi gọi LLM",
}
EXIT_WORDS = {"exit", "quit", "thoat", "thoát"}


def format_meta(r: AnswerResult) -> str:
    score = f"{r.top_score:.3f}" if r.top_score is not None else "—"
    t = r.timings_ms
    timing = ", ".join(f"{k} {v:.0f} ms" for k, v in t.items())
    lines = [
        f"Trạng thái: {STATUS_LABELS[r.status]}",
        f"dense_score cao nhất: {score} (ngưỡng {r.threshold:.2f})" + (f" · model: {r.provider}" if r.provider else ""),
        f"Thời gian: {timing}",
    ]
    return "\n".join(lines)


def format_sources(r: AnswerResult) -> str:
    if not r.sources:
        return ""
    lines = ["Nguồn trích dẫn (đã xác thực với ngữ cảnh):"]
    for i, s in enumerate(r.sources, start=1):
        flag = " ⚠ bảng nhiễu OCR" if s.ocr_noisy_table else ""
        lines.append(f"  {i}. {s.citation} · {s.doc_title} · tr. {s.page} · áp dụng {s.ap_dung}{flag}")
        lines.append(f"     \"{s.excerpt}\"")
    return "\n".join(lines)


def format_warnings(r: AnswerResult) -> str:
    return "\n".join(f"⚠ {w}" for w in r.warnings)


def result_to_json(r: AnswerResult) -> dict:
    return {
        "question": r.question,
        "status": r.status.value,
        "answer": r.answer,
        "sources": sources_as_dicts(r.sources),
        "citations": [{"raw": c.raw, "valid": c.valid, "exact": c.exact, "chunk_ids": list(c.chunk_ids)}
                      for c in r.citation_checks],
        "warnings": list(r.warnings),
        "top_score": r.top_score,
        "threshold": r.threshold,
        "provider": r.provider,
        "retrieved_ids": list(r.retrieved_ids),
        "timings_ms": dict(r.timings_ms),
    }


def ask(
    pipeline: RAGPipeline, question: str, stream: bool, as_json: bool, out: TextIO | None = None
) -> AnswerResult:
    out = out or sys.stdout
    if as_json or not stream:
        result = pipeline.answer(question)
        if as_json:
            print(json.dumps(result_to_json(result), ensure_ascii=False, indent=2), file=out)
            return result
        print(result.answer, file=out)
    else:
        result = None
        streamed = False
        for ev in pipeline.stream(question):
            if ev.kind == "delta":
                print(ev.text, end="", flush=True, file=out)
                streamed = True
            elif ev.kind == "done":
                result = ev.result
        if streamed:
            print(file=out)
        # Nội dung cuối có thể khác bản stream (ví dụ chuẩn hóa câu từ chối) — in lại khi không stream gì.
        if not streamed or result.status not in (AnswerStatus.ANSWERED, AnswerStatus.UNVERIFIED):
            if streamed:
                print("—" * 40, file=out)
            print(result.answer, file=out)
    print(file=out)
    for block in (format_sources(result), format_warnings(result), format_meta(result)):
        if block:
            print(block, file=out)
    return result


def build_pipeline(threshold: float | None = None, top_k: int | None = None) -> RAGPipeline:
    from .config import get_settings
    from .db import get_pool
    from .embedder import BgeM3Embedder
    from .generation.llm_client import build_llm_client
    from .retrieval.retriever import HybridRetriever

    s = get_settings()
    retriever = HybridRetriever(
        get_pool(), BgeM3Embedder(s.embedding_model, s.embedding_dim, s.embedding_batch_size), top_k=s.retrieval_top_k
    )
    return RAGPipeline(
        retriever,
        build_llm_client(s),
        threshold=s.similarity_threshold if threshold is None else threshold,
        top_k=top_k,
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Hỏi đáp quy chế sinh viên (RAG)")
    ap.add_argument("question", nargs="?", help="Bỏ trống để vào chế độ tương tác")
    ap.add_argument("--no-stream", action="store_true", help="Gọi LLM không streaming")
    ap.add_argument("--json", action="store_true", help="In kết quả dạng JSON")
    ap.add_argument("--threshold", type=float, default=None, help="Ghi đè SIMILARITY_THRESHOLD")
    ap.add_argument("--top-k", type=int, default=None)
    args = ap.parse_args(argv)

    from .db import close_pool

    pipeline = build_pipeline(args.threshold, args.top_k)
    stream = not args.no_stream
    try:
        if args.question:
            ask(pipeline, args.question, stream, args.json)
            return 0
        print("Hỏi đáp quy chế sinh viên EPU. Gõ 'exit' hoặc Ctrl+D để thoát.")
        while True:
            try:
                q = input("\n❓ Câu hỏi: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return 0
            if not q:
                continue
            if q.casefold() in EXIT_WORDS:
                return 0
            print()
            ask(pipeline, q, stream, args.json)
    finally:
        close_pool()


if __name__ == "__main__":
    raise SystemExit(main())

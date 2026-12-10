"""Spike đo độ trễ Gemini: TTFT (time-to-first-token) và tổng thời gian sinh (streaming).

Prompt ≈ 1.500 token đầu vào = vài chunk thật (tim_kiem_mac_dinh=true) + 1 câu hỏi.
Mỗi model chạy N lần (mặc định 3), báo trung vị/min/max. Lỗi 429/404 được ghi nhận, không thử lại.

Chạy:
    PYTHONPATH=src uv run python scripts/spike_gemini.py                  # tự tìm model Flash
    PYTHONPATH=src uv run python scripts/spike_gemini.py --models gemini-2.5-flash gemini-2.5-flash-lite
Khóa lấy từ GEMINI_API_KEY trong .env (qua rag.config); KHÔNG in khóa ra log.
Đây là prompt đo hiệu năng, không phải system prompt của chatbot (sẽ nằm ở prompts/ — RULES.md §3).
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

TARGET_INPUT_TOKENS = 1500
DEFAULT_RUNS = 3
DEFAULT_CHUNKS = "dataset_processed/chunks.jsonl"
DEFAULT_OUT = "docs/spike_gemini_results.md"
QUESTION = "Sinh viên cần đáp ứng những điều kiện nào theo các điều khoản trên? Trả lời ngắn gọn, có trích dẫn."
INSTRUCTION = (
    "Chỉ trả lời dựa trên ngữ cảnh dưới đây. Nếu ngữ cảnh không đủ, trả lời: "
    "\"Tôi không tìm thấy thông tin này trong các văn bản quy chế hiện có\". "
    "Mọi khẳng định phải kèm trích dẫn [Số QĐ - Điều/Khoản]."
)


@dataclass(frozen=True)
class RunResult:
    ttft_s: float | None
    total_s: float
    n_chars: int
    text: str = ""


@dataclass
class ModelReport:
    model: str
    runs: list[RunResult] = field(default_factory=list)
    error: str | None = None
    input_tokens: int | None = None


def select_chunks(chunks: list[dict], target_tokens: int = TARGET_INPUT_TOKENS) -> list[dict]:
    """Lấy lần lượt chunk tìm-kiếm-mặc-định, không nhiễu bảng, tới khi đạt ~target_tokens."""
    picked: list[dict] = []
    total = 0
    for c in chunks:
        if not c.get("tim_kiem_mac_dinh") or c.get("ocr_noisy_table"):
            continue
        picked.append(c)
        total += int(c.get("n_tokens") or 0)
        if total >= target_tokens:
            break
    return picked


def build_prompt(chunks: list[dict], question: str = QUESTION) -> str:
    context = "\n\n".join(f"[{c['citation']}]\n{c['text']}" for c in chunks)
    return f"{INSTRUCTION}\n\n### Ngữ cảnh\n{context}\n\n### Câu hỏi\n{question}"


def summarize(values: list[float]) -> tuple[float, float, float] | None:
    """(trung vị, min, max) hoặc None nếu rỗng."""
    if not values:
        return None
    return statistics.median(values), min(values), max(values)


def _fmt(stat: tuple[float, float, float] | None) -> str:
    if stat is None:
        return "—"
    med, lo, hi = stat
    return f"{med:.2f} ({lo:.2f}–{hi:.2f})"


def render_markdown(reports: list[ModelReport], meta: dict) -> str:
    lines = [
        "# Spike Gemini: TTFT và tổng thời gian sinh",
        "",
        f"- Thời điểm: {meta['timestamp']}",
        f"- Prompt: {meta['n_chunks']} chunk thật + 1 câu hỏi; ≈{meta['approx_tokens']} token (ước lượng)",
        f"- Số lần chạy mỗi model: {meta['runs']}; streaming `generate_content_stream`",
        f"- thinking_level: {meta.get('thinking_level', 'mặc định')}",
        "- Số liệu: giây, dạng `trung vị (min–max)`",
        "",
        "| Model | Token vào (API) | TTFT (s) | Tổng (s) | Ký tự ra (TB) | Ghi chú |",
        "|---|---|---|---|---|---|",
    ]
    for r in reports:
        ttft = summarize([x.ttft_s for x in r.runs if x.ttft_s is not None])
        total = summarize([x.total_s for x in r.runs])
        avg_chars = int(statistics.mean(x.n_chars for x in r.runs)) if r.runs else "—"
        note = r.error or ""
        lines.append(
            f"| `{r.model}` | {r.input_tokens or '—'} | {_fmt(ttft)} | {_fmt(total)} | {avg_chars} | {note} |"
        )
    return "\n".join(lines) + "\n"


# ------------------------------ phần gọi API ------------------------------

def list_flash_models(client) -> list[str]:
    names = []
    for m in client.models.list():
        actions = getattr(m, "supported_actions", None) or []
        name = m.name.removeprefix("models/")
        if "flash" in name and "generateContent" in actions and "image" not in name and "tts" not in name:
            names.append(name)
    return sorted(names)


def _short_error(exc: Exception) -> str:
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    return f"{type(exc).__name__} {code or ''}".strip()


def time_one_run(client, model: str, prompt: str, config=None) -> RunResult:
    start = time.perf_counter()
    ttft = None
    parts: list[str] = []
    for chunk in client.models.generate_content_stream(model=model, contents=prompt, config=config):
        text = chunk.text or ""
        if text and ttft is None:
            ttft = time.perf_counter() - start
        parts.append(text)
    full = "".join(parts)
    return RunResult(ttft_s=ttft, total_s=time.perf_counter() - start, n_chars=len(full), text=full)


def bench_model(client, model: str, prompt: str, runs: int, config=None) -> ModelReport:
    report = ModelReport(model=model)
    try:
        report.input_tokens = client.models.count_tokens(model=model, contents=prompt).total_tokens
    except Exception as exc:  # noqa: BLE001 — ghi nhận và bỏ qua model, không thử lại
        report.error = f"count_tokens lỗi: {_short_error(exc)}"
        return report
    for i in range(runs):
        try:
            res = time_one_run(client, model, prompt, config)
        except Exception as exc:  # noqa: BLE001
            report.error = f"lần {i + 1} lỗi: {_short_error(exc)}"
            break
        report.runs.append(res)
        print(f"  {model} lần {i + 1}: TTFT={res.ttft_s}s tổng={res.total_s:.2f}s", flush=True)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Đo TTFT Gemini")
    ap.add_argument("--models", nargs="*", help="Danh sách model; bỏ trống = tự liệt kê model Flash")
    ap.add_argument("--runs", type=int, default=DEFAULT_RUNS)
    ap.add_argument("--chunks", default=DEFAULT_CHUNKS)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--thinking-level", choices=["minimal", "low", "medium", "high"],
                    help="Đặt ThinkingConfig.thinking_level (model Gemini 3+); bỏ trống = mặc định của model")
    ap.add_argument("--samples", help="Ghi câu trả lời lần chạy đầu của mỗi model ra file này (kiểm tra chất lượng)")
    args = ap.parse_args()

    from google import genai

    from rag.config import get_settings

    settings = get_settings()
    if not settings.gemini_api_key:
        print("Thiếu GEMINI_API_KEY trong .env — không thể chạy spike.", file=sys.stderr)
        return 2

    chunks = [json.loads(line) for line in Path(args.chunks).read_text(encoding="utf-8").splitlines() if line.strip()]
    picked = select_chunks(chunks)
    prompt = build_prompt(picked)
    client = genai.Client(api_key=settings.gemini_api_key)
    config = None
    if args.thinking_level:
        from google.genai import types

        config = types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_level=args.thinking_level.upper())
        )

    models = args.models or list_flash_models(client)
    if settings.gemini_model not in models:
        models.insert(0, settings.gemini_model)
    print(f"Model sẽ đo: {', '.join(models)}")

    reports = [bench_model(client, m, prompt, args.runs, config) for m in models]
    meta = {
        "thinking_level": args.thinking_level or "mặc định",
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_chunks": len(picked),
        "approx_tokens": sum(int(c.get("n_tokens") or 0) for c in picked),
        "runs": args.runs,
    }
    md = render_markdown(reports, meta)
    print(md)
    Path(args.out).write_text(md, encoding="utf-8")
    print(f"Đã ghi {args.out}")
    if args.samples:
        body = "\n\n".join(f"## {r.model}\n\n{r.runs[0].text if r.runs else '(không có: ' + str(r.error) + ')'}"
                           for r in reports)
        Path(args.samples).write_text(body + "\n", encoding="utf-8")
        print(f"Đã ghi câu trả lời mẫu {args.samples}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

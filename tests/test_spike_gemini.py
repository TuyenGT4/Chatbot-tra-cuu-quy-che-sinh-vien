"""Test phần thuần của scripts/spike_gemini.py bằng client giả (không gọi API thật).

Chỉ dùng chunk giả lập [MOCK] (RULES.md §1).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import spike_gemini as sg  # noqa: E402


def mock_chunk(i, tokens=400, default=True, noisy=False):
    return {
        "citation": f"[MOCK_DOC_01] Điều {i}",
        "text": f"[MOCK_DOC_01] Điều {i}: Nội dung giả lập",
        "n_tokens": tokens,
        "tim_kiem_mac_dinh": default,
        "ocr_noisy_table": noisy,
    }


def test_select_chunks_skips_non_default_and_noisy_and_stops_at_target():
    chunks = [mock_chunk(1, default=False), mock_chunk(2, noisy=True)] + [mock_chunk(i) for i in range(3, 10)]
    picked = sg.select_chunks(chunks, target_tokens=1000)
    assert [c["citation"] for c in picked] == ["[MOCK_DOC_01] Điều 3", "[MOCK_DOC_01] Điều 4", "[MOCK_DOC_01] Điều 5"]


def test_build_prompt_contains_citation_context_and_question():
    prompt = sg.build_prompt([mock_chunk(1)], question="[MOCK] câu hỏi?")
    assert "[[MOCK_DOC_01] Điều 1]" in prompt
    assert prompt.rstrip().endswith("[MOCK] câu hỏi?")
    assert "Tôi không tìm thấy thông tin này" in prompt


def test_summarize_returns_median_min_max_or_none():
    assert sg.summarize([3.0, 1.0, 2.0]) == (2.0, 1.0, 3.0)
    assert sg.summarize([]) is None


class _Chunk:
    def __init__(self, text):
        self.text = text


class _Models:
    def __init__(self, fail_stream=False):
        self.fail_stream = fail_stream

    def count_tokens(self, model, contents):
        return type("R", (), {"total_tokens": 1500})()

    def generate_content_stream(self, model, contents, config=None):
        if self.fail_stream:
            raise RuntimeError("429 quota")
        return iter([_Chunk(""), _Chunk("ab"), _Chunk("cd")])


class _Client:
    def __init__(self, **kw):
        self.models = _Models(**kw)


def test_bench_model_records_runs_and_ttft():
    report = sg.bench_model(_Client(), "mock-model", "p", runs=3)
    assert report.error is None
    assert report.input_tokens == 1500
    assert len(report.runs) == 3
    assert all(r.ttft_s is not None and r.n_chars == 4 for r in report.runs)


def test_bench_model_stops_on_error_without_retry():
    report = sg.bench_model(_Client(fail_stream=True), "mock-model", "p", runs=3)
    assert report.runs == []
    assert report.error.startswith("lần 1 lỗi")


def test_render_markdown_has_row_per_model_and_error_note():
    ok = sg.ModelReport("m-ok", runs=[sg.RunResult(0.5, 2.0, 100)], input_tokens=1500)
    bad = sg.ModelReport("m-bad", error="count_tokens lỗi: ClientError 404")
    md = sg.render_markdown([ok, bad], {"timestamp": "2026-01-01T00:00:00+00:00", "n_chunks": 4,
                                        "approx_tokens": 1500, "runs": 3})
    assert "| `m-ok` | 1500 | 0.50 (0.50–0.50) | 2.00 (2.00–2.00) | 100 |" in md
    assert "| `m-bad` |" in md and "404" in md

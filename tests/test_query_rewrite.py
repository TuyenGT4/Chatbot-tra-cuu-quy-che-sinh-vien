"""Unit test generation/query_rewrite.py (LLM giả). Chỉ dùng văn bản [MOCK] (RULES.md §1)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))

from generation_fakes import FakeProvider  # noqa: E402

from rag.generation import query_rewrite as qr  # noqa: E402
from rag.generation.llm_client import FallbackLLMClient, LLMError, RetryableLLMError  # noqa: E402

HISTORY = [qr.Turn("[MOCK] hỏi 1", "[MOCK] đáp 1"), qr.Turn("[MOCK] hỏi 2", "[MOCK] đáp 2")]


def rewriter(provider, max_turns=3):
    return qr.QueryRewriter(FallbackLLMClient([provider]), max_turns=max_turns)


class SpyProvider(FakeProvider):
    def generate(self, system, user):
        self.last = (system, user)
        return super().generate(system, user)


def test_first_turn_skips_llm_entirely():
    p = FakeProvider(text="[MOCK] không được gọi")
    res = rewriter(p).rewrite("  [MOCK] câu đầu  ", [])
    assert res == qr.RewriteResult("[MOCK] câu đầu", False, qr.REASON_FIRST_TURN)
    assert p.calls == 0


def test_followup_uses_rewritten_question():
    p = SpyProvider(text="[MOCK] câu độc lập rõ chủ ngữ")
    res = rewriter(p).rewrite("[MOCK] còn gì nữa?", HISTORY)
    assert res.query == "[MOCK] câu độc lập rõ chủ ngữ" and res.rewritten and res.reason == qr.REASON_OK
    system, user = p.last
    assert "TUYỆT ĐỐI KHÔNG trả lời" in system  # prompt đọc từ prompts/query_rewrite.md
    assert "[MOCK] hỏi 1" in user and "[MOCK] đáp 2" in user
    assert user.rstrip().endswith("CÂU HỎI HIỆN TẠI: [MOCK] còn gì nữa?")


def test_only_last_max_turns_used():
    p = SpyProvider(text="[MOCK] ok")
    turns = [qr.Turn(f"[MOCK] hỏi {i}", f"[MOCK] đáp {i}") for i in range(5)]
    rewriter(p, max_turns=2).rewrite("[MOCK] q", turns)
    user = p.last[1]
    assert "hỏi 3" in user and "hỏi 4" in user and "hỏi 2" not in user


def test_long_answers_truncated_in_history():
    text = qr.format_history([qr.Turn("[MOCK] q", "x " * 2000)])
    assert len(text) < qr.MAX_ANSWER_CHARS + 100 and text.endswith("…")


@pytest.mark.parametrize("error", [RetryableLLMError("[MOCK] 429", 429), LLMError("[MOCK] 400")])
def test_llm_error_falls_back_to_original(error):
    res = rewriter(FakeProvider(error=error)).rewrite("[MOCK] còn gì nữa?", HISTORY)
    assert res == qr.RewriteResult("[MOCK] còn gì nữa?", False, qr.REASON_LLM_ERROR)


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   \n  ",
        "x" * 600,
        "[MOCK] trả lời thay vì viết lại [901/QĐ-MOCK - Điều 1]",
        "[MOCK] " + "rất dài " * 60,
    ],
)
def test_invalid_output_falls_back_to_original(raw):
    res = rewriter(FakeProvider(text=raw)).rewrite("[MOCK] ngắn", HISTORY)
    assert res.query == "[MOCK] ngắn" and not res.rewritten and res.reason == qr.REASON_INVALID


@pytest.mark.parametrize(
    "raw,expected",
    [
        ('"[MOCK] câu A"', "[MOCK] câu A"),
        ("Câu hỏi độc lập: [MOCK] câu B", "[MOCK] câu B"),
        ("[MOCK] câu C\ndòng giải thích thừa", "[MOCK] câu C"),
        ("\n\n  [MOCK] câu D  ", "[MOCK] câu D"),
    ],
)
def test_sanitize_cleans_formatting(raw, expected):
    assert qr.sanitize_rewrite(raw, "[MOCK] gốc") == expected


def test_unchanged_question_not_flagged_as_rewritten():
    res = rewriter(FakeProvider(text="[MOCK] giữ nguyên")).rewrite("[MOCK] giữ nguyên", HISTORY)
    assert res.query == "[MOCK] giữ nguyên" and not res.rewritten and res.reason == qr.REASON_OK


def test_invalid_max_turns_rejected():
    with pytest.raises(ValueError):
        qr.QueryRewriter(FallbackLLMClient([FakeProvider(text="x")]), max_turns=0)


def test_rewrite_rejects_numbers_not_in_question_or_history():
    res = rewriter(FakeProvider(text="[MOCK] hỏi về mức 777 điểm")).rewrite("[MOCK] còn gì nữa?", HISTORY)
    assert res == qr.RewriteResult("[MOCK] còn gì nữa?", False, qr.REASON_INVALID)


def test_rewrite_keeps_numbers_present_in_history():
    history = [qr.Turn("[MOCK] hỏi về Điều 7", "[MOCK] đáp")]
    res = rewriter(FakeProvider(text="[MOCK] nội dung Điều 7 là gì")).rewrite("[MOCK] còn nữa?", history)
    assert res.rewritten and res.query == "[MOCK] nội dung Điều 7 là gì"


def test_rewrite_rejects_lead_in_line():
    res = rewriter(FakeProvider(text="Dưới đây là câu hỏi viết lại:\n[MOCK] câu thật")).rewrite("[MOCK] q", HISTORY)
    assert res.reason == qr.REASON_INVALID and res.query == "[MOCK] q"


def test_non_llm_error_also_falls_back_to_original(tmp_path):
    q = qr.QueryRewriter(FallbackLLMClient([FakeProvider(text="x")]), prompt_path=tmp_path / "khong_ton_tai.md")
    qr.load_rewrite_prompt.cache_clear()
    res = q.rewrite("[MOCK] q", HISTORY)
    assert res == qr.RewriteResult("[MOCK] q", False, qr.REASON_LLM_ERROR)

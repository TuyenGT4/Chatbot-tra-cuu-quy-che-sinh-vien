"""Viết lại câu hỏi nối tiếp thành câu độc lập (hội thoại nhiều lượt) trước khi truy xuất.

- Lượt đầu tiên của phiên (lịch sử rỗng): BỎ QUA hoàn toàn, không gọi LLM để giữ TTFT thấp.
- Từ lượt 2: dùng tối đa `max_turns` lượt hỏi-đáp gần nhất để viết lại; kết quả đưa vào
  `hybrid.retrieve()` và Lớp chặn 1 (threshold.py) thay cho câu gốc.
- Mọi lỗi (LLM hết hạn mức, đầu ra lạ, đầu ra giống đang trả lời câu hỏi) đều rơi về câu gốc;
  viết lại không bao giờ làm hỏng cả lượt chat.
- Prompt nằm ở prompts/query_rewrite.md (RULES.md §3), không viết chìm trong code.
"""
from __future__ import annotations

import logging
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .llm_client import FallbackLLMClient

logger = logging.getLogger(__name__)

DEFAULT_REWRITE_PROMPT_PATH = Path(__file__).resolve().parents[3] / "prompts" / "query_rewrite.md"
MAX_ANSWER_CHARS = 600  # chỉ cần đủ ý để hiểu ngữ cảnh, tránh kéo dài prompt
MAX_REWRITE_CHARS = 500
MAX_REWRITE_RATIO = 4  # câu viết lại dài hơn 4 lần câu gốc (và > 200 ký tự) coi là LLM đang trả lời
_CITATION_RE = re.compile(r"\[[^\[\]\n]*(?:/|Điều|Khoản)[^\[\]\n]*\]")
_PREFIX_RE = re.compile(r"^\s*(?:câu hỏi(?:\s+độc lập|\s+viết lại)?|truy vấn)\s*[:：]\s*", re.IGNORECASE)

REASON_FIRST_TURN = "first_turn"
REASON_OK = "ok"
REASON_LLM_ERROR = "llm_error"
REASON_INVALID = "invalid_output"


@dataclass(frozen=True)
class Turn:
    """Một lượt hỏi-đáp đã hoàn tất trong phiên."""

    question: str
    answer: str


@dataclass(frozen=True)
class RewriteResult:
    query: str  # câu dùng để truy xuất (bằng câu gốc nếu không viết lại)
    rewritten: bool
    reason: str


@lru_cache(maxsize=4)
def load_rewrite_prompt(path: Path = DEFAULT_REWRITE_PROMPT_PATH) -> str:
    return Path(path).read_text(encoding="utf-8").strip()


def format_history(turns: Sequence[Turn]) -> str:
    lines = []
    for t in turns:
        answer = " ".join(t.answer.split())
        if len(answer) > MAX_ANSWER_CHARS:
            answer = answer[:MAX_ANSWER_CHARS].rstrip() + "…"
        lines.append(f"Người dùng: {' '.join(t.question.split())}\nTrợ lý: {answer}")
    return "\n\n".join(lines)


def build_rewrite_message(question: str, turns: Sequence[Turn]) -> str:
    return f"LỊCH SỬ:\n{format_history(turns)}\n\nCÂU HỎI HIỆN TẠI: {question.strip()}"


def sanitize_rewrite(raw: str, original: str) -> str | None:
    """Chuẩn hóa đầu ra LLM; trả None nếu không dùng được (rơi về câu gốc)."""
    lines = [ln.strip() for ln in (raw or "").splitlines() if ln.strip()]
    if not lines:
        return None
    text = _PREFIX_RE.sub("", lines[0]).strip().strip("\"'“”‘’`").strip()
    if not text or len(text) > MAX_REWRITE_CHARS:
        return None
    if _CITATION_RE.search(text):  # có trích dẫn kiểu [Số QĐ - Điều] = LLM đang trả lời chứ không viết lại
        return None
    if len(text) > 200 and len(text) > MAX_REWRITE_RATIO * max(len(original.strip()), 1):
        return None
    if text.endswith(":"):  # lời dẫn kiểu "Dưới đây là câu hỏi viết lại:", không phải câu hỏi
        return None
    return text


_NUMBER_RE = re.compile(r"\d+")


def introduces_new_numbers(text: str, allowed_sources: Sequence[str]) -> bool:
    """True nếu `text` có số/số hiệu không xuất hiện trong câu gốc hoặc lịch sử (nghi LLM tự thêm số liệu)."""
    allowed = set(_NUMBER_RE.findall(" ".join(allowed_sources)))
    return any(n not in allowed for n in _NUMBER_RE.findall(text))


class QueryRewriter:
    def __init__(self, llm: FallbackLLMClient, max_turns: int = 3, prompt_path: Path = DEFAULT_REWRITE_PROMPT_PATH,
                 prompt: Callable[[], str] | None = None) -> None:
        if max_turns < 1:
            raise ValueError("max_turns phải >= 1")
        self.llm = llm
        self.max_turns = max_turns
        self._prompt = prompt or (lambda: load_rewrite_prompt(prompt_path))

    def rewrite(self, question: str, history: Sequence[Turn]) -> RewriteResult:
        question = (question or "").strip()
        if not history:
            return RewriteResult(question, False, REASON_FIRST_TURN)
        turns = list(history)[-self.max_turns:]
        try:
            res = self.llm.generate(self._prompt(), build_rewrite_message(question, turns))
        except Exception as exc:  # noqa: BLE001 — viết lại là tối ưu phụ: mọi lỗi (LLM, đọc prompt...) đều rơi về câu gốc
            logger.warning("Viết lại câu hỏi thất bại, dùng câu gốc: %s", exc)
            return RewriteResult(question, False, REASON_LLM_ERROR)
        text = sanitize_rewrite(res.text, question)
        known = [question] + [f"{t.question} {t.answer}" for t in turns]
        if text is not None and introduces_new_numbers(text, known):  # RULES §1: không để LLM tự thêm số liệu
            text = None
        if text is None:
            logger.warning("Đầu ra viết lại không hợp lệ, dùng câu gốc")
            return RewriteResult(question, False, REASON_INVALID)
        return RewriteResult(text, text != question, REASON_OK)

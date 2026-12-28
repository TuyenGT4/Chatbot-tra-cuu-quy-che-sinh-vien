"""Luật an toàn của nội dung prompt (RULES.md §3), dùng khi admin lưu phiên bản mới hoặc thử bản nháp."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from .prompt import REFUSAL_MESSAGE, render_system_prompt

PromptKey = Literal["system_prompt", "query_rewrite"]
PROMPT_KEYS: tuple[PromptKey, ...] = ("system_prompt", "query_rewrite")
CITATION_MARKER = "[Số QĐ - "
MAX_PROMPT_CHARS = 20_000
_UNKNOWN_PLACEHOLDER_RE = re.compile(r"\{\{[^{}]*\}\}")


@dataclass(frozen=True)
class RuleResult:
    code: str
    label: str
    ok: bool


def render(key: PromptKey, content: str) -> str:
    """Nội dung thật gửi cho LLM."""
    return render_system_prompt(content) if key == "system_prompt" else content.strip()


def check_prompt(key: PromptKey, content: str) -> list[RuleResult]:
    text = render(key, content)
    results = [
        RuleResult("not_empty", "Nội dung không được để trống", bool(text)),
        RuleResult("length", f"Không dài quá {MAX_PROMPT_CHARS} ký tự", len(content) <= MAX_PROMPT_CHARS),
        RuleResult("placeholder", "Không còn biến {{...}} lạ", not _UNKNOWN_PLACEHOLDER_RE.search(text)),
    ]
    if key == "system_prompt":
        results += [
            RuleResult("refusal", f"Có đúng câu từ chối: “{REFUSAL_MESSAGE}”", REFUSAL_MESSAGE.rstrip(".") in text),
            RuleResult("citation", f"Có hướng dẫn trích dẫn dạng {CITATION_MARKER}...]", CITATION_MARKER in text),
        ]
    return results


def violations(key: PromptKey, content: str) -> list[RuleResult]:
    return [r for r in check_prompt(key, content) if not r.ok]

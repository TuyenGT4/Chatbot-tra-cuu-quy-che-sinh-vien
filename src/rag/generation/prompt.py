"""Dựng prompt cho LLM: system prompt (đọc từ prompts/system_prompt.md) + ngữ cảnh top-k chunk + câu hỏi.

System prompt KHÔNG viết trong code (RULES.md §3); file Markdown chứa placeholder {{REFUSAL_MESSAGE}}
được thay bằng REFUSAL_MESSAGE để câu từ chối chỉ có một nguồn duy nhất.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

# Câu thông báo hệ thống (RULES.md §3.2) — được phép đặt trong code vì không phải nội dung quy chế.
REFUSAL_MESSAGE = "Tôi không tìm thấy thông tin này trong các văn bản quy chế hiện có."
REFUSAL_PLACEHOLDER = "{{REFUSAL_MESSAGE}}"
DEFAULT_PROMPT_PATH = Path(__file__).resolve().parents[3] / "prompts" / "system_prompt.md"

HIEU_LUC_LABELS = {"con_hieu_luc": "còn hiệu lực", "bi_sua_doi": "đã bị sửa đổi"}
OCR_WARNING_LINE = "Cảnh báo: bảng số liệu bị nhiễu OCR, cần đối chiếu bản PDF gốc"


@dataclass(frozen=True)
class PromptBundle:
    """Đầu vào cho LLM: system + user message, kèm danh sách citation đã đưa vào ngữ cảnh."""

    system: str
    user: str
    context_citations: tuple[str, ...]


def render_system_prompt(content: str) -> str:
    return content.strip().replace(REFUSAL_PLACEHOLDER, REFUSAL_MESSAGE)


@lru_cache(maxsize=8)
def load_system_prompt(path: Path = DEFAULT_PROMPT_PATH) -> str:
    """Đọc system prompt và thay placeholder câu từ chối. Lỗi rõ ràng nếu thiếu file/placeholder."""
    text = Path(path).read_text(encoding="utf-8").strip()
    if REFUSAL_PLACEHOLDER not in text:
        raise ValueError(f"System prompt {path} thiếu placeholder {REFUSAL_PLACEHOLDER}")
    return render_system_prompt(text)


def _meta(chunk: Any) -> Mapping[str, Any]:
    """Chấp nhận RetrievedChunk (có .metadata) hoặc dict thô."""
    return getattr(chunk, "metadata", chunk)


def format_chunk(index: int, chunk: Any) -> str:
    m = _meta(chunk)
    title = m.get("doc_title") or ""
    so_hieu = m.get("so_hieu") or ""
    lines = [
        f'<doan_trich so="{index}">',
        f"Trích dẫn: {m.get('citation', '')}",
        f"Văn bản: {title} ({so_hieu})" if so_hieu else f"Văn bản: {title}",
        f"Áp dụng: {m.get('ap_dung') or 'không ghi'}",
        f"Hiệu lực: {HIEU_LUC_LABELS.get(m.get('hieu_luc'), m.get('hieu_luc') or 'không ghi')}",
        f"Trang: {m.get('page') or 'không ghi'}",
    ]
    if m.get("ocr_noisy_table"):
        lines.append(OCR_WARNING_LINE)
    lines += ["Nội dung:", str(m.get("content") or m.get("text") or "").strip(), "</doan_trich>"]
    return "\n".join(lines)


def format_context(chunks: Sequence[Any]) -> str:
    return "\n\n".join(format_chunk(i, c) for i, c in enumerate(chunks, start=1))


def build_user_message(question: str, chunks: Sequence[Any]) -> str:
    return (
        "NGỮ CẢNH (các đoạn trích quy chế đã truy xuất):\n\n"
        f"{format_context(chunks)}\n\n"
        f"CÂU HỎI: {question.strip()}"
    )


def build_prompt(question: str, chunks: Sequence[Any], prompt_path: Path = DEFAULT_PROMPT_PATH,
                 system: str | None = None) -> PromptBundle:
    """`system`: system prompt đã dựng sẵn (phiên bản admin đang bật); None = đọc từ `prompt_path`."""
    if not question or not question.strip():
        raise ValueError("Câu hỏi rỗng")
    if not chunks:
        raise ValueError("Không có đoạn trích nào để dựng ngữ cảnh (đáng lẽ đã bị Lớp chặn 1 loại)")
    return PromptBundle(
        system=load_system_prompt(prompt_path) if system is None else system,
        user=build_user_message(question, chunks),
        context_citations=tuple(_meta(c).get("citation", "") for c in chunks),
    )

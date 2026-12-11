"""Gom chuỗi sự kiện SSE `meta → delta… → sources → done | error` thành trạng thái một lượt trả lời.

`apply_event` trả về bản sao mới (không sửa tại chỗ) để giao diện vẽ lại sau mỗi sự kiện. Thông báo trạng thái ở đây
là câu hệ thống của giao diện, không phải nội dung quy chế (RULES.md §1).
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from .api_client import SSEEvent

STATUS_NOTICES: dict[str, tuple[str, str]] = {
    "refused_threshold": ("info", "Không có đoạn văn bản nào đủ liên quan nên hệ thống không gọi mô hình ngôn ngữ."),
    "refused_llm": ("info", "Các đoạn văn bản truy xuất được không đủ thông tin để trả lời câu hỏi này."),
    "unverified": ("warning", "Câu trả lời chưa xác minh được trích dẫn. Hãy đối chiếu văn bản gốc trước khi sử dụng."),
}
OCR_NOISY_NOTICE = "Đoạn này có bảng bị nhiễu khi số hóa (OCR), hãy đối chiếu bản PDF gốc."
DEFAULT_ERROR = "Đã có lỗi xảy ra, vui lòng thử lại."


@dataclass(frozen=True)
class TurnState:
    text: str = ""
    finished: bool = False
    status: str | None = None
    sources: tuple[dict[str, Any], ...] = ()
    warnings: tuple[str, ...] = ()
    error: str | None = None
    session_id: str | None = None
    standalone_question: str | None = None
    top_score: float | None = None
    threshold: float | None = None
    retrieved: tuple[dict[str, Any], ...] = ()
    provider: str | None = None
    wall_ms: float | None = None


def apply_event(state: TurnState, ev: SSEEvent) -> TurnState:
    d = ev.data
    if ev.event == "meta":
        return replace(
            state, session_id=d.get("session_id") or state.session_id,
            standalone_question=d.get("standalone_question") if d.get("rewritten") else None,
            top_score=d.get("top_score"), threshold=d.get("threshold"), retrieved=tuple(d.get("retrieved") or ()),
        )
    if ev.event == "delta":
        return replace(state, text=state.text + str(d.get("text", "")))
    if ev.event == "sources":  # câu trả lời cuối thay phần đã stream (có thể đã được hậu kiểm/thay thế)
        return replace(
            state, text=d.get("answer", state.text), status=d.get("status"),
            sources=tuple(d.get("sources") or ()), warnings=tuple(d.get("warnings") or ()),
        )
    if ev.event == "done":
        wall = (d.get("timings_ms") or {}).get("wall")
        return replace(state, finished=True, status=d.get("status", state.status), provider=d.get("provider"),
                       session_id=d.get("session_id") or state.session_id, wall_ms=wall)
    if ev.event == "error":
        return replace(state, finished=True, status="error", error=str(d.get("message") or DEFAULT_ERROR))
    return state


def turn_from_history(message: dict[str, Any]) -> TurnState:
    """Dựng lại lượt trả lời từ một tin nhắn assistant của GET /api/sessions/{id}."""
    status = message.get("status")
    if status == "error":
        return TurnState(finished=True, status="error", error=message.get("content") or DEFAULT_ERROR)
    return TurnState(text=message.get("content", ""), finished=True, status=status,
                     sources=tuple(message.get("sources") or ()), warnings=tuple(message.get("warnings") or ()))


def status_notice(status: str | None) -> tuple[str, str] | None:
    """(kiểu, câu) để giao diện hiện hộp thông báo; `None` với câu trả lời bình thường."""
    return STATUS_NOTICES.get(status or "")


def escape_markdown(text: str) -> str:
    """Streamlit hiểu `$…$` là công thức LaTeX: thoát `$` để số liệu hiển thị đúng nguyên văn."""
    return text.replace("$", r"\$")


def source_heading(src: dict[str, Any]) -> str:
    parts = [str(src.get("citation") or src.get("chunk_id") or "Nguồn")]
    if src.get("page"):
        parts.append(f"trang {src['page']}")
    return " · ".join(parts)

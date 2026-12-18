"""Giao diện chat sinh viên (GĐ5): Streamlit gọi POST /api/chat (SSE) của API GĐ4.

Chạy:  PYTHONPATH=src uv run streamlit run ui/chat_app.py
Biến môi trường: API_BASE_URL (mặc định http://127.0.0.1:8000).

Mã phiên lưu ở `?s=<uuid>` trên URL nên tải lại trang vẫn giữ hội thoại (phiên ẩn danh, UUID là mã truy cập).
Nội dung quy chế chỉ đến từ API; file này chỉ chứa câu giao diện (RULES.md §1).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st  # noqa: E402

from rag.ui.api_client import APIError, ChatAPIClient  # noqa: E402
from rag.ui.turn import (  # noqa: E402
    OCR_NOISY_NOTICE,
    TurnState,
    apply_event,
    escape_markdown,
    source_heading,
    status_notice,
    turn_from_history,
)

PAGE_TITLE = "Chatbot tra cứu quy chế sinh viên EPU"
CURSOR = "▌"
SESSION_PARAM = "s"
CHAT_MAX_CHARS = 1000  # khớp CHAT_MAX_CHARS mặc định của API
EXAMPLE_QUESTIONS = (  # chỉ là câu hỏi mẫu để bấm demo, nội dung trả lời luôn lấy từ API
    "Điểm chữ B+ quy đổi sang thang điểm 4 là bao nhiêu?",
    "Điều kiện để được xét học bổng khuyến khích học tập (KKHT) là gì?",
    "Sinh viên phải mặc đồng phục trong những trường hợp nào?",
    "Kết quả rèn luyện được xếp loại thế nào theo thang điểm?",
)
RECENT_LIMIT = 8
TITLE_CHARS = 48
DISCLAIMER = ("Câu trả lời do hệ thống tự động tạo từ các văn bản quy chế đã nạp. "
              "Hãy đối chiếu văn bản gốc trước khi dùng cho thủ tục chính thức.")


@st.cache_resource
def get_api() -> ChatAPIClient:
    return ChatAPIClient(os.environ.get("API_BASE_URL"))


@st.cache_data(ttl=300, show_spinner=False)
def load_documents(api_url: str) -> list[dict]:
    return get_api().list_documents()


def init_state(api: ChatAPIClient) -> None:
    """Nạp lịch sử từ URL một lần mỗi phiên trình duyệt; phiên không còn tồn tại thì bắt đầu lại."""
    if "turns" in st.session_state:
        return
    st.session_state.turns = []
    st.session_state.session_id = None
    sid = st.query_params.get(SESSION_PARAM)
    if not sid:
        return
    try:
        detail = api.get_session(sid)
    except APIError:
        st.session_state.restore_failed = True
        return
    if detail is None:
        st.session_state.restore_failed = True
        del st.query_params[SESSION_PARAM]
        return
    st.session_state.session_id = sid
    st.session_state.turns = history_to_turns(detail["messages"])
    first_user = next((m["content"] for m in detail["messages"] if m["role"] == "user"), None)
    if first_user:
        remember_session(sid, first_user)


def new_chat() -> None:
    st.session_state.turns = []
    st.session_state.session_id = None
    st.query_params.pop(SESSION_PARAM, None)


def remember_session(session_id: str, first_question: str) -> None:
    """Ghi phiên vào danh sách gần đây của tab trình duyệt này (API không liệt kê phiên của người khác)."""
    recent = [r for r in st.session_state.setdefault("recent", []) if r["id"] != session_id]
    title = first_question if len(first_question) <= TITLE_CHARS else first_question[:TITLE_CHARS].rstrip() + "…"
    st.session_state.recent = [{"id": session_id, "title": title}, *recent][:RECENT_LIMIT]


def open_session(session_id: str) -> None:
    """Tải lại lịch sử một phiên (kèm nguồn trích dẫn đã lưu) từ API."""
    try:
        detail = get_api().get_session(session_id)
    except APIError:
        detail = None
    if detail is None:
        st.session_state.restore_failed = True
        st.session_state.recent = [r for r in st.session_state.get("recent", []) if r["id"] != session_id]
        return
    st.session_state.session_id = session_id
    st.session_state.turns = history_to_turns(detail["messages"])
    st.query_params[SESSION_PARAM] = session_id


def history_to_turns(messages: list[dict]) -> list[dict]:
    return [
        {"role": "user", "content": m["content"]} if m["role"] == "user"
        else {"role": "assistant", "turn": turn_from_history(m)}
        for m in messages
    ]


def render_sources(turn: TurnState) -> None:
    if not turn.sources:
        return
    with st.expander(f"Nguồn trích dẫn ({len(turn.sources)})"):
        for src in turn.sources:
            st.markdown(f"**{escape_markdown(source_heading(src))}**")
            meta = [str(src[k]) for k in ("doc_title",) if src.get(k)]
            if src.get("ap_dung"):
                meta.append(f"Áp dụng: {src['ap_dung']}")
            if meta:
                st.caption(escape_markdown(" · ".join(meta)))
            if src.get("ocr_noisy_table"):
                st.warning(OCR_NOISY_NOTICE)
            if src.get("excerpt"):
                st.markdown("> " + escape_markdown(str(src["excerpt"])).replace("\n", "\n> "))


def render_turn_body(turn: TurnState, text_slot) -> None:
    """Vẽ một lượt trả lời hoàn chỉnh (hoặc lỗi) vào `text_slot`, kèm cảnh báo, nguồn và chú thích kỹ thuật."""
    if turn.error:
        text_slot.error(turn.error)
        return
    text_slot.markdown(escape_markdown(turn.text))
    notice = status_notice(turn.status)
    if notice:
        (st.warning if notice[0] == "warning" else st.info)(notice[1])
    for warning in turn.warnings:
        st.warning(escape_markdown(warning))
    render_sources(turn)
    details = []
    if turn.standalone_question:
        details.append(f"Câu hỏi được hiểu là: {turn.standalone_question}")
    if turn.top_score is not None and turn.threshold is not None:
        details.append(f"độ liên quan cao nhất {turn.top_score:.2f} (ngưỡng {turn.threshold:.2f})")
    if turn.wall_ms is not None:
        details.append(f"{turn.wall_ms / 1000:.1f} giây")
    if details:
        st.caption(escape_markdown(" · ".join(details)))


def ask(api: ChatAPIClient, question: str) -> None:
    st.session_state.turns.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(escape_markdown(question))
    with st.chat_message("assistant"):
        slot = st.empty()
        state = TurnState()
        slot.markdown(f"Đang tra cứu văn bản quy chế… {CURSOR}")
        try:
            for ev in api.stream_chat(question, st.session_state.session_id):
                state = apply_event(state, ev)
                if ev.event == "meta" and state.session_id:
                    st.session_state.session_id = state.session_id
                    st.query_params[SESSION_PARAM] = state.session_id
                    remember_session(state.session_id,
                                     next(t["content"] for t in st.session_state.turns if t["role"] == "user"))
                elif ev.event == "delta":
                    slot.markdown(escape_markdown(state.text) + CURSOR)
        except APIError as exc:
            state = TurnState(finished=True, status="error", error=exc.message)
        if not state.finished:
            state = TurnState(finished=True, status="error", error="Không nhận được câu trả lời, vui lòng thử lại.")
        render_turn_body(state, slot)
    st.session_state.turns.append({"role": "assistant", "turn": state})


def render_sidebar(api: ChatAPIClient) -> None:
    with st.sidebar:
        st.header("Chatbot quy chế EPU")
        st.button("Cuộc trò chuyện mới", on_click=new_chat, use_container_width=True)
        recent = st.session_state.get("recent", [])
        if recent:
            st.subheader("Gần đây")
            for r in recent:
                current = r["id"] == st.session_state.get("session_id")
                st.button(("● " if current else "") + escape_markdown(r["title"]), key=f"rc_{r['id']}",
                          on_click=open_session, args=(r["id"],), use_container_width=True, disabled=current)
        try:
            health = api.health()
            st.caption("Máy chủ: sẵn sàng" if health.get("db") else "Máy chủ: cơ sở dữ liệu đang lỗi")
            documents = load_documents(api.base_url)
        except APIError as exc:
            st.error(exc.message)
            return
        st.subheader("Văn bản đang tra cứu")
        for doc in documents:
            label = doc.get("so_hieu") or doc["doc_id"]
            with st.expander(escape_markdown(str(label))):
                st.write(escape_markdown(str(doc.get("doc_title") or doc["doc_id"])))
                st.caption(f"{doc['n_chunks']} đoạn" + (f" · hiệu lực từ {doc['effective_date']}"
                                                         if doc.get("effective_date") else ""))
        st.caption(DISCLAIMER)


def render_history() -> None:
    for item in st.session_state.turns:
        with st.chat_message(item["role"]):
            if item["role"] == "user":
                st.markdown(escape_markdown(item["content"]))
            else:
                render_turn_body(item["turn"], st.empty())


def main() -> None:
    st.set_page_config(page_title=PAGE_TITLE, page_icon="🎓", layout="centered")
    api = get_api()
    init_state(api)
    st.title(PAGE_TITLE)
    if st.session_state.pop("restore_failed", False):
        st.warning("Không tải lại được hội thoại trước đó, đã bắt đầu cuộc trò chuyện mới.")
    render_history()
    # Đọc ô nhập TRƯỚC khi vẽ gợi ý: nếu không, khung gợi ý còn sót lại ngay trong lượt gửi câu đầu tiên.
    pending = st.session_state.pop("pending_question", None)
    question = st.chat_input("Nhập câu hỏi về quy chế sinh viên…", max_chars=CHAT_MAX_CHARS) or pending
    if not st.session_state.turns and not question:
        st.info("Hãy hỏi về đào tạo, học vụ, rèn luyện, học bổng, học phí… Một số câu hỏi gợi ý:")
        for i, example in enumerate(EXAMPLE_QUESTIONS):
            if st.button(example, key=f"ex{i}"):
                st.session_state.pending_question = example
                st.rerun()
    if question:
        ask(api, question)
    render_sidebar(api)  # vẽ sau cùng để danh sách "Gần đây" có cả phiên vừa tạo trong lượt này

main()

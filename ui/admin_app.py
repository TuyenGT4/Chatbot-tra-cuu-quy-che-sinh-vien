"""Trang quản trị tối giản (GĐ5): đăng nhập, bảng văn bản, bật/tắt hiệu lực, re-index, nhật ký hỏi đáp.

Chạy:  PYTHONPATH=src uv run streamlit run ui/admin_app.py --server.port 8502
Biến môi trường: API_BASE_URL (mặc định http://127.0.0.1:8000). Tài khoản tạo bằng `python -m rag.create_admin`.
Token JWT chỉ nằm trong st.session_state của tab này (đóng tab/F5 là phải đăng nhập lại).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from rag.ui.admin_client import AdminAPIClient, SessionExpired  # noqa: E402
from rag.ui.api_client import APIError  # noqa: E402

PAGE_TITLE = "Quản trị chatbot quy chế EPU"
LOG_LIMIT = 50
STATUS_LABELS = {
    "answered": "Đã trả lời",
    "refused_threshold": "Từ chối (Lớp 1)",
    "refused_llm": "Từ chối (Lớp 2)",
    "unverified": "Chưa xác minh trích dẫn",
    "error": "Lỗi",
}


def get_client() -> AdminAPIClient:
    """Mỗi phiên trình duyệt một client riêng (token không dùng chung giữa các người dùng)."""
    if "admin_client" not in st.session_state:
        st.session_state.admin_client = AdminAPIClient(os.environ.get("API_BASE_URL"))
    return st.session_state.admin_client


def render_login(api: AdminAPIClient) -> None:
    st.title(PAGE_TITLE)
    if notice := st.session_state.pop("login_notice", None):
        st.warning(notice)
    with st.form("login"):
        username = st.text_input("Tên đăng nhập")
        password = st.text_input("Mật khẩu", type="password")
        submitted = st.form_submit_button("Đăng nhập", use_container_width=True)
    if submitted:
        try:
            data = api.login(username, password)
        except APIError as exc:
            st.error(exc.message)
            return
        st.session_state.admin_user = data["username"]
        st.rerun()


def logout(api: AdminAPIClient) -> None:
    api.logout()
    st.session_state.pop("admin_user", None)


def render_documents(api: AdminAPIClient) -> None:
    st.subheader("Văn bản quy chế")
    docs = api.documents()
    st.caption("Tắt một văn bản sẽ loại các chunk của nó khỏi tìm kiếm; bật lại chỉ khôi phục các chunk vốn "
               "được phép tìm kiếm (mẫu biểu, điều khoản đã bị sửa đổi vẫn bị loại).")
    for doc in docs:
        cols = st.columns([5, 2, 2])
        label = doc.get("so_hieu") or doc["doc_id"]
        state = "đang áp dụng" if doc["is_active"] else "ĐÃ TẮT"
        cols[0].markdown(f"**{label}** · {state}  \n{doc.get('doc_title') or ''}")
        cols[1].caption(f"{doc['n_searchable']}/{doc['n_chunks']} chunk tìm được")
        # Nút bấm (không dùng st.toggle): widget có key giữ giá trị cũ sau khi gọi API lỗi và sẽ gọi lại ở mọi lần rerun
        action = "Tắt" if doc["is_active"] else "Bật"
        if cols[2].button(action, key=f"act_{doc['doc_id']}", use_container_width=True):
            try:
                report = api.set_document_active(doc["doc_id"], not doc["is_active"])
            except SessionExpired:
                raise
            except APIError as exc:
                st.error(f"Không {action.lower()} được {label}: {exc.message}")
                continue
            st.session_state.flash = (f"Đã {action.lower()} {label}: đổi {report['changed']} chunk, "
                                      f"còn {report['searchable']} chunk tìm được.")
            st.rerun()


def render_reindex(api: AdminAPIClient) -> None:
    st.subheader("Re-index từ chunks.jsonl")
    st.caption("Đồng bộ cờ tìm kiếm của chunk với file chunks.jsonl và dựng lại chỉ mục BM25. "
               "Không tính lại embedding; chunk mới cần nạp bằng `python -m rag.ingest`.")
    if st.button("Chạy re-index"):
        with st.spinner("Đang đồng bộ…"):
            report = api.reindex()
        st.success(f"Xong: {report['file_chunks']} chunk trong file, đổi {report['changed']} chunk, "
                   f"{report['searchable']} chunk tìm được.")
        if report["missing_in_db"]:
            st.warning(f"{report['missing_in_db']} chunk trong file chưa có trong cơ sở dữ liệu "
                       "(cần chạy `python -m rag.ingest`).")


def render_logs(api: AdminAPIClient) -> None:
    st.subheader("Nhật ký hỏi đáp gần đây")
    rows = api.logs(LOG_LIMIT)
    if not rows:
        st.info("Chưa có câu hỏi nào.")
        return
    frame = pd.DataFrame([{
        "Thời gian": r["created_at"][:19].replace("T", " "),
        "Câu hỏi": r.get("question") or "",
        "Trạng thái": STATUS_LABELS.get(r.get("status") or "", r.get("status") or ""),
        "Độ liên quan": None if r.get("top_score") is None else round(r["top_score"], 2),
        "Mô hình": r.get("provider") or "",
    } for r in rows])
    st.dataframe(frame, use_container_width=True, hide_index=True)


def main() -> None:
    st.set_page_config(page_title=PAGE_TITLE, page_icon="🛠️", layout="wide")
    api = get_client()
    if not api.token:
        st.session_state.pop("admin_user", None)
        render_login(api)
        return
    with st.sidebar:
        st.write(f"Đăng nhập: **{st.session_state.get('admin_user', '')}**")
        st.button("Đăng xuất", on_click=logout, args=(api,), use_container_width=True)
    st.title(PAGE_TITLE)
    if flash := st.session_state.pop("flash", None):
        st.success(flash)
    try:
        render_documents(api)
        st.divider()
        render_reindex(api)
        st.divider()
        render_logs(api)
    except SessionExpired as exc:
        st.session_state.pop("admin_user", None)
        st.session_state.login_notice = exc.message
        st.rerun()
    except APIError as exc:
        st.error(exc.message)


main()

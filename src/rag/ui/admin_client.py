"""Client cho API quản trị `/api/admin/*`: đăng nhập lấy JWT rồi gửi kèm `Authorization: Bearer`.

Token chỉ giữ trong bộ nhớ của phiên Streamlit (không đưa lên URL, không ghi đĩa). Mã 401 trên endpoint bảo vệ
được phát dưới dạng `SessionExpired` để giao diện đăng xuất và hiện lại form đăng nhập.
"""
from __future__ import annotations

from typing import Any

from .api_client import APIError, ChatAPIClient, _error_message

SESSION_EXPIRED_MESSAGE = "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại."


class SessionExpired(APIError):
    def __init__(self) -> None:
        super().__init__(SESSION_EXPIRED_MESSAGE, 401)


class AdminAPIClient(ChatAPIClient):
    def __init__(self, base_url: str | None = None, client=None, token: str | None = None) -> None:
        super().__init__(base_url, client)
        self.token = token

    def login(self, username: str, password: str) -> dict[str, Any]:
        resp = self._request("POST", "/api/admin/login", json={"username": username, "password": password})
        if resp.status_code != 200:
            raise APIError(_error_message(resp), resp.status_code)
        data = resp.json()
        self.token = data["access_token"]
        return data

    def logout(self) -> None:
        self.token = None

    def _call(self, method: str, path: str, **kwargs: Any) -> Any:
        if not self.token:
            raise SessionExpired()
        resp = self._request(method, path, headers={"Authorization": f"Bearer {self.token}"}, **kwargs)
        if resp.status_code == 401:
            self.token = None
            raise SessionExpired()
        if resp.status_code != 200:
            raise APIError(_error_message(resp), resp.status_code)
        return resp.json()

    def documents(self) -> list[dict[str, Any]]:
        return self._call("GET", "/api/admin/documents")

    def set_document_active(self, doc_id: str, is_active: bool) -> dict[str, Any]:
        return self._call("PATCH", f"/api/admin/documents/{doc_id}", json={"is_active": is_active})

    def reindex(self) -> dict[str, Any]:
        return self._call("POST", "/api/admin/reindex")

    def logs(self, limit: int = 50) -> list[dict[str, Any]]:
        return self._call("GET", "/api/admin/logs", params={"limit": limit})

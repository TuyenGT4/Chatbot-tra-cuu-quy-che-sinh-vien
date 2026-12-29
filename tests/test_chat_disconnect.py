"""Client ngắt kết nối giữa luồng SSE, đo trên uvicorn thật qua HTTP thật (không gọi tay `gen.close()`).

TestClient đọc hết phản hồi rồi mới trả nên không mô phỏng được. Tắt gc để chắc rằng lượt dừng được lưu do mã xử lý
ngắt kết nối, không nhờ bộ dọn rác. Văn bản [MOCK] (RULES.md §1).
"""
import gc
import os
import sys
import threading
import time
from contextlib import contextmanager

import httpx
import pytest
import uvicorn

sys.path.insert(0, os.path.dirname(__file__))

from api_fakes import GOOD_ANSWER, make_services  # noqa: E402

from rag.api.chat import STOPPED_MESSAGE  # noqa: E402
from rag.api.main import create_app  # noqa: E402
from rag.api.rate_limit import limiter  # noqa: E402

WAIT_S = 5.0


class ScriptedProvider:
    """Lượt 1 phát một mẩu rồi chờ `resume` như LLM đang nghĩ, sau đó phát tiếp `tail`; các lượt sau trả lời ngay."""

    name = "fake:scripted"

    def __init__(self, tail=(), pause=True):
        self.tail, self.pause = tail, pause
        self.resume, self.closed = threading.Event(), threading.Event()
        self.calls = 0
        self.sent = 0

    def stream(self, system, user):
        self.calls += 1
        if self.calls > 1:
            yield GOOD_ANSWER
            return
        try:
            yield "[MOCK] mẩu đầu "
            if self.pause:
                self.resume.wait(WAIT_S * 4)
            for piece in self.tail:
                self.sent += 1
                yield piece
        finally:
            self.closed.set()


def slow_pieces():
    for i in range(10_000):
        time.sleep(0.02)
        yield f"m{i} "


def wait_until(cond, timeout=WAIT_S):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if cond():
            return True
        time.sleep(0.01)
    return cond()


@contextmanager
def running(svc):
    server = uvicorn.Server(uvicorn.Config(create_app(svc), host="127.0.0.1", port=0, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        assert wait_until(lambda: server.started)
        port = server.servers[0].sockets[0].getsockname()[1]
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=WAIT_S * 2) as client:
            yield client
    finally:
        server.should_exit = True
        thread.join(WAIT_S * 2)


@pytest.fixture(autouse=True)
def no_gc():
    limiter.reset()
    gc.disable()
    yield
    gc.enable()
    limiter.reset()


def ask_then_stop(client, sid):
    """Gửi câu 1 và đóng kết nối ngay sau `delta` đầu tiên."""
    with client.stream("POST", "/api/chat", json={"message": "[MOCK] câu 1", "session_id": sid}) as resp:
        for line in resp.iter_lines():
            if line == "event: delta":
                return


def history(client, sid):
    return [(m["role"], m["status"]) for m in client.get(f"/api/sessions/{sid}").json()["messages"]]


STOPPED_THEN_ANSWERED = [("user", None), ("assistant", "stopped"), ("user", None), ("assistant", "answered")]


@pytest.mark.parametrize("tail", [(), ("[MOCK] mẩu muộn",)], ids=["llm-ket-thuc", "llm-phat-tiep"])
def test_stop_while_llm_is_blocked_is_saved_before_next_question(tail, caplog):
    provider = ScriptedProvider(tail)
    svc, repo, *_ = make_services(answer_provider=provider)
    with running(svc) as client:
        sid = client.post("/api/sessions").json()["session_id"]
        ask_then_stop(client, sid)
        # LLM vẫn đang bị chặn: lượt dừng phải được lưu mà không cần chờ mẩu kế tiếp
        assert wait_until(lambda: len(repo.messages[sid]) == 2)
        assert not provider.closed.is_set()

        assert "event: done" in client.post("/api/chat", json={"message": "[MOCK] câu 2", "session_id": sid}).text
        assert history(client, sid) == STOPPED_THEN_ANSWERED

        provider.resume.set()
        assert provider.closed.wait(WAIT_S)
        assert wait_until(lambda: svc.chat_gate.active == 0)
        detail = client.get(f"/api/sessions/{sid}").json()["messages"]
    assert [(m["role"], m["status"]) for m in detail] == STOPPED_THEN_ANSWERED  # LLM xong muộn cũng không ghi thêm
    assert detail[1]["content"] == STOPPED_MESSAGE
    assert repo.messages[sid][1].status == "error"  # DB giữ status cũ: thống kê quản trị không đổi
    assert not [r for r in caplog.records if r.levelname == "ERROR"]
    assert "already executing" not in caplog.text


def test_stop_closes_llm_stream_at_next_piece(caplog):
    provider = ScriptedProvider(slow_pieces(), pause=False)
    svc, repo, *_ = make_services(answer_provider=provider)
    with running(svc) as client:
        sid = client.post("/api/sessions").json()["session_id"]
        ask_then_stop(client, sid)
        assert provider.closed.wait(1.0)
        assert wait_until(lambda: svc.chat_gate.active == 0)
        assert history(client, sid) == STOPPED_THEN_ANSWERED[:2]
    assert provider.sent < 60
    assert not [r for r in caplog.records if r.levelname == "ERROR"]

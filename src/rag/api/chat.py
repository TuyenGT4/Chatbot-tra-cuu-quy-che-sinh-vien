"""POST /api/chat: hỏi đáp SSE.

Chuỗi sự kiện (mỗi sự kiện: `event: <tên>` + `data: <JSON>`):
  meta     phiên, câu hỏi độc lập (sau viết lại), điểm dense cao nhất, ngưỡng, có qua Lớp 1 không, các chunk truy xuất
  delta    {"text"}: từng mẩu câu trả lời; với Lớp 1 từ chối chỉ có một delta chứa câu từ chối thống nhất
  sources  {status, answer, sources, citations, warnings}: câu trả lời CUỐI (thay cho phần đã stream nếu khác),
           nguồn đã qua hậu kiểm trích dẫn, danh sách trích dẫn hợp lệ/không hợp lệ và cảnh báo
  done     {session_id, message_id, status, provider, timings_ms}
  error    {code, message}: thay cho sources/done khi LLM lỗi, chờ bge-m3 quá hạn hoặc có lỗi nội bộ (không lộ chi tiết)

Đã đủ MAX_CONCURRENT_CHATS lượt đang chạy thì trả 503 ngay, chưa tạo phiên và chưa mở luồng SSE.

Endpoint và generator là hàm ĐỒNG BỘ: Starlette chạy chúng trên threadpool nên truy vấn psycopg_pool, nhúng
bge-m3 và gọi LLM không chặn event loop. Câu hỏi của user được lưu trước khi gọi pipeline; câu trả lời
(kèm sources, cảnh báo, điểm, model, độ trễ) được lưu khi pipeline xong.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Generator, Iterator
from functools import partial
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from ..generation.pipeline import AnswerResult, AnswerStatus, StreamEvent, sources_as_dicts
from ..generation.query_rewrite import RewriteResult
from .chat_gate import CancellableStream, LeasedStreamingResponse, busy_error
from .model_worker import EmbedTimeout
from .rate_limit import chat_rate_limit
from .repository import ASSISTANT_ERROR, MAX_SESSION_MESSAGES, STOPPED_MESSAGE, pair_turns
from .schemas import ChatRequest
from .services import Services, get_services
from .session import SESSION_NOT_FOUND

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
INTERNAL_ERROR_MESSAGE = "Hệ thống gặp lỗi, vui lòng thử lại sau."
EMBED_TIMEOUT_MESSAGE = "Hệ thống đang bận xử lý, vui lòng hỏi lại sau ít giây."
SESSION_FULL = "Cuộc trò chuyện đã đạt giới hạn số tin nhắn, vui lòng bắt đầu cuộc trò chuyện mới."
HISTORY_FETCH_FACTOR = 4  # lấy dư tin nhắn để bù các lượt lỗi/thiếu câu trả lời khi ghép lượt


def sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)


def _meta_payload(session_id: str, rw: RewriteResult, ev: StreamEvent) -> dict[str, Any]:
    p = ev.prepared
    return {
        "session_id": session_id,
        "standalone_question": rw.query,
        "rewritten": rw.rewritten,
        "rewrite_reason": rw.reason,
        "top_score": p.decision.top_score,
        "threshold": p.decision.threshold,
        "passed_threshold": p.decision.passed,
        "retrieved": [{"chunk_id": c.chunk_id, "citation": c.citation} for c in p.chunks],
    }


def citation_payload(result: AnswerResult) -> list[dict[str, Any]]:
    return [{"raw": c.raw, "valid": c.valid, "exact": c.exact, "chunk_ids": list(c.chunk_ids)}
            for c in result.citation_checks]


def _retrieval_trace(svc: Services, rw: RewriteResult, ev: StreamEvent) -> dict[str, Any]:
    """Vết truy xuất lưu cho trang quản trị: điểm và thứ hạng Top-K, không kèm toàn văn."""
    p = ev.prepared
    return {
        "threshold": p.decision.threshold,
        "rewrite_reason": rw.reason,
        "primary_provider": svc.primary_provider,
        "prompt_versions": svc.prompts.versions() if svc.prompts else None,
        "chunks": [{"chunk_id": c.chunk_id, "dense_score": c.dense_score, "dense_rank": c.dense_rank,
                    "dense_backfilled": c.dense_backfilled, "bm25_score": c.bm25_score, "bm25_rank": c.bm25_rank,
                    "rrf_score": c.rrf_score} for c in p.chunks],
    }


class _Turn:
    """Trạng thái một lượt chat. Luồng chạy generator và luồng xử lý ngắt kết nối cùng ghi, nên mọi lần lưu tin nhắn
    của lượt đều giữ `lock`: mỗi câu hỏi có đúng một dòng trả lời, bên nào tới trước thì ghi."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.cancelled = False
        self.failed = False  # lỗi nội bộ, không phải người dùng dừng
        self.user_saved = False
        self.assistant_saved = False
        self.trace: dict[str, Any] | None = None  # có sau khi bước truy xuất chạy xong


def _save_answer(svc: Services, session_id: str, turn: _Turn, content: str, **extra: Any) -> int | None:
    """None nếu lượt đã được lưu là bị dừng: không ghi thêm câu trả lời thứ hai."""
    with turn.lock:
        if turn.assistant_saved:
            return None
        message_id = svc.repo.add_message(session_id, "assistant", content, **extra)
        turn.assistant_saved = True
        return message_id


def _finish(svc: Services, session_id: str, result: AnswerResult, rewrite_ms: float, started: float,
            turn: _Turn) -> Iterator[str]:
    timings = {**result.timings_ms, "rewrite": rewrite_ms, "wall": _ms(started)}
    common = {"top_score": result.top_score, "provider": result.provider, "timings_ms": timings,
              "retrieval_trace": turn.trace}
    if result.status is AnswerStatus.ERROR:
        # warnings của lượt lỗi chứa chi tiết nhà cung cấp LLM (HTTP, nội dung phản hồi): chỉ ghi log, không lưu/trả client
        logger.error("LLM lỗi: %s", "; ".join(result.warnings))
        if _save_answer(svc, session_id, turn, result.answer, status=ASSISTANT_ERROR, **common) is None:
            return
        yield sse("error", {"code": "llm_unavailable", "message": result.answer})
        return
    sources = sources_as_dicts(result.sources)
    # Lưu TRƯỚC khi phát `sources`/`done`: client chỉ thấy câu trả lời khi lịch sử đã khớp với nó
    message_id = _save_answer(svc, session_id, turn, result.answer, status=result.status.value,
                              sources=sources, warnings=list(result.warnings), **common)
    if message_id is None:
        return
    if result.status is AnswerStatus.REFUSED_THRESHOLD:  # không có delta nào từ LLM: phát câu từ chối để UI hiển thị
        yield sse("delta", {"text": result.answer})
    yield sse("sources", {"status": result.status.value, "answer": result.answer, "sources": sources,
                          "citations": citation_payload(result), "warnings": list(result.warnings)})
    yield sse("done", {"session_id": session_id, "message_id": message_id, "status": result.status.value,
                       "provider": result.provider, "timings_ms": timings})


def _record_incomplete_turn(svc: Services, session_id: str, turn: _Turn) -> None:
    """Lượt đã lưu câu hỏi nhưng chưa có câu trả lời (lỗi nội bộ hoặc client ngắt kết nối): lưu vết `error`
    để lịch sử không có tin nhắn user mồ côi. Lượt này bị `pair_turns` bỏ qua khi viết lại câu hỏi.
    Lượt bị dừng phân biệt với lỗi thật bằng nội dung `STOPPED_MESSAGE`."""
    with turn.lock:
        if not turn.user_saved or turn.assistant_saved:
            return
        content = INTERNAL_ERROR_MESSAGE if turn.failed else STOPPED_MESSAGE
        try:
            svc.repo.add_message(session_id, "assistant", content, status=ASSISTANT_ERROR, retrieval_trace=turn.trace)
            turn.assistant_saved = True
        except Exception:  # noqa: BLE001 — không được che lỗi gốc
            logger.exception("Không lưu được tin nhắn lỗi")


def _cancel_turn(svc: Services, session_id: str, turn: _Turn) -> None:
    """Client ngắt kết nối: lưu lượt dừng ngay, không chờ LLM, để nó đứng trước câu hỏi kế tiếp."""
    with turn.lock:
        turn.cancelled = True
    _record_incomplete_turn(svc, session_id, turn)


def chat_events(svc: Services, session_id: str, message: str, turn: _Turn | None = None) -> Generator[str]:
    started = time.perf_counter()
    turn = turn or _Turn()
    try:
        recent = svc.repo.recent_messages(session_id, svc.rewrite_turns * HISTORY_FETCH_FACTOR)
        history = pair_turns(recent, svc.rewrite_turns)
        t0 = time.perf_counter()
        rw = svc.rewriter.rewrite(message, history)  # lượt đầu: bỏ qua, không gọi LLM
        rewrite_ms = _ms(t0)
        with turn.lock:
            if turn.cancelled:  # dừng trước khi câu hỏi được lưu: không để lại gì trong lịch sử
                return
            svc.repo.add_message(session_id, "user", message, standalone_question=rw.query if rw.rewritten else None)
            turn.user_saved = True
        for ev in svc.pipeline.stream(rw.query):
            if ev.kind == "meta":
                turn.trace = _retrieval_trace(svc, rw, ev)
                yield sse("meta", _meta_payload(session_id, rw, ev))
            elif ev.kind == "delta":
                yield sse("delta", {"text": ev.text})
            else:
                yield from _finish(svc, session_id, ev.result, rewrite_ms, started, turn)
    except EmbedTimeout:
        turn.failed = True
        yield sse("error", {"code": "embed_timeout", "message": EMBED_TIMEOUT_MESSAGE})
    except Exception:  # noqa: BLE001 — mọi lỗi nội bộ thành sự kiện `error`, chi tiết chỉ ghi log
        turn.failed = True
        logger.exception("Lỗi khi xử lý /api/chat")
        yield sse("error", {"code": "internal_error", "message": INTERNAL_ERROR_MESSAGE})
    finally:  # chạy cả khi client ngắt kết nối (GeneratorExit/CancelledError)
        _record_incomplete_turn(svc, session_id, turn)


def _open_session(svc: Services, body: ChatRequest) -> str:
    if body.session_id is None:
        return svc.repo.create_session().id
    session_id = str(body.session_id)
    if svc.repo.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail=SESSION_NOT_FOUND)
    if svc.repo.count_messages(session_id) >= MAX_SESSION_MESSAGES:
        raise HTTPException(status_code=409, detail=SESSION_FULL)
    return session_id


@router.post("/chat")
@chat_rate_limit
def chat(request: Request, body: ChatRequest, svc: Services = Depends(get_services)) -> StreamingResponse:
    lease = svc.chat_gate.enter()
    if lease is None:
        raise busy_error()
    try:
        session_id = _open_session(svc, body)
    except BaseException:
        lease.release()
        raise
    turn = _Turn()
    stream = CancellableStream(chat_events(svc, session_id, body.message, turn),
                               on_cancel=partial(_cancel_turn, svc, session_id, turn))
    return LeasedStreamingResponse(stream, lease, media_type="text/event-stream", headers=SSE_HEADERS)

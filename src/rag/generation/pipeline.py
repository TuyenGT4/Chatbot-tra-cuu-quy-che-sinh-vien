"""Ghép GĐ3: truy xuất → Lớp chặn 1 (ngưỡng) → prompt → LLM → hậu kiểm trích dẫn + Lớp chặn 2 (LLM từ chối).

Trả về cả `answer` và `sources` (RULES.md §2). Hai chế độ:
- `answer(q)`: non-streaming, trả AnswerResult.
- `stream(q)`: sinh StreamEvent ("meta" → nhiều "delta" → "done") cho SSE ở GĐ4 và CLI.
"""
from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal

from .citation import CitationCheck, Source, is_refusal, verify_citations
from .llm_client import AllProvidersFailedError, FallbackLLMClient, LLMError
from .prompt import REFUSAL_MESSAGE, PromptBundle, build_prompt
from .threshold import DEFAULT_SIMILARITY_THRESHOLD, ThresholdDecision, check_threshold

logger = logging.getLogger(__name__)

LLM_ERROR_MESSAGE = "Hệ thống tạm thời không gọi được mô hình ngôn ngữ, vui lòng thử lại sau."
LLM_ERROR_WARNING = "Lỗi gọi LLM, chi tiết ghi trong log máy chủ."


class AnswerStatus(str, Enum):
    ANSWERED = "answered"
    REFUSED_THRESHOLD = "refused_threshold"  # Lớp 1: không chunk nào đạt ngưỡng, không gọi LLM
    REFUSED_LLM = "refused_llm"  # Lớp 2: LLM tự từ chối theo system prompt
    UNVERIFIED = "unverified"  # LLM trả lời nhưng không có trích dẫn nào khớp ngữ cảnh (RULES.md §2, §3.3)
    ERROR = "error"


@dataclass(frozen=True)
class AnswerResult:
    question: str
    status: AnswerStatus
    answer: str
    sources: tuple[Source, ...] = ()
    citation_checks: tuple[CitationCheck, ...] = ()
    warnings: tuple[str, ...] = ()
    top_score: float | None = None
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD
    provider: str | None = None
    retrieved_ids: tuple[str, ...] = ()
    timings_ms: Mapping[str, float] = field(default_factory=dict)

    @property
    def refused(self) -> bool:
        return self.status in (AnswerStatus.REFUSED_THRESHOLD, AnswerStatus.REFUSED_LLM)


@dataclass(frozen=True)
class Prepared:
    question: str
    chunks: tuple[Any, ...]
    decision: ThresholdDecision
    prompt: PromptBundle | None
    retrieve_ms: float


@dataclass(frozen=True)
class StreamEvent:
    kind: Literal["meta", "delta", "done"]
    text: str = ""
    result: AnswerResult | None = None
    prepared: Prepared | None = None


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)


def build_warnings(report, answer_text: str) -> tuple[str, ...]:
    warnings: list[str] = []
    if report.has_invalid:
        warnings.append("Trích dẫn không có trong ngữ cảnh truy xuất: " + "; ".join(report.invalid))
    if not report.has_citations and answer_text.strip():
        warnings.append("Câu trả lời không kèm trích dẫn nào, cần kiểm tra lại.")
    if report.ocr_noisy_pages:
        warnings.append(
            "Nguồn có bảng số liệu bị nhiễu OCR, đối chiếu bản PDF gốc: " + ", ".join(report.ocr_noisy_pages)
        )
    return tuple(warnings)


class RAGPipeline:
    def __init__(
        self,
        retriever,
        llm: FallbackLLMClient,
        threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
        top_k: int | None = None,
        system_prompt: Callable[[], str] | None = None,
    ) -> None:
        self.retriever = retriever
        self.llm = llm
        self.threshold = threshold
        self.top_k = top_k
        self._system_prompt = system_prompt  # None = đọc prompts/system_prompt.md (CLI, đánh giá)

    # ---------- các bước ----------

    def prepare(self, question: str, system: str | None = None) -> Prepared:
        question = (question or "").strip()
        if not question:
            raise ValueError("Câu hỏi rỗng")
        t0 = time.perf_counter()
        chunks = tuple(self.retriever.retrieve(question, self.top_k))
        retrieve_ms = _ms(t0)
        decision = check_threshold(chunks, self.threshold)
        if system is None and self._system_prompt is not None:
            system = self._system_prompt()
        prompt = build_prompt(question, chunks, system=system) if decision.passed else None
        return Prepared(question, chunks, decision, prompt, retrieve_ms)

    def _base(self, p: Prepared) -> dict[str, Any]:
        return {
            "question": p.question,
            "top_score": p.decision.top_score,
            "threshold": p.decision.threshold,
            "retrieved_ids": tuple(c.chunk_id for c in p.chunks),
        }

    def threshold_refusal(self, p: Prepared) -> AnswerResult:
        return AnswerResult(
            status=AnswerStatus.REFUSED_THRESHOLD,
            answer=REFUSAL_MESSAGE,
            timings_ms={"retrieve": p.retrieve_ms, "total": p.retrieve_ms},
            **self._base(p),
        )

    def error_result(self, p: Prepared, exc: Exception, timings: Mapping[str, float]) -> AnswerResult:
        logger.error("Gọi LLM thất bại: %s", exc)
        # Chỉ lộ mã lỗi của từng provider (không chứa nội dung phản hồi); lỗi khác chỉ ghi log.
        detail = str(exc) if isinstance(exc, AllProvidersFailedError) else LLM_ERROR_WARNING
        return AnswerResult(
            status=AnswerStatus.ERROR, answer=LLM_ERROR_MESSAGE, warnings=(detail,),
            timings_ms=dict(timings), **self._base(p),
        )

    def finalize(self, p: Prepared, text: str, provider: str | None, timings: Mapping[str, float]) -> AnswerResult:
        report = verify_citations(text, p.chunks)
        if is_refusal(text, report):
            return AnswerResult(
                status=AnswerStatus.REFUSED_LLM, answer=REFUSAL_MESSAGE, provider=provider,
                timings_ms=dict(timings), **self._base(p),
            )
        verified = any(c.valid for c in report.checks)
        return AnswerResult(
            status=AnswerStatus.ANSWERED if verified else AnswerStatus.UNVERIFIED,
            answer=text.strip(),
            sources=report.sources,
            citation_checks=report.checks,
            warnings=build_warnings(report, text),
            provider=provider,
            timings_ms=dict(timings),
            **self._base(p),
        )

    # ---------- API ----------

    def answer(self, question: str, system: str | None = None) -> AnswerResult:
        """`system`: dùng thử một system prompt khác cho riêng lượt này."""
        p = self.prepare(question, system)
        if not p.decision.passed:
            return self.threshold_refusal(p)
        t0 = time.perf_counter()
        try:
            res = self.llm.generate(p.prompt.system, p.prompt.user)
        except LLMError as exc:
            return self.error_result(p, exc, {"retrieve": p.retrieve_ms, "llm": _ms(t0)})
        llm_ms = _ms(t0)
        timings = {"retrieve": p.retrieve_ms, "llm": llm_ms, "total": round(p.retrieve_ms + llm_ms, 1)}
        return self.finalize(p, res.text, res.provider, timings)

    def stream(self, question: str) -> Iterator[StreamEvent]:
        p = self.prepare(question)
        yield StreamEvent("meta", prepared=p)
        if not p.decision.passed:
            yield StreamEvent("done", result=self.threshold_refusal(p))
            return
        t0 = time.perf_counter()
        ttft = None
        parts: list[str] = []
        llm_stream = self.llm.stream(p.prompt.system, p.prompt.user)
        try:
            for piece in llm_stream:
                if ttft is None:
                    ttft = _ms(t0)
                parts.append(piece)
                yield StreamEvent("delta", text=piece)
        except LLMError as exc:
            yield StreamEvent("done", result=self.error_result(p, exc, {"retrieve": p.retrieve_ms, "llm": _ms(t0)}))
            return
        finally:  # người nghe dừng giữa chừng (GeneratorExit): trả kết nối LLM ngay
            llm_stream.close()
        llm_ms = _ms(t0)
        timings = {
            "retrieve": p.retrieve_ms, "ttft": ttft if ttft is not None else llm_ms,
            "llm": llm_ms, "total": round(p.retrieve_ms + llm_ms, 1),
        }
        yield StreamEvent("done", result=self.finalize(p, "".join(parts), llm_stream.provider, timings))


def sources_as_dicts(sources: Sequence[Source], with_text: bool = False) -> list[dict[str, Any]]:
    """Dạng JSON cho API/CLI; mặc định bỏ toàn văn để gọn."""
    out = []
    for s in sources:
        d = {
            "chunk_id": s.chunk_id, "citation": s.citation, "doc_title": s.doc_title, "so_hieu": s.so_hieu,
            "page": s.page, "ap_dung": s.ap_dung, "ocr_noisy_table": s.ocr_noisy_table, "excerpt": s.excerpt,
        }
        if with_text:
            d["text"] = s.text
        out.append(d)
    return out

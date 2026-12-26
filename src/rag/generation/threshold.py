"""Lớp chặn 1 (RULES.md §4): nếu dense_score cao nhất trong top-k < ngưỡng thì KHÔNG gọi LLM.

Dùng dense_score (cosine bge-m3) vì retriever luôn điền giá trị thật cho cả chunk chỉ lên từ BM25.
Mặc định 0,50: thấp hơn min 0,535 của câu trong phạm vi trên golden set v1 (docs/eval/eval_retrieval.md)
để không từ chối nhầm; câu ngoài phạm vi lọt qua ngưỡng sẽ do Lớp 2 (system prompt) từ chối.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

DEFAULT_SIMILARITY_THRESHOLD = 0.50


@dataclass(frozen=True)
class ThresholdDecision:
    passed: bool
    top_score: float | None
    threshold: float

    @property
    def reason(self) -> str:
        if self.top_score is None:
            return "không truy xuất được đoạn trích nào"
        if self.passed:
            return f"dense_score cao nhất {self.top_score:.3f} ≥ ngưỡng {self.threshold:.2f}"
        return f"dense_score cao nhất {self.top_score:.3f} < ngưỡng {self.threshold:.2f}"


def top_dense_score(chunks: Sequence[Any]) -> float | None:
    scores = [c.dense_score for c in chunks if getattr(c, "dense_score", None) is not None]
    return max(scores) if scores else None


def check_threshold(chunks: Sequence[Any], threshold: float = DEFAULT_SIMILARITY_THRESHOLD) -> ThresholdDecision:
    if not 0.0 <= threshold <= 1.0:
        raise ValueError(f"Ngưỡng phải trong [0, 1], nhận {threshold}")
    top = top_dense_score(chunks)
    return ThresholdDecision(passed=top is not None and top >= threshold, top_score=top, threshold=threshold)

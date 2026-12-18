"""Chỉ số đánh giá truy xuất (nhãn nhị phân): Recall@k, Hit@k, MRR@k, nDCG@k và chọn ngưỡng.

Hàm thuần, không phụ thuộc DB/model để dễ test.
"""
from __future__ import annotations

import math
import statistics
from collections.abc import Iterable, Sequence
from dataclasses import dataclass


def _top_k(ranked: Sequence[str], k: int) -> list[str]:
    """k phần tử đầu, bỏ chunk trùng (giữ lần xuất hiện đầu) để không tính điểm hai lần."""
    if k <= 0:
        raise ValueError("k phải là số nguyên dương")
    return list(dict.fromkeys(ranked))[:k]


def recall_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    if not rel:
        raise ValueError("Câu hỏi trong phạm vi phải có ít nhất 1 chunk đúng")
    return len(set(_top_k(ranked, k)) & rel) / len(rel)


def hit_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    return 1.0 if any(c in rel for c in _top_k(ranked, k)) else 0.0


def mrr_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    for i, c in enumerate(_top_k(ranked, k), start=1):
        if c in rel:
            return 1.0 / i
    return 0.0


def ndcg_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    dcg = sum(1.0 / math.log2(i + 1) for i, c in enumerate(_top_k(ranked, k), start=1) if c in rel)
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(rel), k) + 1))
    return dcg / ideal if ideal else 0.0


def mean(values: Sequence[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def percentile(values: Sequence[float], p: float) -> float:
    """Phân vị p (0–100) bằng nội suy tuyến tính."""
    if not values:
        return 0.0
    xs = sorted(values)
    pos = (len(xs) - 1) * p / 100
    lo, hi = math.floor(pos), math.ceil(pos)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


@dataclass(frozen=True)
class ThresholdChoice:
    threshold: float
    in_scope_pass: float      # tỉ lệ câu trong phạm vi được giữ lại (gọi LLM)
    out_scope_reject: float   # tỉ lệ câu ngoài phạm vi bị chặn (không gọi LLM)

    @property
    def balanced_accuracy(self) -> float:
        return (self.in_scope_pass + self.out_scope_reject) / 2


def evaluate_threshold(t: float, in_scores: Sequence[float], out_scores: Sequence[float]) -> ThresholdChoice:
    """Quy tắc: điểm >= t thì giữ (gọi LLM), < t thì từ chối."""
    ip = mean([1.0 if s >= t else 0.0 for s in in_scores]) if in_scores else 0.0
    orj = mean([1.0 if s < t else 0.0 for s in out_scores]) if out_scores else 0.0
    return ThresholdChoice(t, ip, orj)


def choose_threshold(in_scores: Sequence[float], out_scores: Sequence[float], step: float = 0.01) -> ThresholdChoice:
    """Quét ngưỡng; tối đa balanced accuracy, hòa thì ưu tiên giữ câu trong phạm vi (ngưỡng thấp hơn)."""
    if not in_scores or not out_scores:
        raise ValueError("Cần điểm của cả câu trong và ngoài phạm vi để chọn ngưỡng")
    n = int(round(1 / step))
    candidates = [evaluate_threshold(i * step, in_scores, out_scores) for i in range(n + 1)]
    return max(candidates, key=lambda c: (round(c.balanced_accuracy, 9), c.in_scope_pass, -c.threshold))

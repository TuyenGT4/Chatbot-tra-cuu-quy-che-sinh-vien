"""Test eval/metrics.py và phần thuần của eval/run_eval.py (không cần DB/model)."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from eval import metrics as m  # noqa: E402
from eval import run_eval as re_  # noqa: E402


def test_recall_hit_mrr_ndcg_basic():
    ranked = ["x", "a", "y", "b"]
    rel = ["a", "b"]
    assert m.recall_at_k(ranked, rel, 1) == 0.0
    assert m.recall_at_k(ranked, rel, 5) == 1.0
    assert m.hit_at_k(ranked, rel, 2) == 1.0 and m.hit_at_k(ranked, rel, 1) == 0.0
    assert m.mrr_at_k(ranked, rel, 5) == 0.5
    assert m.mrr_at_k(["x"], rel, 5) == 0.0
    assert m.ndcg_at_k(["a", "b"], rel, 5) == pytest.approx(1.0)
    assert 0 < m.ndcg_at_k(ranked, rel, 5) < 1
    assert m.ndcg_at_k(ranked, [], 5) == 0.0


def test_ndcg_exact_value():
    # DCG = 1/log2(3) + 1/log2(5); IDCG = 1 + 1/log2(3)
    import math
    expected = (1 / math.log2(3) + 1 / math.log2(5)) / (1 + 1 / math.log2(3))
    assert m.ndcg_at_k(["x", "a", "y", "b"], ["a", "b"], 5) == pytest.approx(expected)


def test_ndcg_ideal_capped_by_k():
    # 3 chunk đúng nhưng k=2: xếp đúng 2 vị trí đầu vẫn đạt 1.0
    assert m.ndcg_at_k(["a", "b", "c"], ["a", "b", "c"], 2) == pytest.approx(1.0)


def test_duplicates_in_ranking_are_counted_once():
    assert m.ndcg_at_k(["a", "a", "x"], ["a"], 5) == pytest.approx(1.0)
    assert m.recall_at_k(["a", "a"], ["a", "b"], 2) == 0.5
    assert m.mrr_at_k(["x", "a", "a"], ["a"], 5) == 0.5


def test_k_beyond_ranking_length_and_order_matters():
    assert m.recall_at_k(["a"], ["a"], 10) == 1.0
    assert m.mrr_at_k(["x", "y", "a"], ["a"], 2) == 0.0
    assert m.ndcg_at_k(["a", "x"], ["a"], 5) > m.ndcg_at_k(["x", "a"], ["a"], 5)


@pytest.mark.parametrize("fn", [m.recall_at_k, m.hit_at_k, m.mrr_at_k, m.ndcg_at_k])
def test_k_must_be_positive(fn):
    with pytest.raises(ValueError):
        fn(["a"], ["a"], 0)


def test_recall_requires_relevant():
    with pytest.raises(ValueError):
        m.recall_at_k(["a"], [], 5)


def test_mean_and_percentile():
    assert m.mean([]) == 0.0 and m.percentile([], 50) == 0.0
    assert m.percentile([1, 2, 3, 4], 50) == 2.5
    assert m.percentile([5], 90) == 5


def test_choose_threshold_separates_scores_and_prefers_lower_on_tie():
    c = m.choose_threshold([0.7, 0.8], [0.3, 0.4])
    assert c.balanced_accuracy == 1.0
    assert 0.40 < c.threshold <= 0.70
    assert c.threshold == pytest.approx(0.41)  # ngưỡng thấp nhất đạt tối ưu
    with pytest.raises(ValueError):
        m.choose_threshold([0.5], [])


def test_evaluate_threshold_rates():
    c = m.evaluate_threshold(0.5, [0.6, 0.4], [0.3, 0.7])
    assert (c.in_scope_pass, c.out_scope_reject) == (0.5, 0.5)


def _golden(tmp_path, items):
    p = tmp_path / "g.json"
    p.write_text(json.dumps({"items": items}, ensure_ascii=False), encoding="utf-8")
    return p


ITEMS = [
    {"id": "q1", "question": "[MOCK] a?", "expected_chunk_ids": ["c1"], "in_scope": True, "split": "dev"},
    {"id": "q2", "question": "[MOCK] b?", "expected_chunk_ids": ["c2"], "in_scope": True, "split": "test"},
    {"id": "q3", "question": "[MOCK] ngoài?", "expected_chunk_ids": [], "in_scope": False, "split": "dev"},
    {"id": "q4", "question": "[MOCK] ngoài 2?", "expected_chunk_ids": [], "in_scope": False, "split": "test"},
]


def test_load_golden_validates(tmp_path):
    assert len(re_.load_golden(_golden(tmp_path, ITEMS))) == 4
    with pytest.raises(ValueError):
        re_.load_golden(_golden(tmp_path, ITEMS + [ITEMS[0]]))
    bad = [{**ITEMS[0], "expected_chunk_ids": []}]
    with pytest.raises(ValueError):
        re_.load_golden(_golden(tmp_path, bad))


class _R:
    def __init__(self, cid, dense):
        self.chunk_id, self.dense_score = cid, dense


class _FakeRetriever:
    def retrieve(self, q, top_k, mode):
        if "ngoài" in q:
            return [_R("cx", 0.3)]
        return [_R("c1", 0.8), _R("c2", 0.7)]


def test_run_summarize_and_render_report():
    records = re_.run(_FakeRetriever(), ITEMS, top_k=5)
    assert len(records) == len(ITEMS) * len(re_.MODES)
    summ = re_.summarize(records, ITEMS, None)
    assert summ["hybrid"]["n"] == 2 and summ["hybrid"]["recall@5"] == 1.0
    assert summ["hybrid"]["recall@1"] == 0.5
    report = re_.render_report(records, ITEMS, 5, n_verified=0)
    assert "SƠ BỘ" in report and "0/4" in report
    official = re_.render_report(records, ITEMS, 5, n_verified=4)
    assert "CHÍNH THỨC" in official and "SƠ BỘ" not in official
    assert "| hybrid | 2 |" in report
    assert "(không có)" in report  # không câu nào trượt top-5

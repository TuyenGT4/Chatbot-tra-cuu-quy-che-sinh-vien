"""Kiểm tra cấu trúc eval/golden_set_v2.json (bản 50 câu theo đặc tả Bước 2, đã duyệt 50/50) — không kiểm nội dung quy chế."""
import json
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {"dieu_khoan_le", "bang_cong_thuc", "tinh_huong", "xung_dot_331_543"}


@pytest.fixture(scope="module")
def items():
    return json.loads((ROOT / "eval/golden_set_v2.json").read_text(encoding="utf-8"))["items"]


@pytest.fixture(scope="module")
def chunks():
    with (ROOT / "dataset_processed/chunks.jsonl").open(encoding="utf-8") as fh:
        return {c["chunk_id"]: c for c in map(json.loads, fh)}


def test_size_and_scope_split(items):
    in_scope = [it for it in items if it["in_scope"]]
    assert len(items) == 50
    assert 40 <= len(in_scope) <= 42
    assert 8 <= len(items) - len(in_scope) <= 10


def test_groups_are_balanced(items):
    counts = Counter(it["nhom"] for it in items if it["in_scope"])
    assert set(counts) == GROUPS
    assert max(counts.values()) - min(counts.values()) <= 1
    assert all(it["nhom"] == "ngoai_pham_vi" for it in items if not it["in_scope"])


def test_dev_test_split_is_70_30(items):
    assert Counter(it["split"] for it in items) == {"dev": 35, "test": 15}


def test_ids_unique_and_all_verified(items):
    assert len({it["id"] for it in items}) == len(items)
    assert all(it["verified"] is True for it in items)


def test_only_q040_is_known_gap_and_its_answer_is_not_searchable(items, chunks):
    gaps = [it for it in items if it.get("known_gap")]
    assert [it["id"] for it in gaps] == ["q040"]
    assert all(not chunks[c]["tim_kiem_mac_dinh"] for c in gaps[0]["expected_chunk_ids"])


def test_expected_chunks_exist_and_citations_match(items, chunks):
    for it in items:
        cites = list(dict.fromkeys(chunks[c]["citation"] for c in it["expected_chunk_ids"]))
        assert it["expected_citations"] == cites, it["id"]
        assert bool(it["expected_chunk_ids"]) == it["in_scope"], it["id"]


def test_covers_all_searchable_documents(items, chunks):
    searchable = {c["doc_id"] for c in chunks.values() if c["tim_kiem_mac_dinh"]}
    covered = {c.split("#")[0] for it in items for c in it["expected_chunk_ids"]}
    assert searchable <= covered


def test_trap_chunks_are_amended_331(items, chunks):
    traps = [c for it in items for c in it.get("trap_chunk_ids", [])]
    assert traps
    for c in traps:
        assert chunks[c]["doc_id"].startswith("331_") and chunks[c]["hieu_luc"] == "bi_sua_doi"

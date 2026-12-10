"""Kiểm tra cấu trúc eval/golden_set.json — bản 58 câu người dùng đã duyệt (không kiểm nội dung quy chế)."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def items():
    return json.loads((ROOT / "eval/golden_set.json").read_text(encoding="utf-8"))["items"]


@pytest.fixture(scope="module")
def chunks():
    with (ROOT / "dataset_processed/chunks.jsonl").open(encoding="utf-8") as fh:
        return {c["chunk_id"]: c for c in map(json.loads, fh)}


def test_all_58_verified_with_unique_ids(items):
    assert len(items) == 58
    assert len({it["id"] for it in items}) == 58
    assert all(it["verified"] is True for it in items)


def test_labels_exist_and_are_searchable(items, chunks):
    for it in items:
        if it["in_scope"]:
            assert it["expected_chunk_ids"], it["id"]
            assert len(set(it["expected_chunk_ids"])) == len(it["expected_chunk_ids"]), it["id"]
            for cid in it["expected_chunk_ids"]:
                assert cid in chunks, (it["id"], cid)
                assert chunks[cid]["tim_kiem_mac_dinh"], (it["id"], cid)
        else:
            assert it["expected_chunk_ids"] == [], it["id"]


def test_splits_present(items):
    assert {it["split"] for it in items} == {"dev", "test"}
    assert {it["split"] for it in items if not it["in_scope"]} == {"dev", "test"}

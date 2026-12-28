"""Dựng mẫu cho bộ đánh giá hồi quy, đúng tên và thứ tự trường của `eval/golden_set_v2.json`. Không ghi file."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

OUT_OF_SCOPE = "ngoai_pham_vi"


def build_golden_item(item_id: str, question: str, category: str, chunk_ids: Sequence[str],
                      refs: Mapping[str, Mapping[str, Any]], notes: str | None = None) -> dict[str, Any]:
    """`split` mặc định "dev"; `verified` = False cho tới khi có người duyệt nhãn."""
    ids = list(dict.fromkeys(chunk_ids))
    item: dict[str, Any] = {
        "id": item_id,
        "question": question,
        "nhom": category,
        "expected_chunk_ids": ids,
        "expected_citations": list(dict.fromkeys(refs[c]["citation"] for c in ids)),
        "doc_id": refs[ids[0]]["doc_id"] if ids else None,
        "in_scope": category != OUT_OF_SCOPE,
        "split": "dev",
        "verified": False,
    }
    if notes and notes.strip():
        item["ghi_chu"] = notes.strip()
    return item


def export_warnings(refs: Mapping[str, Mapping[str, Any]]) -> list[str]:
    hidden = [cid for cid, ref in refs.items() if not ref["tim_kiem_mac_dinh"]]
    if not hidden:
        return []
    return [f"Chunk {', '.join(hidden)} đang ẩn khỏi tìm kiếm nên truy xuất chắc chắn trượt. Nếu cố ý kiểm lỗ hổng "
            "dữ liệu, hãy thêm \"known_gap\": true vào mẫu."]

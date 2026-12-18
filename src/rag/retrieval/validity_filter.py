"""Bộ lọc hiệu lực áp dụng TRƯỚC khi tìm (pre-filter) cho cả nhánh vector lẫn BM25.

Mặc định chỉ lọc `tim_kiem_mac_dinh = TRUE` (loại mẫu biểu, văn bản không dành cho SV,
điều khoản đã bị sửa đổi — RULES.md §2). Lọc thêm doc_id / chu_de / ap_dung là tùy chọn,
mặc định KHÔNG lọc. Cùng một ngữ nghĩa ở SQL (`to_sql`) và Python (`matches`) để hai nhánh nhất quán.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RetrievalFilter:
    doc_ids: tuple[str, ...] = ()
    chu_de: tuple[str, ...] = ()
    ap_dung: tuple[str, ...] = ()

    def to_sql(self) -> tuple[str, list[Any]]:
        """Trả (mệnh đề WHERE, tham số) — chỉ dùng placeholder, không ghép giá trị vào SQL."""
        clauses = ["tim_kiem_mac_dinh = TRUE"]
        params: list[Any] = []
        for column, values in (("doc_id", self.doc_ids), ("chu_de", self.chu_de), ("ap_dung", self.ap_dung)):
            if values:
                clauses.append(f"{column} = ANY(%s)")
                params.append(list(values))
        return " AND ".join(clauses), params

    def matches(self, meta: Mapping[str, Any]) -> bool:
        """Áp cùng điều kiện lên metadata một chunk (dùng cho chỉ mục BM25 trong bộ nhớ)."""
        if not meta.get("tim_kiem_mac_dinh"):
            return False
        for key, values in (("doc_id", self.doc_ids), ("chu_de", self.chu_de), ("ap_dung", self.ap_dung)):
            if values and meta.get(key) not in values:
                return False
        return True


DEFAULT_FILTER = RetrievalFilter()

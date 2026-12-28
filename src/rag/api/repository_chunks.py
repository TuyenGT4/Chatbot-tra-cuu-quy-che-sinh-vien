"""Truy cập DB cho quản trị cấp chunk: danh sách có bộ lọc, chi tiết và giao dịch sửa một chunk.

Mọi giá trị truyền qua tham số (%s); tên cột ghép vào SQL chỉ lấy từ các hằng trong file này.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np
from psycopg.rows import dict_row

from .audit import Actor, AuditEntry, insert_audit, write_transaction
from .repository_ops import escape_like

LIST_COLUMNS = (
    "chunk_id", "doc_id", "so_hieu", "article", "article_title", "khoan", "part_label", "page", "citation",
    "loai_noi_dung", "n_chars", "n_tokens", "hieu_luc", "tim_kiem_mac_dinh", "ocr_noisy_table", "manual_override",
    "updated_at", "updated_by",
)
DETAIL_COLUMNS = (
    *LIST_COLUMNS, "doc_title", "nam", "chu_de", "doi_tuong", "bi_sua_doi_boi", "ngay_ban_hanh", "effective_date",
    "ap_dung", "phan", "chuong", "muc", "page_start", "page_end", "char_start", "char_end", "ocr_corrected",
    "ocr_fixes", "manual_search_flag", "source_search_flag", "content",
)
EDITABLE_COLUMNS = frozenset({
    "content", "n_chars", "n_tokens", "hieu_luc", "ap_dung", "bi_sua_doi_boi", "ocr_noisy_table",
    "tim_kiem_mac_dinh", "manual_search_flag",
})


@dataclass(frozen=True)
class ChunkFilter:
    limit: int = 50
    offset: int = 0
    doc_id: str | None = None
    search: str | None = None
    tim_kiem_mac_dinh: bool | None = None
    ocr_noisy_table: bool | None = None
    manual_override: bool | None = None
    hieu_luc: str | None = None
    loai_noi_dung: str | None = None


@dataclass(frozen=True)
class ChunkPage:
    rows: Sequence[Mapping[str, Any]]
    total: int
    counts: Mapping[str, int]  # số chunk của từng nhóm lọc nhanh, chỉ theo doc_id và từ khóa


class ChunkTx(Protocol):
    conn: Any

    def lock(self, chunk_id: str) -> Mapping[str, Any] | None: ...

    def snapshot(self, chunk_id: str) -> Mapping[str, Any]: ...

    def update(self, chunk_id: str, fields: Mapping[str, Any], vector: Sequence[float] | None, admin: str) -> None: ...

    def audit(self, actor: Actor, entry: AuditEntry) -> None: ...


class ChunkRepository(Protocol):
    def search(self, flt: ChunkFilter) -> ChunkPage: ...

    def get(self, chunk_id: str) -> Mapping[str, Any] | None: ...

    def transaction(self) -> AbstractContextManager[ChunkTx]: ...


def _select(columns: Sequence[str]) -> str:
    return f"SELECT {', '.join(f'c.{c}' for c in columns)}, d.is_active AS document_active"


_FROM = "FROM chunks c JOIN documents d USING (doc_id)"
_COUNTS_SQL = f"""
SELECT count(*) AS all, count(*) FILTER (WHERE c.tim_kiem_mac_dinh) AS searchable,
       count(*) FILTER (WHERE c.ocr_noisy_table) AS noisy,
       count(*) FILTER (WHERE c.hieu_luc = 'bi_sua_doi') AS amended,
       count(*) FILTER (WHERE c.manual_override) AS manual
{_FROM} WHERE """


def build_chunk_where(flt: ChunkFilter) -> tuple[str, list[Any], str, list[Any]]:
    """(điều kiện phạm vi, tham số, điều kiện đầy đủ, tham số). Phạm vi = doc_id + từ khóa, dùng để đếm nhóm."""
    clauses, params = ["TRUE"], []
    if flt.doc_id:
        clauses.append("c.doc_id = %s")
        params.append(flt.doc_id)
    search = unicodedata.normalize("NFC", (flt.search or "").replace("\x00", "")).strip()
    if search:
        pattern = f"%{escape_like(search)}%"
        clauses.append("(c.content ILIKE %s OR c.citation ILIKE %s OR c.chunk_id ILIKE %s)")
        params.extend([pattern] * 3)
    scope, scope_params = " AND ".join(clauses), list(params)
    for column in ("tim_kiem_mac_dinh", "ocr_noisy_table", "manual_override", "hieu_luc", "loai_noi_dung"):
        value = getattr(flt, column)
        if value is not None:
            clauses.append(f"c.{column} = %s")
            params.append(value)
    return scope, scope_params, " AND ".join(clauses), params


class PgChunkTx:
    def __init__(self, conn) -> None:
        self.conn = conn

    def lock(self, chunk_id: str) -> Mapping[str, Any] | None:
        """Khóa dòng chunk và văn bản của nó: trạng thái bật/tắt không đổi được cho tới khi giao dịch xong."""
        sql = f"{_select(DETAIL_COLUMNS)} {_FROM} WHERE c.chunk_id = %s FOR UPDATE OF c FOR SHARE OF d"
        with self.conn.cursor(row_factory=dict_row) as cur:
            return cur.execute(sql, [chunk_id]).fetchone()

    def snapshot(self, chunk_id: str) -> Mapping[str, Any]:
        return self.conn.execute("SELECT to_jsonb(c) - 'embedding' FROM chunks c WHERE chunk_id = %s",
                                 [chunk_id]).fetchone()[0]

    def update(self, chunk_id: str, fields: Mapping[str, Any], vector: Sequence[float] | None, admin: str) -> None:
        if unknown := set(fields) - EDITABLE_COLUMNS:
            raise ValueError(f"Cột không được sửa: {sorted(unknown)}")
        columns, params = list(fields), list(fields.values())
        if vector is not None:
            columns.append("embedding")
            params.append(np.asarray(vector, dtype=np.float32))
        sets = ", ".join(f"{c} = %s" for c in columns)
        self.conn.execute(
            f"UPDATE chunks SET {sets}, manual_override = TRUE, updated_by = %s, updated_at = clock_timestamp() "
            "WHERE chunk_id = %s", [*params, admin, chunk_id])

    def audit(self, actor: Actor, entry: AuditEntry) -> None:
        insert_audit(self.conn, actor, entry)


class PgChunkRepository:
    def __init__(self, pool) -> None:
        self.pool = pool

    def search(self, flt: ChunkFilter) -> ChunkPage:
        scope, scope_params, where, params = build_chunk_where(flt)
        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            counts = cur.execute(_COUNTS_SQL + scope, scope_params).fetchone()
            total = cur.execute(f"SELECT count(*) AS n {_FROM} WHERE {where}", params).fetchone()["n"]
            rows = cur.execute(
                f"{_select(LIST_COLUMNS)} {_FROM} WHERE {where} "
                "ORDER BY c.doc_id, c.page_start NULLS LAST, c.char_start NULLS LAST, c.chunk_id LIMIT %s OFFSET %s",
                [*params, flt.limit, flt.offset]).fetchall()
        return ChunkPage(rows, total, counts)

    def get(self, chunk_id: str) -> Mapping[str, Any] | None:
        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            return cur.execute(f"{_select(DETAIL_COLUMNS)} {_FROM} WHERE c.chunk_id = %s", [chunk_id]).fetchone()

    @contextmanager
    def transaction(self):
        with write_transaction(self.pool) as conn:
            yield PgChunkTx(conn)

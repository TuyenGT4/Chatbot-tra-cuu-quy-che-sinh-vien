"""Truy cập DB cho việc nạp văn bản: hàng đợi `ingestion_jobs` và giao dịch ghi `documents` + `chunks`."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import numpy as np
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from ..ingest import COLUMNS, chunk_to_row
from .audit import Actor, AuditEntry, insert_audit, write_transaction

JOB_COLUMNS = ("job_id", "doc_id", "status", "progress_current", "progress_total", "cancel_requested",
               "payload_summary_json", "result_summary_json", "error_message", "created_by", "created_at",
               "started_at", "finished_at")
_JOB = ", ".join(JOB_COLUMNS)
_EXISTING_SQL = """
SELECT chunk_id, article, citation, content, hieu_luc, bi_sua_doi_boi, ocr_noisy_table, loai_noi_dung,
       tim_kiem_mac_dinh, manual_override, manual_search_flag, source_search_flag, updated_at, nam, chu_de, doi_tuong, ngay_ban_hanh
FROM chunks WHERE doc_id = %s ORDER BY page_start NULLS LAST, char_start NULLS LAST, chunk_id
"""
_WRITE_COLUMNS = [*COLUMNS, "source_search_flag"]
_UPSERT_SQL = (
    f"INSERT INTO chunks ({', '.join(_WRITE_COLUMNS)}) VALUES ({', '.join(['%s'] * len(_WRITE_COLUMNS))}) "
    f"ON CONFLICT (chunk_id) DO UPDATE SET {', '.join(f'{c} = EXCLUDED.{c}' for c in _WRITE_COLUMNS[1:])}, "
    "manual_override = FALSE, manual_search_flag = NULL, updated_by = NULL, updated_at = clock_timestamp()"
)
_UPSERT_DOCUMENT_SQL = """
INSERT INTO documents (doc_id, so_hieu, doc_title, chu_de, ap_dung, effective_date, is_active, managed_by, source_file)
VALUES (%(doc_id)s, %(so_hieu)s, %(doc_title)s, %(chu_de)s, %(ap_dung)s, %(effective_date)s, FALSE, 'console',
        %(source_file)s)
ON CONFLICT (doc_id) DO UPDATE SET so_hieu = EXCLUDED.so_hieu, doc_title = EXCLUDED.doc_title,
    chu_de = EXCLUDED.chu_de, ap_dung = EXCLUDED.ap_dung, effective_date = EXCLUDED.effective_date,
    managed_by = 'console', source_file = EXCLUDED.source_file, updated_at = now()
"""


@dataclass(frozen=True)
class DocumentState:
    document: Mapping[str, Any]
    rows: Sequence[Mapping[str, Any]]


def read_document(conn, doc_id: str, lock: bool = False) -> DocumentState | None:
    with conn.cursor(row_factory=dict_row) as cur:
        document = cur.execute("SELECT * FROM documents WHERE doc_id = %s" + (" FOR UPDATE" if lock else ""),
                               [doc_id]).fetchone()
        if document is None:
            return None
        return DocumentState(document, cur.execute(_EXISTING_SQL + (" FOR UPDATE" if lock else ""),
                                                   [doc_id]).fetchall())


class IngestionTx:
    """Giao dịch ghi một văn bản. Người gọi giữ ADMIN_LOCK."""

    def __init__(self, conn) -> None:
        self.conn = conn

    def lock_job(self, job_id) -> str | None:
        """Khóa dòng job; trả None nếu job không còn được chạy (đã hủy, hoặc tiến trình khác tiếp quản)."""
        row = self.conn.execute("SELECT status, cancel_requested FROM ingestion_jobs WHERE job_id = %s FOR UPDATE",
                                [job_id]).fetchone()
        if row is None or row[0] != "running":
            return None
        return "cancelled" if row[1] else "running"

    def read_document(self, doc_id: str) -> DocumentState | None:
        return read_document(self.conn, doc_id, lock=True)

    def embeddings(self, chunk_ids: Sequence[str]) -> dict[str, np.ndarray]:
        rows = self.conn.execute("SELECT chunk_id, embedding FROM chunks WHERE chunk_id = ANY(%s)",
                                 [list(chunk_ids)]).fetchall()
        return {cid: vector.to_numpy() for cid, vector in rows}

    def snapshots(self, chunk_ids: Sequence[str]) -> dict[str, Mapping[str, Any]]:
        return dict(self.conn.execute("SELECT chunk_id, to_jsonb(c) - 'embedding' FROM chunks c "
                                      "WHERE chunk_id = ANY(%s)", [list(chunk_ids)]).fetchall())

    def upsert_document(self, values: Mapping[str, Any]) -> bool:
        """Văn bản mới bắt đầu ở trạng thái tắt; văn bản đã có giữ nguyên trạng thái. Trả trạng thái bật/tắt."""
        self.conn.execute(_UPSERT_DOCUMENT_SQL, values)
        return self.conn.execute("SELECT is_active FROM documents WHERE doc_id = %s",
                                 [values["doc_id"]]).fetchone()[0]

    def upsert_chunks(self, chunks: Sequence[Mapping[str, Any]], vectors: Mapping[str, np.ndarray], active: bool) -> None:
        rows = []
        for c in chunks:
            flag = bool(c["tim_kiem_mac_dinh"])
            row = chunk_to_row({**c, "tim_kiem_mac_dinh": flag and active}, ())
            rows.append((*row[:-1], vectors[c["chunk_id"]], flag))
        with self.conn.cursor() as cur:
            cur.executemany(_UPSERT_SQL, rows)

    def set_source_flags(self, flags: Mapping[str, bool]) -> None:
        """Chunk sửa tay được giữ lại vẫn phải biết cờ gốc của bản mới."""
        with self.conn.cursor() as cur:
            cur.executemany("UPDATE chunks SET source_search_flag = %s WHERE chunk_id = %s",
                            [(flag, cid) for cid, flag in flags.items()])

    def switch_off_manual(self, chunk_ids: Sequence[str], admin: str) -> None:
        """Chunk sửa tay không còn trong bản mới: giữ nội dung, tắt tìm kiếm vĩnh viễn (kể cả sau re-index)."""
        self.conn.execute(
            "UPDATE chunks SET manual_search_flag = FALSE, tim_kiem_mac_dinh = FALSE, source_search_flag = FALSE, "
            "updated_by = %s, updated_at = clock_timestamp() WHERE chunk_id = ANY(%s) AND manual_override",
            [admin, list(chunk_ids)])

    def delete_chunks(self, chunk_ids: Sequence[str]) -> None:
        self.conn.execute("DELETE FROM chunks WHERE chunk_id = ANY(%s)", [list(chunk_ids)])

    def succeed(self, job_id, summary: Mapping[str, Any]) -> None:
        self.conn.execute("UPDATE ingestion_jobs SET status = 'succeeded', progress_current = progress_total, "
                          "result_summary_json = %s, finished_at = clock_timestamp() WHERE job_id = %s",
                          [Jsonb(dict(summary)), job_id])

    def audit(self, actor: Actor, entry: AuditEntry) -> None:
        insert_audit(self.conn, actor, entry)


class PgIngestionRepository:
    def __init__(self, pool) -> None:
        self.pool = pool

    def _one(self, sql: str, params: Sequence[Any] = ()) -> Mapping[str, Any] | None:
        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            return cur.execute(sql, params).fetchone()

    def read_document(self, doc_id: str) -> DocumentState | None:
        with self.pool.connection() as conn:
            return read_document(conn, doc_id)

    def same_so_hieu(self, doc_id: str, so_hieu: str) -> list[str]:
        with self.pool.connection() as conn:
            return [r[0] for r in conn.execute("SELECT doc_id FROM documents WHERE so_hieu = %s AND doc_id <> %s "
                                               "ORDER BY doc_id", [so_hieu, doc_id]).fetchall()]

    # ---------------- hàng đợi ----------------

    def create(self, doc_id: str, payload: Mapping[str, Any], summary: Mapping[str, Any], total: int, actor: Actor
               ) -> Mapping[str, Any]:
        with write_transaction(self.pool) as conn, conn.cursor(row_factory=dict_row) as cur:
            job = cur.execute(
                "INSERT INTO ingestion_jobs (doc_id, payload_json, payload_summary_json, progress_total, created_by) "
                f"VALUES (%s, %s, %s, %s, %s) RETURNING {_JOB}",
                [doc_id, Jsonb(dict(payload)), Jsonb(dict(summary)), total, actor.username]).fetchone()
            insert_audit(conn, actor, AuditEntry("ingestion.create", "document", doc_id, None,
                                                 {"job_id": str(job["job_id"]), **summary}))
        return job

    def list(self, limit: int, offset: int, doc_id: str | None = None) -> tuple[Sequence[Mapping[str, Any]], int]:
        where, params = ("doc_id = %s", [doc_id]) if doc_id else ("TRUE", [])
        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            total = cur.execute(f"SELECT count(*) AS n FROM ingestion_jobs WHERE {where}", params).fetchone()["n"]
            rows = cur.execute(f"SELECT {_JOB} FROM ingestion_jobs WHERE {where} "
                               "ORDER BY created_at DESC, job_id LIMIT %s OFFSET %s", [*params, limit, offset]).fetchall()
        return rows, total

    def get(self, job_id) -> Mapping[str, Any] | None:
        return self._one(f"SELECT {_JOB} FROM ingestion_jobs WHERE job_id = %s", [job_id])

    def active(self) -> Mapping[str, Any] | None:
        """Job đang chạy, không có thì job chờ lâu nhất."""
        return self._one(f"SELECT {_JOB} FROM ingestion_jobs WHERE status IN ('running', 'queued') "
                         "ORDER BY (status = 'running') DESC, created_at LIMIT 1")

    def cancel(self, job_id, actor: Actor) -> Mapping[str, Any] | None:
        """Job chờ: hủy ngay. Job chạy: đặt cờ, worker dừng ở lô kế tiếp. None = job đã kết thúc hoặc không có."""
        with write_transaction(self.pool) as conn, conn.cursor(row_factory=dict_row) as cur:
            job = cur.execute(
                "UPDATE ingestion_jobs SET cancel_requested = TRUE, "
                "status = CASE status WHEN 'queued' THEN 'cancelled' ELSE status END, "
                "finished_at = CASE status WHEN 'queued' THEN clock_timestamp() END "
                f"WHERE job_id = %s AND status IN ('queued', 'running') RETURNING {_JOB}", [job_id]).fetchone()
            if job:
                insert_audit(conn, actor, AuditEntry("ingestion.cancel", "document", job["doc_id"], None,
                                                     {"job_id": str(job_id), "status": job["status"]}))
        return job

    # ---------------- worker ----------------

    def recover(self, message: str) -> int:
        """Job còn ghi `running` từ tiến trình đã chết. Chưa ghi gì vào chunks nên chỉ cần đánh dấu lỗi."""
        with self.pool.connection() as conn:
            return conn.execute("UPDATE ingestion_jobs SET status = 'failed', error_message = %s, "
                                "finished_at = clock_timestamp() WHERE status = 'running'", [message]).rowcount

    def claim(self) -> Mapping[str, Any] | None:
        return self._one(
            "UPDATE ingestion_jobs SET status = 'running', started_at = clock_timestamp() WHERE job_id = ("
            "SELECT job_id FROM ingestion_jobs WHERE status = 'queued' ORDER BY created_at, job_id LIMIT 1 "
            f"FOR UPDATE SKIP LOCKED) RETURNING {_JOB}, payload_json")

    def progress(self, job_id, current: int, total: int) -> bool:
        """Ghi tiến độ; trả False nếu phải dừng (admin hủy, hoặc job không còn thuộc worker này)."""
        row = self._one("UPDATE ingestion_jobs SET progress_current = %s, progress_total = %s "
                        "WHERE job_id = %s AND status = 'running' RETURNING cancel_requested", [current, total, job_id])
        return row is not None and not row["cancel_requested"]

    def finish(self, job_id, status: str, message: str | None = None) -> None:
        with self.pool.connection() as conn:
            conn.execute("UPDATE ingestion_jobs SET status = %s, error_message = %s, finished_at = clock_timestamp() "
                         "WHERE job_id = %s AND status = 'running'", [status, message, job_id])

    @contextmanager
    def transaction(self):
        with write_transaction(self.pool) as conn:
            yield IngestionTx(conn)

"""Nghiệp vụ nạp văn bản từ trang quản trị.

Xem trước (không ghi gì) → admin xác nhận bằng `digest` → job nằm trong PostgreSQL → worker cắt lại, đối chiếu `digest`,
nhúng từng lô nhỏ ngoài mọi khóa → một giao dịch ghi documents + chunks + audit + trạng thái job + chỉ mục BM25.
Lỗi hoặc hủy ở bất kỳ bước nào trước commit thì kho đang dùng giữ nguyên.
"""
from __future__ import annotations

import logging
import math
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from ..ingestion.preview import DocumentMeta, ExistingDocument, Plan, PlannedChunk, build_plan, state_key
from . import admin_service
from .audit import Actor, AuditEntry
from .model_worker import EmbedderView
from .repository_ingestion import DocumentState, IngestionTx, PgIngestionRepository

logger = logging.getLogger(__name__)

DEFAULT_BATCH_SIZE = 4
STALE_PLAN = "Dữ liệu của văn bản đã đổi sau lúc xem trước. Hãy xem trước lại rồi nạp."
INTERNAL_ERROR = "Lỗi nội bộ khi nạp văn bản, chi tiết nằm trong log của API. Kho văn bản không thay đổi."
STOPPED = "API đã dừng khi job đang chạy. Kho văn bản không thay đổi, hãy nạp lại."


class IngestionError(Exception):
    """Lỗi hiển thị được cho admin."""

    def __init__(self, message: str, code: str = "invalid", status: int = 422) -> None:
        super().__init__(message)
        self.message, self.code, self.status = message, code, status


class JobCancelled(Exception):
    """Admin hủy job, hoặc job không còn thuộc worker này."""


def to_existing(state: DocumentState | None, chunks_path: str | Path) -> ExistingDocument | None:
    """Gắn `search_choice` (cờ khi văn bản được bật) cho từng chunk đang có, theo cùng thứ tự với admin_service."""
    if state is None:
        return None
    managed_by = state.document["managed_by"]
    file_flags: Mapping[str, bool] = {}
    if managed_by == "file" and state.rows:
        file_flags = {c["chunk_id"]: bool(c.get("tim_kiem_mac_dinh")) for c in admin_service.read_chunks(chunks_path)}

    def choice(row: Mapping[str, Any]) -> bool:
        for flag in (row["manual_search_flag"], row["source_search_flag"], file_flags.get(row["chunk_id"])):
            if flag is not None:
                return flag
        return row["tim_kiem_mac_dinh"]
    return ExistingDocument(state.document["is_active"], managed_by,
                            [{**r, "search_choice": choice(r)} for r in state.rows])


def fill_meta(meta: DocumentMeta, existing: ExistingDocument | None) -> DocumentMeta:
    """Trường admin bỏ trống lấy theo bản đang có; năm chỉ suy từ ngày ban hành admin nhập, không đoán."""
    old = existing.rows[0] if existing and existing.rows else {}
    filled = replace(meta, **{k: getattr(meta, k) or old.get(k) for k in ("chu_de", "doi_tuong", "ngay_ban_hanh")})
    return replace(filled, nam=filled.ngay_ban_hanh.year if filled.ngay_ban_hanh else meta.nam or old.get("nam"))


class IngestionService:
    def __init__(self, repo: PgIngestionRepository, parser: EmbedderView, embedder: EmbedderView,
                 prepare_index: Callable[[Any], Callable[[], None]], chunks_path: Callable[[], str | Path],
                 batch_size: int = DEFAULT_BATCH_SIZE, on_changed: Callable[[], None] = lambda: None) -> None:
        self.repo = repo
        self._parser, self._embedder = parser, embedder
        self._prepare_index = prepare_index
        self._chunks_path = chunks_path
        self._batch_size = max(1, batch_size)
        self._on_changed = on_changed
        self.wake = threading.Event()  # báo worker có job mới, khỏi chờ hết chu kỳ
        self.stopping = threading.Event()

    # ---------------- xem trước, tạo job ----------------

    def _plan(self, view: EmbedderView, meta: DocumentMeta, text: str, state: DocumentState | None) -> Plan:
        existing = to_existing(state, self._chunks_path())
        filled = fill_meta(meta, existing)
        try:
            plan = view.session(lambda count: build_plan(filled, text, existing, count))
        except ValueError as exc:
            raise IngestionError(str(exc)) from None
        if not plan.chunks:
            raise IngestionError(plan.warnings[0])
        return plan

    def preview(self, meta: DocumentMeta, text: str) -> tuple[Plan, DocumentState | None]:
        state = self.repo.read_document(meta.doc_id)
        plan = self._plan(self._parser, meta, text, state)
        extra = []
        if others := self.repo.same_so_hieu(meta.doc_id, meta.so_hieu):
            extra.append(f"Số hiệu {meta.so_hieu} đang dùng cho văn bản {', '.join(others)}: "
                         "trích dẫn của hai văn bản sẽ không phân biệt được.")
        if state and state.document["managed_by"] == "file":
            extra.append("Văn bản này đang lấy từ chunks.jsonl. Sau khi nạp, trang quản trị quản lý nó và lệnh "
                         "rag.ingest sẽ bỏ qua (trừ khi thêm --force-override). Bảng chép tay và quy tắc cắt "
                         "riêng trong manifest.json không áp dụng ở đây: hãy xem kỹ phần khác biệt.")
        return replace(plan, warnings=[*extra, *plan.warnings]), state

    def create_job(self, meta: DocumentMeta, text: str, digest: str, overwrite_manual: bool,
                   confirmed_manual_count: int | None, actor: Actor) -> Mapping[str, Any]:
        plan = self._plan(self._parser, meta, text, self.repo.read_document(meta.doc_id))
        if plan.digest != digest:
            raise IngestionError(STALE_PLAN, "stale_preview", 409)
        counts, stats = plan.counts(), plan.stats()
        if overwrite_manual and confirmed_manual_count != counts["manual_override"]:
            raise IngestionError(f"Cần xác nhận ghi đè đúng {counts['manual_override']} chunk đã sửa tay.",
                                 "confirm_overwrite")
        summary = {"doc_title": meta.doc_title, "so_hieu": meta.so_hieu, "source_file": meta.source_file,
                   "total_chunks": stats["total"], "searchable_chunks": stats["searchable"], **counts,
                   "overwrite_manual_overrides": overwrite_manual}
        payload = {"meta": meta.as_json(), "text": text, "digest": digest, "overwrite_manual": overwrite_manual,
                   "actor_ip": actor.ip}
        job = self.repo.create(meta.doc_id, payload, summary, stats["total"], actor)
        self.wake.set()
        return job

    # ---------------- chạy job (chỉ worker gọi) ----------------

    def run_next(self) -> bool:
        """Chạy một job đang chờ. Trả False nếu hàng đợi trống."""
        job = self.repo.claim()
        if job is None:
            return False
        job_id = job["job_id"]
        try:
            self._run(job)
        except JobCancelled:
            logger.info("Job nạp %s (%s) đã hủy", job_id, job["doc_id"])
            self.repo.finish(job_id, "cancelled")
        except IngestionError as exc:
            self.repo.finish(job_id, "failed", exc.message)
        except admin_service.ChunksFileError as exc:
            self.repo.finish(job_id, "failed", str(exc))
        except Exception:  # noqa: BLE001 — một job hỏng không được làm chết worker
            logger.exception("Job nạp %s (%s) lỗi", job_id, job["doc_id"])
            self.repo.finish(job_id, "failed", INTERNAL_ERROR)
        return True

    def _run(self, job: Mapping[str, Any]) -> None:
        payload, job_id = job["payload_json"], job["job_id"]
        meta, overwrite = DocumentMeta.from_json(payload["meta"]), payload["overwrite_manual"]
        plan = self._plan(self._embedder, meta, payload["text"], self.repo.read_document(meta.doc_id))
        if plan.digest != payload["digest"]:
            raise IngestionError(STALE_PLAN)
        todo = [c for c in plan.chunks if c.change in ("added", "changed") or (c.change == "kept_manual" and overwrite)]
        vectors = self._embed(job_id, todo, len(plan.chunks))
        actor = Actor(job["created_by"], payload.get("actor_ip"))
        with admin_service.ADMIN_LOCK:
            with self.repo.transaction() as tx:
                if tx.lock_job(job_id) != "running":
                    raise JobCancelled
                state = tx.read_document(meta.doc_id)
                if state_key(to_existing(state, self._chunks_path())) != plan.state_key:
                    raise IngestionError(STALE_PLAN)
                summary = self._write(tx, meta, plan, vectors, overwrite, actor, state)
                install_index = self._prepare_index(tx.conn)
                tx.succeed(job_id, summary)
            install_index()
        self._on_changed()
        logger.info("Admin %s nạp văn bản %s: %s", actor.username, meta.doc_id, summary)

    def _embed(self, job_id, todo: Sequence[PlannedChunk], total: int) -> dict[str, np.ndarray]:
        done, vectors = total - len(todo), {}
        self._report(job_id, done, total)
        for start in range(0, len(todo), self._batch_size):
            batch = todo[start:start + self._batch_size]
            encoded = self._embedder.encode([c.data["text"] for c in batch])
            for chunk, vector in zip(batch, encoded, strict=True):
                if len(vector) != self._embedder.dim or not all(map(math.isfinite, vector)):
                    raise IngestionError(f"bge-m3 trả vector không hợp lệ cho chunk {chunk.data['chunk_id']}.")
                vectors[chunk.data["chunk_id"]] = np.asarray(vector, dtype=np.float32)
            done += len(batch)
            self._report(job_id, done, total)
        return vectors

    def _report(self, job_id, done: int, total: int) -> None:
        if self.stopping.is_set():
            raise IngestionError(STOPPED)
        if not self.repo.progress(job_id, done, total):
            raise JobCancelled

    def _write(self, tx: IngestionTx, meta: DocumentMeta, plan: Plan, vectors: Mapping[str, np.ndarray],
               overwrite: bool, actor: Actor, state: DocumentState | None) -> dict[str, Any]:
        kept = [] if overwrite else [c for c in plan.chunks if c.change == "kept_manual"]
        kept_ids = {c.data["chunk_id"] for c in kept}
        write = [c.data for c in plan.chunks if c.data["chunk_id"] not in kept_ids]
        orphans = [] if overwrite else [r["chunk_id"] for r in plan.removed if r["manual_override"]]
        deleted = [r["chunk_id"] for r in plan.removed if r["chunk_id"] not in set(orphans)]
        overwritten = [c.data["chunk_id"] for c in plan.chunks if c.manual_override] if overwrite else []
        lost = overwritten + [r["chunk_id"] for r in plan.removed if r["manual_override"] and overwrite]
        before = tx.snapshots([*lost, *orphans])  # bản sửa tay sắp mất hoặc sắp bị tắt: giữ đủ nội dung để tra lại
        reused = tx.embeddings([c.data["chunk_id"] for c in plan.chunks if c.change == "unchanged"])

        active = tx.upsert_document({k: getattr(meta, k) for k in ("doc_id", "so_hieu", "doc_title", "ap_dung",
                                                                   "effective_date", "source_file")}
                                    | {"chu_de": plan.chunks[0].data["chu_de"]})
        tx.delete_chunks(deleted)
        tx.switch_off_manual(orphans, actor.username)
        tx.upsert_chunks(write, {**reused, **vectors}, active)
        tx.set_source_flags({c.data["chunk_id"]: c.data["tim_kiem_mac_dinh"] for c in kept})

        for cid in lost:
            tx.audit(actor, AuditEntry("chunk.ingest_override", "chunk", cid, before[cid],
                                       {"manual_override": False, "source": meta.source_file}))
        for cid in orphans:
            tx.audit(actor, AuditEntry("chunk.ingest_search_off", "chunk", cid, before[cid],
                                       {**before[cid], "manual_search_flag": False, "tim_kiem_mac_dinh": False}))
        summary = {**plan.counts(), "total_chunks": len(plan.chunks), "is_active": active, "embedded": len(vectors),
                   "searchable_chunks": plan.stats()["searchable"], "manual_kept": len(kept),
                   "manual_overwritten": len(lost), "manual_switched_off": len(orphans), "deleted": len(deleted)}
        old = None if state is None else {
            **{k: _plain(v) for k, v in state.document.items()},
            "chunks": len(state.rows), "deleted_chunk_ids": deleted}
        tx.audit(actor, AuditEntry("document.ingest", "document", meta.doc_id, old, {**meta.as_json(), **summary}))
        return summary


def _plain(value: Any) -> Any:
    return value.isoformat() if hasattr(value, "isoformat") else value

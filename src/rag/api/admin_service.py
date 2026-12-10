"""Nghiệp vụ quản trị văn bản: bật/tắt hiệu lực và re-index cờ tìm kiếm từ `chunks.jsonl`.

Nguyên tắc (RULES.md §2): cờ `tim_kiem_mac_dinh` của chunk = (cờ gốc trong chunks.jsonl) VÀ (văn bản đang bật).
Nhờ vậy tắt rồi bật lại một văn bản KHÔNG làm lộ các chunk vốn bị loại (mẫu biểu, điều khoản đã bị sửa đổi).
Không đụng vào embedding: re-index ở đây chỉ đồng bộ cờ rồi dựng lại chỉ mục BM25 trong RAM; chunk có trong file
mà chưa có trong DB chỉ được báo cáo, nạp bằng `python -m rag.ingest`.
"""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from ..ingest import iter_chunks
from .repository_admin import AdminRepository

logger = logging.getLogger(__name__)

ADMIN_LOCK = threading.Lock()  # tuần tự hóa các thao tác ghi để chỉ mục BM25 luôn khớp DB


class ChunksFileError(Exception):
    """Không đọc được chunks.jsonl; `message` hiển thị được cho admin."""


@dataclass(frozen=True)
class ReindexReport:
    file_chunks: int
    missing_in_db: int
    changed: int
    searchable: int


def desired_flags(file_chunks: Iterable[dict], inactive_docs: set[str]) -> dict[str, bool]:
    return {c["chunk_id"]: bool(c.get("tim_kiem_mac_dinh")) and c["doc_id"] not in inactive_docs
            for c in file_chunks}


def read_chunks(path: str | Path) -> list[dict]:
    p = Path(path)
    if not p.is_file():
        raise ChunksFileError("Không tìm thấy file chunks.jsonl trên máy chủ.")
    try:
        return list(iter_chunks(p))
    except (ValueError, KeyError, OSError) as exc:
        logger.error("Đọc chunks.jsonl lỗi: %s", exc)
        raise ChunksFileError("File chunks.jsonl không đọc được hoặc sai định dạng.") from exc


def reindex(repo: AdminRepository, rebuild_index: Callable[[], None], chunks_path: str | Path) -> ReindexReport:
    with ADMIN_LOCK:
        chunks = read_chunks(chunks_path)
        flags = desired_flags(chunks, repo.inactive_doc_ids())
        existing = repo.existing_chunk_ids()
        present = {cid: flag for cid, flag in flags.items() if cid in existing}
        changed = repo.apply_search_flags(present)
        rebuild_index()
        return ReindexReport(file_chunks=len(chunks), missing_in_db=len(flags) - len(present), changed=changed,
                             searchable=sum(present.values()))


def set_document_active(repo: AdminRepository, rebuild_index: Callable[[], None], chunks_path: str | Path,
                        doc_id: str, is_active: bool) -> ReindexReport | None:
    """Đổi trạng thái rồi đồng bộ cờ + BM25. Trả None nếu không có văn bản `doc_id`."""
    with ADMIN_LOCK:
        chunks = read_chunks(chunks_path)  # đọc trước để lỗi file không để lại trạng thái nửa vời
        if not repo.set_document_active(doc_id, is_active):
            return None
        flags = desired_flags(chunks, repo.inactive_doc_ids())
        present = {cid: flag for cid, flag in flags.items() if cid in repo.existing_chunk_ids()}
        changed = repo.apply_search_flags(present)
        rebuild_index()
        return ReindexReport(file_chunks=len(chunks), missing_in_db=len(flags) - len(present), changed=changed,
                             searchable=sum(present.values()))

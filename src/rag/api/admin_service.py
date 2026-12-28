"""Nghiệp vụ quản trị văn bản: bật/tắt hiệu lực và re-index cờ tìm kiếm từ `chunks.jsonl`.

Nguyên tắc (RULES.md §2): cờ `tim_kiem_mac_dinh` của chunk = (lựa chọn của admin nếu đã sửa tay, không thì cờ gốc) VÀ
(văn bản đang bật). Cờ gốc nằm trong chunks.jsonl, hoặc ở cột `source_search_flag` với văn bản nạp qua trang quản trị.
Nhờ vậy tắt rồi bật lại một văn bản KHÔNG làm lộ các chunk vốn bị loại (mẫu biểu, điều khoản đã bị sửa đổi).
Mỗi thao tác là một giao dịch gồm cả audit log và bước dựng BM25; chỉ mục mới chỉ được dùng sau khi commit.
Không đụng vào embedding: re-index ở đây chỉ đồng bộ cờ rồi dựng lại chỉ mục BM25 trong RAM; chunk có trong file
mà chưa có trong DB chỉ được báo cáo, nạp bằng `python -m rag.ingest`.
"""
from __future__ import annotations

import logging
import threading
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..ingest import iter_chunks
from .audit import Actor, AuditEntry
from .repository_admin import AdminRepository, AdminTx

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


Flags = Mapping[str, tuple[str, bool]]  # chunk_id -> (doc_id, cờ khi văn bản được bật)
PrepareIndex = Callable[[Any], Callable[[], None]]


def file_managed(file_chunks: Iterable[dict], source: Flags | None) -> list[dict]:
    """Bỏ các chunk trong file của văn bản đã được nạp lại qua trang quản trị: bản trong file không còn dùng."""
    console_docs = {doc_id for doc_id, _ in (source or {}).values()}
    return [c for c in file_chunks if c["doc_id"] not in console_docs]


def desired_flags(file_chunks: Iterable[dict], inactive_docs: set[str], manual: Flags | None = None,
                  source: Flags | None = None) -> dict[str, bool]:
    """Cờ đúng của mọi chunk trong file, cộng chunk nạp qua giao diện và chunk sửa tay (kể cả khi file không có)."""
    base = {c["chunk_id"]: (c["doc_id"], bool(c.get("tim_kiem_mac_dinh"))) for c in file_managed(file_chunks, source)}
    merged = {**base, **(source or {}), **(manual or {})}
    return {cid: flag and doc_id not in inactive_docs for cid, (doc_id, flag) in merged.items()}


def read_chunks(path: str | Path) -> list[dict]:
    p = Path(path)
    if not p.is_file():
        raise ChunksFileError("Không tìm thấy file chunks.jsonl trên máy chủ.")
    try:
        return list(iter_chunks(p))
    except (ValueError, KeyError, OSError) as exc:
        logger.error("Đọc chunks.jsonl lỗi: %s", exc)
        raise ChunksFileError("File chunks.jsonl không đọc được hoặc sai định dạng.") from exc


def eligible_counts(path: str | Path, manual: Flags | None = None, source: Flags | None = None) -> dict[str, int]:
    """Số chunk tìm được của mỗi văn bản NẾU đang bật."""
    chunks = read_chunks(path)
    doc_of = {c["chunk_id"]: c["doc_id"] for c in chunks} | {
        cid: d for flags in (source, manual) for cid, (d, _) in (flags or {}).items()}
    return dict(Counter(doc_of[cid] for cid, flag in desired_flags(chunks, set(), manual, source).items() if flag))


def _sync(tx: AdminTx, chunks: list[dict]) -> tuple[ReindexReport, dict[str, bool], dict[str, bool]]:
    """Đồng bộ cờ theo trạng thái văn bản hiện tại. Trả (báo cáo, cờ cũ, cờ mới của các chunk đã đổi)."""
    source = tx.source_flags()
    # Văn bản đã tắt thì mọi chunk của nó phải ẩn, kể cả chunk chỉ còn trong DB mà file không có
    flags = {**dict.fromkeys(tx.searchable_in_inactive_docs(), False),
             **desired_flags(chunks, tx.inactive_doc_ids(), tx.manual_flags(), source)}
    current = tx.search_flags()  # một truy vấn cho cả lượt, không gọi lại theo từng chunk
    present = {cid: flag for cid, flag in flags.items() if cid in current}
    after = {cid: flag for cid, flag in present.items() if current[cid] != flag}
    tx.apply_search_flags(after)
    missing = sum(c["chunk_id"] not in current for c in file_managed(chunks, source))
    report = ReindexReport(file_chunks=len(chunks), missing_in_db=missing, changed=len(after),
                           searchable=sum(present.values()))
    return report, {cid: current[cid] for cid in after}, after


def reindex(repo: AdminRepository, prepare_index: PrepareIndex, chunks_path: str | Path, actor: Actor
            ) -> ReindexReport:
    with ADMIN_LOCK:
        chunks = read_chunks(chunks_path)
        with repo.transaction() as tx:
            report, before, after = _sync(tx, chunks)
            tx.audit(actor, AuditEntry("index.reindex", "index", None, {"tim_kiem_mac_dinh": before},
                                       {"tim_kiem_mac_dinh": after, "searchable": report.searchable}))
            install_index = prepare_index(tx.conn)
        install_index()
    return report


def set_document_active(repo: AdminRepository, prepare_index: PrepareIndex, chunks_path: str | Path,
                        doc_id: str, is_active: bool, actor: Actor) -> ReindexReport | None:
    """Đổi trạng thái rồi đồng bộ cờ + BM25. Trả None nếu không có văn bản `doc_id`."""
    with ADMIN_LOCK:
        chunks = read_chunks(chunks_path)
        with repo.transaction() as tx:
            was_active = tx.set_document_active(doc_id, is_active)
            if was_active is None:
                return None
            report, before, after = _sync(tx, chunks)
            tx.audit(actor, AuditEntry("document.set_active", "document", doc_id,
                                       {"is_active": was_active, "tim_kiem_mac_dinh": before},
                                       {"is_active": is_active, "tim_kiem_mac_dinh": after}))
            install_index = prepare_index(tx.conn)
        install_index()
    return report

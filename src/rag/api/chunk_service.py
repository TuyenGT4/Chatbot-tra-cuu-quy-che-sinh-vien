"""Nghiệp vụ sửa một chunk: kiểm tra luật dữ liệu, nhúng lại nếu đổi nội dung, ghi DB + audit log + BM25.

Thứ tự: đọc và kiểm tra → nhúng (KHÔNG giữ ADMIN_LOCK, không giữ kết nối DB) → ADMIN_LOCK + một giao dịch: khóa dòng,
so phiên bản, cập nhật, ghi audit, dựng BM25 từ chính giao dịch đó → commit → thay chỉ mục. Lỗi ở bước nào trước
commit thì cả DB lẫn chỉ mục giữ nguyên.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from . import admin_service
from .audit import Actor, AuditEntry
from .reembed import ReembedBusy, Reembedder, ReembedTimeout
from .repository_chunks import ChunkRepository

AMENDED = "bi_sua_doi"
TEMPLATE = "mau_bieu"
BUSY_RETRY_S = 5


class ChunkError(Exception):
    """Lỗi nghiệp vụ hiển thị được cho admin; `code` để giao diện phân biệt."""

    def __init__(self, status: int, code: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.status, self.code, self.message, self.extra = status, code, message, extra


@dataclass(frozen=True)
class ChunkChange:
    expected_updated_at: datetime
    values: Mapping[str, Any]  # chỉ các trường client gửi
    verified_against_source: bool = False
    allow_over_limit: bool = False


@dataclass(frozen=True)
class PatchResult:
    changed: bool
    reembedded: bool


def _reject(code: str, message: str, **extra: Any) -> ChunkError:
    return ChunkError(422, code, message, **extra)


def _file_flag(chunks_path: str | Path, chunk_id: str) -> bool | None:
    for c in admin_service.read_chunks(chunks_path):
        if c["chunk_id"] == chunk_id:
            return bool(c.get("tim_kiem_mac_dinh"))
    return None


def search_choice(row: Mapping[str, Any], chunks_path: str | Path) -> bool | None:
    """Cờ tìm kiếm của chunk KHI văn bản đang bật; None nếu không xác định được.

    Văn bản đang tắt thì cờ trong DB luôn FALSE, không phản ánh lựa chọn nào, nên phải lấy cờ gốc trong chunks.jsonl.
    """
    if row["manual_search_flag"] is not None:
        return row["manual_search_flag"]
    if row.get("source_search_flag") is not None:  # văn bản nạp qua trang quản trị
        return row["source_search_flag"]
    if row["document_active"]:
        return row["tim_kiem_mac_dinh"]
    return _file_flag(chunks_path, row["chunk_id"])


def split_header(text: str) -> tuple[str, str]:
    """Dòng đầu là tiêu đề do chunk.py dựng ([số hiệu - tên văn bản] Chương | Điều); phần sau là nội dung."""
    header, _, body = text.partition("\n")
    return header, body


def normalize_text(new: str, current: str) -> str:
    """Chuẩn hóa xuống dòng, giữ nguyên câu chữ; từ chối nếu dòng tiêu đề bị đổi hoặc nội dung rỗng."""
    header, body = split_header(new.replace("\r\n", "\n"))
    if header != split_header(current)[0]:
        raise _reject("header_changed", "Không được sửa dòng tiêu đề đầu chunk (số hiệu, Chương, Điều).")
    body = body.strip()
    if not body:
        raise _reject("empty_text", "Nội dung chunk không được để trống.")
    return f"{header}\n{body}"


def plan_fields(row: Mapping[str, Any], change: ChunkChange, choice: bool | None) -> dict[str, Any]:
    """Các cột thực sự đổi (chưa gồm n_tokens và cờ tìm kiếm thực tế). Ném ChunkError nếu vi phạm luật dữ liệu."""
    values = change.values
    wanted = {k: values[k] for k in ("ocr_noisy_table", "hieu_luc", "ap_dung", "bi_sua_doi_boi") if k in values}
    if "text" in values:
        wanted["content"] = normalize_text(values["text"], row["content"])
    hieu_luc = wanted.get("hieu_luc", row["hieu_luc"])
    if hieu_luc == AMENDED:
        if not wanted.get("bi_sua_doi_boi", row["bi_sua_doi_boi"]):
            raise _reject("amended_by_required", "Chunk bị sửa đổi phải ghi số hiệu văn bản sửa đổi.")
    elif wanted.get("bi_sua_doi_boi"):
        raise _reject("amended_by_unexpected", "Chỉ ghi văn bản sửa đổi khi hiệu lực là bị sửa đổi.")
    elif row["bi_sua_doi_boi"]:
        wanted["bi_sua_doi_boi"] = None

    wanted["manual_search_flag"] = values.get("tim_kiem_mac_dinh", choice)
    if wanted["manual_search_flag"] is None:
        raise _reject("search_flag_required", "Văn bản đang tắt và chunk không có trong chunks.jsonl: "
                                              "hãy chọn rõ có cho tìm kiếm khi bật lại hay không.")
    # RULES.md §2: điều khoản đã bị sửa đổi và mẫu biểu không bao giờ vào tìm kiếm mặc định
    if wanted["manual_search_flag"] and hieu_luc == AMENDED:
        raise _reject("amended_not_searchable", "Điều khoản đã bị sửa đổi không được bật tìm kiếm.")
    if wanted["manual_search_flag"] and row["loai_noi_dung"] == TEMPLATE:
        raise _reject("template_not_searchable", "Mẫu biểu không được bật tìm kiếm.")

    changed = {k: v for k, v in wanted.items() if k != "manual_search_flag" and v != row[k]}
    if changed or wanted["manual_search_flag"] != choice:
        changed["manual_search_flag"] = wanted["manual_search_flag"]
    return changed


def _embed(reembedder: Reembedder | None, text: str, change: ChunkChange) -> tuple[int, list[float]]:
    if not change.verified_against_source:
        raise _reject("source_check_required", "Cần xác nhận đã đối chiếu với ảnh hoặc PDF gốc trước khi sửa nội dung.")
    if reembedder is None:
        raise ChunkError(503, "embedder_unavailable", "Bộ tính vector chưa sẵn sàng.")
    try:
        result = reembedder.embed(text, change.allow_over_limit)
    except ReembedBusy:
        raise ChunkError(409, "reembed_busy", "Đang tính lại vector cho một chunk khác, vui lòng thử lại sau.",
                         retry_after=BUSY_RETRY_S) from None
    except ReembedTimeout:
        raise ChunkError(504, "reembed_timeout", f"Tính lại vector quá {reembedder.timeout_s:.0f} giây. "
                                                 "Dữ liệu cũ được giữ nguyên, hãy thử lại sau.") from None
    if result.vector is None:
        raise _reject("over_token_limit", f"Nội dung mới dài {result.n_tokens} token, vượt trần "
                                          f"{reembedder.max_tokens}. Hãy rút gọn hoặc xác nhận vẫn lưu.",
                      n_tokens=result.n_tokens, max_tokens=reembedder.max_tokens)
    return result.n_tokens, result.vector


def _check_version(row: Mapping[str, Any] | None, change: ChunkChange) -> Mapping[str, Any]:
    if row is None:
        raise ChunkError(404, "not_found", "Không tìm thấy chunk.")
    if row["updated_at"] != change.expected_updated_at:
        raise ChunkError(409, "version_conflict", "Chunk vừa được thay đổi ở nơi khác. Hãy tải lại rồi sửa tiếp.")
    return row


def patch_chunk(repo: ChunkRepository, reembedder: Reembedder | None,
                prepare_index: Callable[[Any], Callable[[], None]], chunks_path: str | Path, chunk_id: str,
                change: ChunkChange, actor: Actor) -> PatchResult:
    row = _check_version(repo.get(chunk_id), change)
    explicit = "tim_kiem_mac_dinh" in change.values
    try:
        choice = search_choice(row, chunks_path)
    except admin_service.ChunksFileError:
        if not explicit:
            raise
        choice = None
    fields = plan_fields(row, change, choice)
    if not fields:
        return PatchResult(changed=False, reembedded=False)

    vector = None
    if "content" in fields:
        fields["n_tokens"], vector = _embed(reembedder, fields["content"], change)
        fields["n_chars"] = len(split_header(fields["content"])[1])  # như chunk.py: không tính dòng tiêu đề

    with admin_service.ADMIN_LOCK:
        with repo.transaction() as tx:
            locked = _check_version(tx.lock(chunk_id), change)
            effective = fields["manual_search_flag"] and locked["document_active"]
            before = tx.snapshot(chunk_id)
            tx.update(chunk_id, {**fields, "tim_kiem_mac_dinh": effective}, vector, actor.username)
            after = tx.snapshot(chunk_id)
            if vector is not None:
                after = {**after, "verified_against_source": True}
            tx.audit(actor, AuditEntry("chunk.update", "chunk", chunk_id, before, after))
            install_index = prepare_index(tx.conn)
        install_index()  # sau commit: chỉ mục mới không bao giờ chứa dữ liệu bị hoàn tác
    return PatchResult(changed=True, reembedded=vector is not None)

"""Mô hình request/response: quản trị chunk, audit log, xuất golden set, báo cáo eval, dọn phiên chat."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

TriState = Literal["true", "false", "all"]
HieuLuc = Literal["con_hieu_luc", "bi_sua_doi"]
LoaiNoiDung = Literal["noi_dung", "mau_bieu", "quyet_dinh", "phu_luc", "mo_dau"]
Category = Literal["dieu_khoan_le", "bang_cong_thuc", "tinh_huong", "xung_dot_331_543", "ngoai_pham_vi"]
MAX_TEXT_CHARS = 20_000
MAX_EXPORT = 50
MIN_CLEANUP_DAYS = 7


# ---------------- chunk ----------------

class ChunkRowOut(BaseModel):
    chunk_id: str
    doc_id: str
    so_hieu: str | None
    article: str | None
    article_title: str | None
    khoan: str | None
    part_label: str | None
    page: str | None
    citation: str
    loai_noi_dung: str | None
    n_chars: int | None
    n_tokens: int | None
    hieu_luc: str | None
    tim_kiem_mac_dinh: bool
    ocr_noisy_table: bool
    manual_override: bool
    document_active: bool
    updated_at: datetime
    updated_by: str | None


class ChunkCounts(BaseModel):
    all: int
    searchable: int
    noisy: int
    amended: int
    manual: int


class ChunkListOut(BaseModel):
    rows: list[ChunkRowOut]
    total: int
    counts: ChunkCounts


class ChunkDetailOut(ChunkRowOut):
    doc_title: str | None
    nam: int | None
    chu_de: str | None
    doi_tuong: str | None
    bi_sua_doi_boi: str | None
    ngay_ban_hanh: date | None
    effective_date: date | None
    ap_dung: str | None
    phan: str | None
    chuong: str | None
    muc: str | None
    page_start: int | None
    page_end: int | None
    char_start: int | None
    char_end: int | None
    ocr_corrected: bool
    ocr_fixes: int
    text: str
    search_choice: bool | None  # cờ tìm kiếm khi văn bản đang bật; None = không xác định được
    max_tokens: int


class ChunkPatchIn(BaseModel):
    """Chỉ gửi trường cần đổi. `updated_at` là giá trị đã thấy khi mở chunk, dùng để phát hiện sửa chồng."""

    model_config = ConfigDict(extra="forbid")

    updated_at: AwareDatetime
    text: str | None = Field(None, max_length=MAX_TEXT_CHARS)
    tim_kiem_mac_dinh: bool | None = None
    ocr_noisy_table: bool | None = None
    hieu_luc: HieuLuc | None = None
    ap_dung: str | None = Field(None, max_length=300)
    bi_sua_doi_boi: str | None = Field(None, max_length=100)
    verified_against_source: bool = False
    allow_over_limit: bool = False

    @field_validator("text", "ap_dung", "bi_sua_doi_boi")
    @classmethod
    def _no_nul(cls, value: str | None) -> str | None:
        if value is not None and "\x00" in value:  # PostgreSQL không lưu được NUL trong TEXT
            raise ValueError("Nội dung chứa ký tự không hợp lệ")
        return value

    @field_validator("ap_dung", "bi_sua_doi_boi")
    @classmethod
    def _blank_is_null(cls, value: str | None) -> str | None:
        return (value or "").strip() or None

    @model_validator(mode="after")
    def _required_values(self) -> ChunkPatchIn:
        for name in ("text", "tim_kiem_mac_dinh", "ocr_noisy_table", "hieu_luc"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} không được là null")
        return self

    def values(self) -> dict[str, Any]:
        editable = {"text", "tim_kiem_mac_dinh", "ocr_noisy_table", "hieu_luc", "ap_dung", "bi_sua_doi_boi"}
        return {k: getattr(self, k) for k in self.model_fields_set & editable}


class ChunkPatchOut(BaseModel):
    chunk: ChunkDetailOut
    changed: bool
    reembedded: bool
    bm25_last_synced_at: datetime | None
    bm25_chunk_count: int | None


# ---------------- audit log ----------------

class AuditLogOut(BaseModel):
    id: int
    created_at: datetime
    admin_username: str
    action: str
    target_type: str
    target_id: str | None
    ip_address: str | None
    before_json: dict[str, Any] | None
    after_json: dict[str, Any] | None


class AuditListOut(BaseModel):
    rows: list[AuditLogOut]
    total: int


# ---------------- flywheel ----------------

class ExportGoldenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: int | None = Field(None, ge=1, le=2**63 - 1)
    message_ids: list[int] | None = Field(None, min_length=1, max_length=MAX_EXPORT)
    expected_chunk_ids: list[str] = Field(default_factory=list, max_length=20)
    category: Category
    notes: str | None = Field(None, max_length=1000)

    @model_validator(mode="after")
    def _consistent(self) -> ExportGoldenIn:
        if (self.message_id is None) == (self.message_ids is None):
            raise ValueError("Gửi đúng một trong hai trường message_id hoặc message_ids")
        if any(not 1 <= i < 2**63 for i in self.ids()):
            raise ValueError("message_ids không hợp lệ")
        if self.category == "ngoai_pham_vi" and self.expected_chunk_ids:
            raise ValueError("Câu ngoài phạm vi không có chunk kỳ vọng")
        if self.category != "ngoai_pham_vi" and not self.expected_chunk_ids:
            raise ValueError("Câu trong phạm vi cần ít nhất một chunk kỳ vọng")
        return self

    def ids(self) -> list[int]:
        return list(dict.fromkeys(self.message_ids or [self.message_id]))


class ExportGoldenOut(BaseModel):
    items: list[dict[str, Any]]  # đúng thứ tự và tên trường của eval/golden_set_v2.json
    warnings: list[str]


# ---------------- báo cáo eval ----------------

class EvalReportOut(BaseModel):
    id: str
    title: str
    file: str
    updated_at: datetime
    markdown: str


class EvalReportsOut(BaseModel):
    available: bool
    warning: str | None
    reports: list[EvalReportOut]


# ---------------- phiên chat ----------------

class SessionStatsOut(BaseModel):
    total_sessions: int
    total_messages: int
    older_than_30_days: int
    older_than_90_days: int
    near_limit: int
    near_limit_from: int
    message_limit: int
    oldest_active_at: datetime | None


class CleanupIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    older_than_days: int = Field(90, ge=MIN_CLEANUP_DAYS, le=3650)
    dry_run: bool = True
    expected_sessions: int | None = Field(None, ge=0)

    @model_validator(mode="after")
    def _needs_dry_run_first(self) -> CleanupIn:
        if not self.dry_run and self.expected_sessions is None:
            raise ValueError("Xóa thật cần expected_sessions: số phiên đã thấy khi chạy thử")
        return self


class CleanupOut(BaseModel):
    dry_run: bool
    older_than_days: int
    sessions: int
    messages: int

"""Đọc các báo cáo đánh giá trong `docs/eval/` theo danh sách cố định; không nhận tên file hay đường dẫn từ client."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

logger = logging.getLogger(__name__)

REPORTS = {
    "eval_retrieval_v2": "Truy xuất, golden set v2 (chính thức)",
    "eval_e2e_v2": "Toàn trình, golden set v2 (chính thức)",
    "exp_chunking": "Thí nghiệm cấu hình cắt chunk",
    "eval_retrieval": "Truy xuất, golden set v1 (đối chứng)",
    "eval_multiturn_api": "Hội thoại nhiều lượt",
}
MAX_BYTES = 1_000_000


@dataclass(frozen=True)
class EvalReport:
    id: str
    title: str
    file: str
    updated_at: datetime
    markdown: str


def read_reports(directory: str | Path) -> tuple[list[EvalReport], str | None]:
    """(báo cáo đọc được, cảnh báo). Thiếu thư mục hoặc file thì cảnh báo, không ném lỗi."""
    root = Path(directory).resolve()
    if not root.is_dir():
        return [], "Môi trường này không có thư mục docs/eval nên không hiển thị được báo cáo."
    reports, skipped = [], []
    for report_id, title in REPORTS.items():
        path = (root / f"{report_id}.md").resolve()
        try:
            if path.parent != root:  # liên kết tượng trưng trỏ ra ngoài thư mục
                raise OSError("đường dẫn nằm ngoài thư mục báo cáo")
            stat = path.stat()
            if stat.st_size > MAX_BYTES:
                raise OSError("file quá lớn")
            reports.append(EvalReport(report_id, title, path.name, datetime.fromtimestamp(stat.st_mtime, UTC),
                                      path.read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError) as exc:
            logger.warning("Bỏ qua báo cáo %s: %s", report_id, exc)
            skipped.append(f"{report_id}.md")
    return reports, f"Không đọc được: {', '.join(skipped)}." if skipped else None

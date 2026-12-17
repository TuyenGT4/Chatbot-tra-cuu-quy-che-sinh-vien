"""Fixture dùng chung: cung cấp `chunks.jsonl` cho test kể cả trên bản clone mới.

`dataset_processed/chunks.jsonl` là artifact sinh tự động (không track trong Git). Nếu file chưa có,
fixture `chunks_path` tự chạy `scripts/chunk.py` trên BẢN SAO các đầu vào (metadata, ocr_text, manual_tables)
đặt trong thư mục tạm của pytest. Working tree không bị ghi gì thêm, `git status` giữ nguyên sau khi chạy test.
Nếu không tải được tokenizer BAAI/bge-m3 (máy offline) thì skip kèm lý do, không để test lỗi mơ hồ.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset_processed"
CHUNK_SCRIPT = ROOT / "scripts" / "chunk.py"
CHUNK_INPUTS = ("metadata.json", "ocr_text", "manual_tables")  # đầu vào của chunk.py; phần còn lại là output
TOKENIZER = "BAAI/bge-m3"


def _tokenizer_available() -> str | None:
    """None nếu tokenizer dùng được; ngược lại trả về lý do (để skip)."""
    try:
        from transformers import AutoTokenizer
        AutoTokenizer.from_pretrained(TOKENIZER)
    except Exception as exc:  # noqa: BLE001 - mọi lỗi tải/đọc tokenizer đều quy về "không có tokenizer"
        return f"không tải được tokenizer {TOKENIZER} ({type(exc).__name__}); cần mạng lần đầu hoặc chạy scripts/chunk.py trước"
    return None


@pytest.fixture(scope="session")
def chunks_path(tmp_path_factory) -> Path:
    """Đường dẫn tới chunks.jsonl: dùng bản có sẵn trong dataset_processed/, nếu thiếu thì build vào thư mục tạm."""
    existing = DATASET / "chunks.jsonl"
    if existing.exists():
        return existing
    reason = _tokenizer_available()
    if reason:
        pytest.skip(f"chưa có chunks.jsonl và {reason}")
    base = tmp_path_factory.mktemp("dataset_processed")
    for name in CHUNK_INPUTS:
        src = DATASET / name
        shutil.copytree(src, base / name) if src.is_dir() else shutil.copy2(src, base / name)
    proc = subprocess.run([sys.executable, str(CHUNK_SCRIPT), str(base)], capture_output=True, text=True, cwd=ROOT)
    if proc.returncode != 0:
        pytest.fail(f"scripts/chunk.py lỗi (exit {proc.returncode}):\n{proc.stderr[-2000:]}")
    return base / "chunks.jsonl"

"""Tương thích ngược: mã đã chuyển sang `src/rag/ingestion/text_cleanup.py` để API dùng chung."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from rag.ingestion.text_cleanup import (  # noqa: E402, F401
    FORM_BLANK,
    MIN_TAIL_CHARS,
    OcrFixer,
    collapse_garbage_tokens,
    is_clean_break,
    is_junk_line,
    is_title_continuation,
    normalize_mau_label,
    normalize_phuluc_label,
    presplit_sentences,
    reflow_lines,
    split_units_by_tokens,
)

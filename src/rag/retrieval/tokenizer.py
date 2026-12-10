"""Tokenizer tiếng Việt cho BM25.

- Chữ thường, GIỮ dấu tiếng Việt; tách từ bằng underthesea (từ ghép nối bằng "_").
- Bảo vệ nguyên khối trước khi tách: điểm chữ có dấu cộng (B+, C+, D+, A+) và số hiệu văn bản
  (vd "1835/QĐ-ĐHĐL", "71/NQ-HĐT") — underthesea sẽ tách "B+" thành "B" và "+".
- Bỏ token chỉ gồm dấu câu.
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

# Số hiệu văn bản: số / chữ (có thể kèm -chữ), vd 1835/QĐ-ĐHĐL, 543/QĐ-ĐHĐL, 71/NQ-HĐT.
_SO_HIEU = r"\d+/[^\W\d_]+(?:-[^\W\d_]+)*"
# Điểm chữ có dấu cộng, đứng riêng (không dính chữ cái phía trước).
_GRADE_PLUS = r"(?<![^\W\d_])[A-Da-d]\+"
_PROTECTED = re.compile(f"{_SO_HIEU}|{_GRADE_PLUS}")
_PUNCT_ONLY = re.compile(r"^[\W_]+$")


@lru_cache(maxsize=1)
def _word_tokenize():
    from underthesea import word_tokenize  # import trễ: nạp mô hình một lần

    return word_tokenize


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text).lower()


def _split_words(text: str) -> list[str]:
    if not text.strip():
        return []
    return [w.replace(" ", "_") for w in _word_tokenize()(text)]


def tokenize(text: str) -> list[str]:
    """Trả danh sách token chữ thường; token bảo vệ giữ nguyên dạng (vd 'b+', '1835/qđ-đhđl')."""
    text = _normalize(text)
    tokens: list[str] = []
    pos = 0
    for m in _PROTECTED.finditer(text):
        tokens.extend(_split_words(text[pos:m.start()]))
        tokens.append(m.group(0))
        pos = m.end()
    tokens.extend(_split_words(text[pos:]))
    return [t for t in tokens if t and not _PUNCT_ONLY.match(t)]

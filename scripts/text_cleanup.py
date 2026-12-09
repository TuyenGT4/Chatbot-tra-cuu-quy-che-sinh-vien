"""Hàm làm sạch văn bản OCR dùng chung cho scripts/chunk.py.

- OcrFixer: sửa lỗi dấu OCR theo danh sách cụm từ đã duyệt tay (manual_tables/ocr_fixes.json).
- is_junk_line: nhận diện dòng rác do con dấu / chữ ký / nhiễu scan.
- is_title_continuation: dòng kế là phần tiếp của tên Điều bị xuống dòng.
- normalize_phuluc_label / normalize_mau_label: sửa nhãn Phụ lục / Mẫu số bị OCR đọc sai.
- split_units_by_tokens: tách một chunk quá dài theo ranh giới dòng, giữ header bảng Markdown.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Callable

_VIET_LOWER = set(
    "abcdefghijklmnopqrstuvwxyzđ"
    "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ"
)
_NOISE_SYMBOLS = set("¿¡©®§¬„«»‹›€£¥¢¤†‡⁄^~`ˆ˜{}#@\\<>=$")
_ROMAN_RE = re.compile(r"^[IVXL]{1,5}$")
_LIST_START_RE = re.compile(r"^([a-zđ]\)|[a-zđ]\.\s|\d+[\.\)])")
_MAX_JUNK_LEN = 30
_MIN_REAL_LETTERS = 8
_MAX_NOISE_RATIO = 0.12
_MAX_NOISE_RATIO_NUMERIC = 0.3
_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")
_MAX_TITLE_TAIL = 120


def _nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def _match_case(src: str, repl: str) -> str:
    """Áp kiểu viết hoa của src (HOA TOÀN BỘ / Hoa đầu / thường) cho repl."""
    letters = [c for c in src if c.isalpha()]
    if len(letters) > 1 and all(c.isupper() for c in letters):
        return repl.upper()
    if src[:1].isupper():
        return repl[:1].upper() + repl[1:]
    return repl


class OcrFixer:
    """Sửa lỗi dấu OCR: từ đơn (syllables) trước, cụm từ (phrases) sau; chỉ khớp trọn từ."""

    def __init__(self, rules: dict) -> None:
        self.counts: Counter = Counter()
        self._passes = [self._compile(rules.get("syllables", {})), self._compile(rules.get("phrases", {}))]

    @staticmethod
    def _compile(table: dict) -> list:
        out = []
        for wrong in sorted(table, key=len, reverse=True):
            words = [re.escape(_nfc(w)) for w in wrong.split()]
            pat = re.compile(r"(?<!\w)" + r"\s+".join(words) + r"(?!\w)", re.IGNORECASE)
            out.append((pat, _nfc(wrong), _nfc(table[wrong])))
        return out

    def fix(self, line: str) -> tuple[str, int]:
        total = 0
        for compiled in self._passes:
            for pat, wrong, right in compiled:
                def _sub(m: re.Match, right: str = right) -> str:
                    return _match_case(m.group(0), right)
                line, n = pat.subn(_sub, line)
                if n:
                    self.counts[f"{wrong}→{right}"] += n
                    total += n
        return line, total


def is_junk_line(line: str) -> bool:
    """Dòng ngắn toàn ký hiệu lạ / mảnh chữ do con dấu, chữ ký, nhiễu scan."""
    t = line.strip()
    if not t:
        return True
    if "|" in t or len(t) > _MAX_JUNK_LEN:      # dòng bảng (kể cả bảng OCR nhiễu) luôn giữ
        return False
    if _ROMAN_RE.match(t):
        return False
    if re.fullmatch(r"[xX]{3,}", t):
        return True
    if re.fullmatch(r"[A-Za-zÀ-ỹ]{1,2}", t):
        return True
    if re.fullmatch(r"[\W_]+", t):
        return not re.fullmatch(r"[.…\s]+", t)
    real = sum(1 for c in t if c.lower() in _VIET_LOWER or c in "Ðð")
    noise = sum(1 for c in t if c in _NOISE_SYMBOLS or (c.isalpha() and c.lower() not in _VIET_LOWER and c not in "Ðð"))
    if len(_NUMBER_RE.findall(t)) >= 2:          # dòng có >= 2 con số: thường là hàng bảng điểm/thang điểm
        return noise / len(t) >= _MAX_NOISE_RATIO_NUMERIC
    return noise >= 1 and (real < _MIN_REAL_LETTERS or noise / len(t) >= _MAX_NOISE_RATIO)


_LONG_TOKEN_RE = re.compile(r"\S{%d,}" % 25)
FORM_BLANK = ".........."


def collapse_garbage_tokens(line: str) -> tuple[str, int]:
    """Chuỗi liền >= 25 ký tự (thường là dòng chấm điền mẫu bị OCR thành rác) -> '..........'.

    Âm tiết tiếng Việt ngắn nên không có từ thật dài như vậy; giữ nguyên URL / email.
    """
    replaced = 0

    def _sub(m: re.Match) -> str:
        nonlocal replaced
        tok = m.group(0)
        if "http" in tok or "@" in tok or "www." in tok:
            return tok
        replaced += 1
        return FORM_BLANK

    return _LONG_TOKEN_RE.sub(_sub, line), replaced


def is_title_continuation(title: str, next_line: str) -> bool:
    """Tên Điều chưa kết thúc và dòng kế bắt đầu bằng chữ thường (không phải điểm/khoản)."""
    nxt = next_line.strip()
    if not nxt or len(nxt) > _MAX_TITLE_TAIL:
        return False
    if title.rstrip().endswith((".", ";", ":")):
        return False
    if _LIST_START_RE.match(nxt):
        return False
    return nxt[:1].islower()


def _parse_roman(s: str) -> int | None:
    vals = {"I": 1, "V": 5, "X": 10, "L": 50}
    if not s or any(c not in vals for c in s):
        return None
    tot = 0
    for i, c in enumerate(s):
        v = vals[c]
        tot += -v if i + 1 < len(s) and vals[s[i + 1]] > v else v
    return tot


def _to_roman(n: int) -> str:
    out = ""
    for v, r in ((50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += r
            n -= v
    return out


def normalize_phuluc_label(raw: str, prev: int, prev_roman: bool) -> tuple[str, int, bool]:
    """Nhãn Phụ lục -> (nhãn, số thứ tự, kiểu La Mã?).

    Số / La Mã hợp lệ giữ nguyên; nhãn hỏng (H, HH, Ï...) suy theo thứ tự Phụ lục trước đó.
    """
    raw = _nfc(raw or "").strip()
    if not raw:
        return "", prev, prev_roman
    if raw.isdigit():
        return raw, int(raw), False
    val = _parse_roman(raw)
    if val is not None and _to_roman(val) == raw:
        return raw, val, True
    expected = prev + 1
    roman = prev_roman or prev == 0
    return (_to_roman(expected) if roman else str(expected)), expected, roman


def normalize_mau_label(raw: str, prev: int) -> tuple[str, int, bool]:
    """Nhãn Mẫu số -> (nhãn, số, đã_sửa). '011' ngay sau mẫu 00 -> '01' (OCR thêm ký tự)."""
    digits = raw.replace("I", "1").replace("l", "1")
    if not digits.isdigit():
        return raw, prev + 1, True
    n = int(digits)
    expected = prev + 1
    if n == expected:
        return raw, n, False
    if len(digits) >= 3 and digits[0] == "0":     # nhãn in 2 chữ số, OCR thêm ký tự: '011' -> '01'
        return digits[:2], int(digits[:2]), True
    for width in (2, 1):
        exp_s = f"{expected:0{width}d}"
        if len(digits) > len(exp_s) and digits.startswith(exp_s):
            return exp_s, expected, True
    return raw, n, False


def _is_table_line(text: str) -> bool:
    return text.lstrip().startswith("|")


def _table_header(units: list) -> list:
    """Header bảng Markdown = dòng '|...|' ngay trước dòng phân cách '|---|'."""
    for i in range(len(units) - 1):
        if _is_table_line(units[i][0]) and re.fullmatch(r"\|[\s\-:|]+\|?", units[i + 1][0].strip()):
            return [units[i], units[i + 1]]
    return []


_CLAUSE_START_RE = re.compile(r"^(\d+(\.\d+)*[\.\)]\s|[a-zđ][\)\.]\s|[-–•*+]\s|\|)")
_MIN_FILL = 0.5          # chỉ lùi điểm cắt về đầu khoản/điểm nếu nhóm trước vẫn đầy >= 50% budget
MIN_TAIL_CHARS = 150     # nhóm cuối ngắn hơn mức này: mượn dòng từ nhóm trước


def is_clean_break(prev_text: str, next_text: str) -> bool:
    """Cắt giữa 2 dòng không làm đứt câu: dòng trước kết thúc câu/ý, hoặc dòng sau mở đầu khoản/điểm/dòng bảng."""
    return prev_text.rstrip().endswith((".", ";", ":", "!", "?")) or bool(_CLAUSE_START_RE.match(next_text.strip()))


def _real_chars(group: list) -> int:
    return sum(len(u[0]) for u in group if u[1] is not None)


def split_units_by_tokens(units: list, header: str, count_tokens: Callable[[str], int], budget: int) -> list:
    """Gói các dòng (text, start, end) thành nhóm sao cho header + nhóm <= budget token.

    - Cắt ở ranh giới dòng, ưu tiên chỗ không đứt câu (is_clean_break).
    - Khi cắt giữa bảng Markdown thì lặp lại header bảng (offset None).
    - Nhóm cuối quá ngắn được bù dòng từ nhóm trước.
    - Một dòng đơn lẻ dài hơn budget được giữ nguyên (không cắt ngang câu).
    """
    def size(group: list) -> int:
        return count_tokens(header + "\n" + "\n".join(u[0] for u in group))

    if size(units) <= budget:
        return [units]
    tbl_hdr = _table_header(units)
    repeat = [(u[0], None, None) for u in tbl_hdr]

    def start_group(first: list) -> list:
        in_table = bool(tbl_hdr) and _is_table_line(first[0][0]) and first[0] not in tbl_hdr
        return (repeat if in_table else []) + first

    groups, cur = [], []
    for u in units:
        if not cur or size(cur + [u]) <= budget:
            cur = cur + [u]
            continue
        cut = len(cur)
        if not is_clean_break(cur[-1][0], u[0]):
            for j in range(len(cur) - 1, 0, -1):
                if cur[j][1] is not None and is_clean_break(cur[j - 1][0], cur[j][0]) and size(cur[:j]) >= _MIN_FILL * budget:
                    cut = j
                    break
        groups.append(cur[:cut])
        rest = cur[cut:] + [u]
        nxt = start_group(rest)
        if len(rest) > 1 and size(nxt) > budget:      # phần dư sau điểm cắt + dòng mới vẫn quá dài
            groups.append(start_group(cur[cut:]))
            nxt = start_group([u])
        cur = nxt
    if cur:
        groups.append(cur)
    return _rebalance_tail(groups, size, budget)


def _rebalance_tail(groups: list, size: Callable[[list], int], budget: int) -> list:
    """Nhóm cuối quá ngắn: chuyển dần dòng cuối của nhóm áp chót sang, miễn vẫn <= budget."""
    if len(groups) < 2:
        return groups
    prev, last = list(groups[-2]), list(groups[-1])
    lead = [u for u in last if u[1] is None]          # header bảng lặp (nếu có) giữ ở đầu
    body = [u for u in last if u[1] is not None]
    while _real_chars(body) < MIN_TAIL_CHARS and len([u for u in prev if u[1] is not None]) > 1:
        cand = [prev[-1]] + body
        if size(lead + cand) > budget:
            break
        body, prev = cand, prev[:-1]
    return groups[:-2] + [prev, lead + body]

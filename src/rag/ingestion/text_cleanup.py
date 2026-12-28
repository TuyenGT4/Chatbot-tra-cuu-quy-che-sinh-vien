"""Hàm làm sạch và tách văn bản, dùng chung cho parser (scripts/chunk.py và luồng nạp văn bản của trang quản trị).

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
from collections.abc import Callable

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
    # >= 2 từ tiếng Việt có nghĩa (>=2 chữ cái) -> không phải rác (vd. 'định này./ #')
    words = re.findall(r"[A-Za-zÀ-ỹĐđ]{2,}", t)
    if sum(1 for w in words if sum(c.lower() in _VIET_LOWER or c in "Đð" for c in w) >= 2) >= 2:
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


_LONG_TOKEN_RE = re.compile(r"\S{25,}")
_DOT_LEADER_RE = re.compile(r"[.…]{4,}\S*")   # dòng chấm điền mẫu (+ rác OCR dính đuôi)
_CODE_RE = re.compile(r"[/@]|www\.|\d{1,4}/\d{2,4}")  # URL / số hiệu văn bản / thông tư: KHÔNG gom
FORM_BLANK = ".........."


def collapse_garbage_tokens(line: str) -> tuple[str, int]:
    """Gom rác do OCR về '..........', nhưng GIỮ nhãn trường và số hiệu văn bản.

    1) Dòng chấm điền (>= 4 dấu chấm + rác dính đuôi) -> '..........', giữ nhãn đứng trước
       (vd. 'Số CCCD:.......' -> 'Số CCCD:..........').
    2) Token liền >= 25 ký tự KHÔNG phải URL / email / số hiệu (không chứa '/','@','www.',
       dạng '01/2006') mới coi là rác (âm tiết tiếng Việt ngắn, không dài như vậy).
    """
    n = 0

    line, c1 = _DOT_LEADER_RE.subn(FORM_BLANK, line)
    n += c1

    def _sub(m: re.Match) -> str:
        nonlocal n
        tok = m.group(0)
        if "http" in tok or FORM_BLANK in tok or _CODE_RE.search(tok):
            return tok
        n += 1
        return FORM_BLANK

    return _LONG_TOKEN_RE.sub(_sub, line), n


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


def _table_headers_by_unit(units: list) -> dict:
    """Mỗi dòng bảng -> header của chính bảng đó (nhiều bảng liên tiếp trong một Điều không dùng chung header)."""
    out, hdr = {}, []
    for i, u in enumerate(units):
        if not _is_table_line(u[0]):
            hdr = []
            continue
        if not hdr and i + 1 < len(units) and re.fullmatch(r"\|[\s\-:|]+\|?", units[i + 1][0].strip()):
            hdr = [u, units[i + 1]]
        if hdr:
            out[id(u)] = hdr
    return out


_CLAUSE_START_RE = re.compile(r"^(\d+(\.\d+)*[\.\)]\s|[a-zđ][\)\.]\s|[-–•*+]\s|\|)")
_MIN_FILL = 0.0          # luôn ưu tiên điểm cắt sạch (không đứt câu) gần nhất, kể cả nhóm trước còn ngắn
MIN_TAIL_CHARS = 150     # nhóm cuối ngắn hơn mức này: mượn dòng từ nhóm trước


_GROUP_HEADING_ROW_RE = re.compile(r"^\|\s*[IVX]+\.\s[^|]*(\|\s*)+$")


def is_clean_break(prev_text: str, next_text: str) -> bool:
    """Cắt giữa 2 dòng không làm đứt câu: dòng trước kết thúc câu/ý, hoặc dòng sau mở đầu khoản/điểm/dòng bảng."""
    if _GROUP_HEADING_ROW_RE.match(prev_text.strip()):      # tiêu đề nhóm của bảng (I., II., ...) không được đứng cuối chunk
        return False
    return prev_text.rstrip().endswith((".", ";", ":", "!", "?")) or bool(_CLAUSE_START_RE.match(next_text.strip()))


def _real_chars(group: list) -> int:
    return sum(len(u[0]) for u in group if u[1] is not None)


# Ranh giới câu/mệnh đề: sau . ; : ! ? rồi khoảng trắng (cho cả câu xuống dòng cứng do OCR)
_SENT_SPLIT_RE = re.compile(r"(?<=[.;:!?])\s+(?=\S)")


def reflow_lines(units: list) -> list:
    """Nối các dòng prose bị OCR ngắt cứng giữa câu (prev không kết thúc câu và next không mở khoản/điểm/bảng).

    Trả về dòng logic trọn câu/mệnh đề; offset trỏ [đầu dòng đầu, cuối dòng cuối] trong clean_text.
    Không nối qua dòng bảng, dòng mở đầu khoản/điểm, hay header bảng lặp (offset None).
    """
    out = []
    for u in units:
        txt, start, end = u[0], u[1], u[2]
        if (out and start is not None and out[-1][1] is not None
                and not _is_table_line(out[-1][0]) and not _is_table_line(txt)
                and not is_clean_break(out[-1][0], txt)):
            p = out[-1]
            out[-1] = (p[0].rstrip() + " " + txt.lstrip(), p[1], end)
        else:
            out.append(u)
    return out


def presplit_sentences(units: list) -> list:
    """Tách mỗi dòng dài (không phải dòng bảng) thành các câu, giữ đúng offset ký tự.

    Giúp bộ tách theo token cắt ở cuối câu thay vì giữa câu khi OCR ngắt dòng cứng.
    Offset vẫn trỏ vào clean_text; chỉ chèn '\\n' ở ranh giới câu khi ghép lại body.
    """
    out = []
    for u in units:
        txt, start, end = u[0], u[1], u[2]
        if start is None or _is_table_line(txt) or len(txt) < 60:
            out.append(u)
            continue
        cuts = [m.start() for m in _SENT_SPLIT_RE.finditer(txt)]
        if not cuts:
            out.append(u)
            continue
        prev = 0
        for c in cuts + [len(txt)]:
            piece = txt[prev:c]
            if piece.strip():
                out.append((piece, start + prev, start + c))
            prev = c
    return out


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
    units = presplit_sentences(reflow_lines(units))   # gỡ ngắt dòng cứng rồi cắt theo câu
    hdr_of = _table_headers_by_unit(units)       # id(unit) -> header của đúng bảng chứa dòng đó

    def start_group(first: list) -> list:
        hdr = hdr_of.get(id(first[0]))
        if not hdr or not _is_table_line(first[0][0]) or first[0] in hdr:
            return first
        return [(u[0], None, None) for u in hdr] + first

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

#!/usr/bin/env python3
"""Chunk v2 - văn bản quy chế EPU theo Chương -> Điều -> Khoản (RULES.md §2).

Đọc : <base>/metadata.json, <base>/ocr_text/<doc_id>.txt, <base>/manual_tables/manifest.json
Ghi : <base>/chunks.jsonl, <base>/clean_text/<doc_id>.txt (văn bản sạch, gốc của char_start/char_end),
      <base>/chunks_stats.json, <base>/chunks_preview.md, <base>/chunks_warnings.txt

Quy tắc chính:
- Không gộp chunk qua ranh giới Điều. Điều dài (> MAX_CHARS) mới tách theo khoản.
- Heading Điều phải đúng thứ tự số (chống heading giả do OCR / câu dẫn chiếu).
- Nhãn Chương bị OCR đọc sai (H, HH, IH...) được suy ra theo thứ tự; trừ số in trùng trong bản gốc (manifest).
- Bảng OCR hỏng được thay bằng bảng chép tay từ ảnh scan (manual_tables/), cờ ocr_corrected=true.
- Mỗi chunk có char_start/char_end trỏ vào clean_text/<doc_id>.txt.
v3 (trước embedding):
- Sửa lỗi dấu OCR theo danh sách duyệt tay (manual_tables/ocr_fixes.json), bỏ dòng rác con dấu/chữ ký,
  thay dòng chấm điền mẫu bị OCR thành rác; thống kê ở ocr_cleanup_report.json.
- Ghép tên Điều bị xuống dòng; gộp mảnh chunk quá nhỏ vào mảnh liền kề.
- Mỗi chunk (header + nội dung) <= --max-tokens token theo tokenizer bge-m3 (cùng bộ từ vựng XLM-R với
  multilingual-e5), chừa chỗ cho tiền tố "passage: " của e5.
- Nhãn Phụ lục / Mẫu số bị OCR đọc sai được suy theo thứ tự; chunk_id không còn hậu tố -dupN.
- Gắn cờ chunk bị văn bản khác sửa đổi (manifest.sua_doi_boi), mẫu biểu, văn bản không tìm kiếm mặc định.

Chạy: uv run python scripts/chunk.py dataset_processed [--max-tokens 480] [--tokenizer BAAI/bge-m3]
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from text_cleanup import (  # noqa: E402
    OcrFixer,
    collapse_garbage_tokens,
    is_junk_line,
    is_title_continuation,
    normalize_mau_label,
    normalize_phuluc_label,
    split_units_by_tokens,
)

BASE = OCR = MAN = CLEAN = ""  # gán trong main() từ tham số dòng lệnh
MAX_CHARS = 1600      # Điều dài hơn mức này thì tách theo khoản
MAX_TABLE = 2400      # bảng chép tay: tối đa ký tự mỗi chunk (tách theo nhóm dòng, lặp header)
MAX_TOKENS = 480      # mặc định; 512 (e5) - tiền tố "passage: " - dư phòng
MIN_PART_CHARS = 150  # mảnh nhỏ hơn mức này được gộp vào mảnh liền kề cùng Điều (nếu vẫn <= MAX_TOKENS)
FORM_MIN_BLANKS = 3   # >= 3 dòng chấm điền "........" => mẫu biểu

PAGE_RE = re.compile(r"^=====\s*PAGE\s+(\d+)\s*=====\s*$")
DIEU_RE = re.compile(r"^\s*[ĐD]i[êeéèẻẽẹềếểễệ]u\s+(\d{1,3})\s*[\.\:,]*\s+(\S.*)$")
CHUONG_RE = re.compile(r"^\s*(?:CHƯƠNG|Chương)\s*([IVXLYÏHĨỊ1]*)\s*$", re.IGNORECASE)
PHULUC_RE = re.compile(r"^\s*(PHỤ LỤC|Phụ lục)\s*([0-9IVXHÏĨ]{0,4})\s*[:;\.]?\s*$")
MAU_RE = re.compile(r"^\s*(Mẫu\s*số|Mẫu\s*sô|Mẫu)\s*([0-9Il]{1,3})\s*[!:;\.]?\s*$", re.IGNORECASE)
KHOAN_RE = re.compile(r"^\s*(\d{1,2})\s*[\.,]\s+(\S.*)$")
SUBMUC_RE = re.compile(r"^\s*Mục\s+([0-9Il]{1,3})\s*[-–:]\s*(.+)$")
MUC_RE = re.compile(r"^\s*(\d)\s*\.\s+(\S.{3,})$")
NOINHAN_RE = re.compile(r"^\s*N[ơởo]{1,2}i?\s*nh[aậ]n\b", re.IGNORECASE)  # gồm cả OCR 'Nởơi nhận'
BM_CODE_RE = re.compile(r"^\s*BM\.\d")   # mã biểu mẫu (BM.05.CTSV.02): mốc dừng khối Nơi nhận
PAGENUM_RE = re.compile(r"^\s*[\(\[]?\d{1,2}[\)\]]?\s*$")
ROMAN = {"I": 1, "V": 5, "X": 10}


def nfc(s):
    return unicodedata.normalize("NFC", s)


def to_roman(n):
    out = ""
    for v, r in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += r; n -= v
    return out


def parse_roman(s):
    """'Ï' -> 'I'; trả None nếu không phải số La Mã hợp lệ."""
    s = nfc(s).upper().replace("Ï", "I")
    if not s or any(c not in ROMAN for c in s):
        return None
    tot = 0
    for i, c in enumerate(s):
        v = ROMAN[c]
        tot += -v if i + 1 < len(s) and ROMAN[s[i + 1]] > v else v
    return tot if to_roman(tot) == s else None


def is_upperish(s):
    letters = [c for c in s if c.isalpha()]
    return len(letters) >= 3 and sum(c.isupper() for c in letters) / len(letters) >= 0.7


def load_lines(path, strip_res, fixer, report):
    """[(page, text)] bỏ marker trang, số trang rò rỉ, header lặp, dòng rác; sửa lỗi dấu OCR.

    report: dict của văn bản, ghi lại dòng rác đã bỏ, số chuỗi rác đã thay, dòng đã sửa dấu.
    """
    out, page, first = [], 1, True
    with open(path, encoding="utf-8") as fh:
        raw_lines = fh.readlines()
    for raw in raw_lines:
        line = nfc(raw.rstrip("\n"))
        m = PAGE_RE.match(line)
        if m:
            page = int(m.group(1)); first = True
            out.append(("PAGE", page)); continue
        if not line.strip():
            continue
        if first:
            first = False
            if PAGENUM_RE.match(line) or len(line.strip()) <= 2:
                continue                       # số trang / nhiễu ở đầu trang
        if any(re.search(p, line) for p in strip_res):
            continue
        line = line.strip()
        line, n_blank = collapse_garbage_tokens(line)
        report["chuoi_rac_thay_bang_dong_cham"] += n_blank
        structural = any(r.match(line) for r in (CHUONG_RE, PHULUC_RE, MAU_RE, DIEU_RE, SUBMUC_RE))
        if not structural and is_junk_line(line):
            report["dong_rac_da_bo"].append(f"p{page}: {line}")
            continue
        line, n_fix = fixer.fix(line)
        if n_fix:
            report["fixed_lines"][line] = report["fixed_lines"].get(line, 0) + n_fix
        out.append((page, line))
    return out


def apply_patches(items, doc_id, patches):
    """Thay vùng OCR hỏng bằng bảng chép tay. Trả list item; item đặc biệt: ('MANUAL', block)."""
    for p in [p for p in patches if p["doc_id"] == doc_id]:
        s_re = re.compile(p["start_re"])
        e_re = re.compile(p["end_re"]) if p.get("end_re") else None
        s = next((i for i, it in enumerate(items) if it[0] not in ("PAGE", "MANUAL") and s_re.match(it[1])), None)
        if s is None:
            raise SystemExit(f"patch {doc_id}: không thấy start_re {p['start_re']}")
        if e_re is None:                       # không có end_re: vùng thay kéo dài tới hết văn bản
            e = len(items)
        else:
            e = next((i for i in range(s + 1, len(items))
                      if items[i][0] not in ("PAGE", "MANUAL") and e_re.match(items[i][1])), None)
        if e is None:
            raise SystemExit(f"patch {doc_id}: không thấy end_re {p['end_re']}")
        a = s if p.get("start_inclusive", True) else s + 1
        cur_page = next((items[i][1] for i in range(a - 1, -1, -1) if items[i][0] == "PAGE"), 1)
        last_pg = [it[1] for it in items[a:e] if it[0] == "PAGE"]
        repl = []
        for b in p["blocks"]:
            txt = open(os.path.join(MAN, b["file"]), encoding="utf-8").read()
            txt = "\n".join(l for l in txt.split("\n") if not l.startswith("<!--")).strip()
            repl.append(("MANUAL", dict(b, text=nfc(txt))))
        tail = [("PAGE", last_pg[-1])] if last_pg else []
        items = items[:a] + repl + tail + items[e:]
    return items


def pack_units(units, limit):
    """units: [(text, start, end)] -> list các nhóm unit, mỗi nhóm <= limit (unit lớn hơn vẫn giữ nguyên)."""
    groups, cur, size = [], [], 0
    for u in units:
        ln = len(u[0]) + 1
        if cur and size + ln > limit:
            groups.append(cur); cur, size = [], 0
        cur.append(u); size += ln
    if cur:
        groups.append(cur)
    return groups


def split_by_khoan(units):
    """Điều dài: cắt ở dòng mở đầu khoản (số khoản tuần tự). Trả [(khoan_lo, khoan_hi, [units])]."""
    blocks, cur, last = [], [], 0
    cur_k = None
    for u in units:
        m = KHOAN_RE.match(u[0])
        if m and len(u[0]) < 400 and int(m.group(1)) in (last + 1, last + 2):
            if cur:
                blocks.append((cur_k, cur))
            cur, cur_k, last = [u], int(m.group(1)), int(m.group(1))
        else:
            cur.append(u)
    if cur:
        blocks.append((cur_k, cur))
    # gộp khoản nhỏ tới MAX_CHARS
    merged, buf, lo, hi, size = [], [], None, None, 0
    for k, us in blocks:
        sz = sum(len(x[0]) + 1 for x in us)
        if buf and size + sz > MAX_CHARS:
            merged.append((lo, hi, buf)); buf, lo, hi, size = [], None, None, 0
        buf += us; size += sz
        if k is not None:
            lo = k if lo is None else lo
            hi = k
    if buf:
        merged.append((lo, hi, buf))
    # Khoản dài để nguyên 1 phần; bộ tách theo token (clean break + presplit) sẽ chẻ đúng ranh giới câu
    return [(lo, hi, us) for lo, hi, us in merged]


def idx_next_is_table(paras, p):
    i = paras.index(p)
    return any(q.startswith("|") for q in paras[i + 1:i + 3])


def split_manual(text):
    """Bảng chép tay -> list (text_chunk, row_label). Tách theo nhóm dòng bậc 1, lặp header bảng."""
    paras = [p for p in text.split("\n\n") if p.strip()]
    pieces, pend = [], []          # pend: đoạn tiêu đề ngắn đứng trước bảng
    for p in paras:
        lines = p.split("\n")
        if lines[0].startswith("|") and len(p) > MAX_TABLE:
            hdr = lines[:2]
            rows = lines[2:]
            groups, cur = [], []
            for r in rows:
                first = r.split("|")[1].strip() if r.count("|") > 1 else ""
                only_heading = len(cur) == 1 and GROUP_HEADING_RE.match(cur[0].split("|")[1].strip())
                if cur and ((re.fullmatch(r"\d+", first) and not only_heading) or GROUP_HEADING_RE.match(first)):
                    groups.append(cur); cur = []      # dòng tiêu đề nhóm (I., II., ...) luôn mở nhóm mới, đi liền hàng dữ liệu sau nó
                cur.append(r)
            if cur:
                groups.append(cur)
            pre = "\n".join(pend); pend = []
            packed, buf, size = [], [], 0
            for g in groups:
                gl = sum(len(x) + 1 for x in g)
                if buf and size + gl > MAX_TABLE - len("\n".join(hdr)):
                    packed.append(buf); buf, size = [], 0
                buf += g; size += gl
            if buf:
                packed.append(buf)
            if len(packed) > 1 and sum(len(x) + 1 for x in packed[-1]) < MAX_TABLE * 0.4 \
                    and sum(len(x) + 1 for x in packed[-1] + packed[-2]) < MAX_TABLE * 1.3:
                packed[-2] = packed[-2] + packed[-1]; packed.pop()
            for i, pk in enumerate(packed):
                body = "\n".join(hdr + pk)
                if i == 0 and pre:
                    body = pre + "\n" + body
                cells = [r.split("|")[1].strip() for r in pk if r.count("|") > 1 and r.split("|")[1].strip()]
                firstc, lastc = (cells[0], cells[-1]) if cells else ("", "")
                pieces.append((body, f"dòng {firstc}–{lastc}" if firstc != lastc else f"dòng {firstc}"))
        elif not lines[0].startswith("|") and len(p) < 400 and idx_next_is_table(paras, p):
            pend.append(p)
        else:
            pre = "\n".join(pend); pend = []
            pieces.append(((pre + "\n" if pre else "") + p, None))
    if pend:
        pieces.append(("\n".join(pend), None))
    # gộp mảnh nhỏ liền kề (không phải mảnh bảng đã tách) cho gọn
    if len(pieces) > 1 and len(pieces[-1][0]) < 200 and pieces[-1][1] is None:
        t, l = pieces.pop(); pieces[-1] = (pieces[-1][0] + "\n" + t, pieces[-1][1])
    out = []
    for txt, lab in pieces:
        if out and lab is None and out[-1][1] is None and len(out[-1][0]) + len(txt) < MAX_TABLE:
            out[-1] = (out[-1][0] + "\n" + txt, None)
        else:
            out.append((txt, lab))
    return out


GROUP_HEADING_RE = re.compile(r"^[IVX]+\.\s")
SEPARATOR_RE = re.compile(r"^\|[\s\-:|]+\|?$")
KHOAN_LAB_RE = re.compile(r"^Khoản (\d+)(?:-(\d+))?$")
FORM_BLANK_RE = re.compile(r"\.{8,}|…{3,}")


def khoan_label(lo, hi):
    if lo is None:
        return None
    return f"Khoản {lo}" if lo == hi else f"Khoản {lo}-{hi}"


def merge_labels(a, b):
    """Nhãn của 2 mảnh liền kề sau khi gộp: khoản -> dải khoản; còn lại giữ nhãn có giá trị."""
    if not a or not b or a == b:
        return a or b
    ma, mb = KHOAN_LAB_RE.match(a), KHOAN_LAB_RE.match(b)
    if ma and mb:
        return khoan_label(int(ma.group(1)), int(mb.group(2) or mb.group(1)))
    return f"{a}; {b}"


def manual_units(txt, full, base):
    """Mảnh bảng chép tay -> units có offset trong clean_text; dòng header lặp / phân cách bảng: offset None."""
    out, cursor = [], 0
    for line in txt.split("\n"):
        pos = -1 if SEPARATOR_RE.match(line.strip()) else full.find(line, cursor)
        if pos < 0:
            out.append((line, None, None))
            continue
        out.append((line, base + pos, base + pos + len(line)))
        cursor = pos + len(line)
    if all(u[1] is None for u in out):
        pos = max(full.find(out[0][0]), 0)
        out[0] = (out[0][0], base + pos, base + pos + len(out[0][0]))
    return out


def body_chars(units):
    return sum(len(u[0]) for u in units if u[1] is not None)


def fit_parts(parts, ctx, count_tokens, budget):
    """Tách mảnh vượt budget token (theo dòng, lặp header bảng) rồi gộp mảnh quá nhỏ vào mảnh trước."""
    def head(lab):
        return ctx + (f" | {lab}" if lab else "")

    split = [(lab, g) for lab, us in parts for g in split_units_by_tokens(us, head(lab), count_tokens, budget)]
    out = []
    for lab, us in split:
        if out and (body_chars(out[-1][1]) < MIN_PART_CHARS or body_chars(us) < MIN_PART_CHARS):
            lead = 0
            while lead < len(us) and us[lead][1] is None:   # bỏ header bảng lặp khi nối liền
                lead += 1
            m_lab, m_us = merge_labels(out[-1][0], lab), out[-1][1] + us[lead:]
            if count_tokens(head(m_lab) + "\n" + "\n".join(u[0] for u in m_us)) <= budget:
                out[-1] = (m_lab, m_us)
                continue
        out.append((lab, us))
    return out


def content_type(sg, art, body):
    if art.startswith("Mẫu"):
        return "mau_bieu"
    if sg["kind"] == "mo_dau":
        return "mo_dau"
    if sg["phan"] == "phu_luc":
        blanks = sum(1 for ln in body.split("\n") if FORM_BLANK_RE.search(ln))
        return "mau_bieu" if blanks >= FORM_MIN_BLANKS else "phu_luc"
    return "quyet_dinh" if sg["phan"] == "quyet_dinh" else "noi_dung"


def disambiguate_ids(chunks):
    """Nhiều đoạn khác nhau cùng một id gốc (vd. 'Phụ lục' không số): thêm '-tr<trang bắt đầu>'."""
    segs_by_base = {}
    for c in chunks:
        base = c["chunk_id"][: len(c["chunk_id"]) - len(c["_suffix"])] if c["_suffix"] else c["chunk_id"]
        segs_by_base.setdefault(base, {}).setdefault(c["_seg"], c["page_start"])
    rename = {}
    for base, segs in segs_by_base.items():
        if len(segs) < 2:
            continue
        used = Counter()
        for seg, page in segs.items():
            used[page] += 1
            rename[seg] = f"{base}-tr{page}" + (chr(ord("a") + used[page] - 1) if used[page] > 1 else "")
    out = []
    for c in chunks:
        new = {k: v for k, v in c.items() if k not in ("_seg", "_suffix")}
        if c["_seg"] in rename:
            new["chunk_id"] = rename[c["_seg"]] + c["_suffix"]
        out.append(new)
    return out


def parse_args(argv):
    ap = argparse.ArgumentParser(description="Chunk văn bản quy chế EPU (v3)")
    ap.add_argument("base", help="thư mục dataset_processed")
    ap.add_argument("--max-tokens", type=int, default=MAX_TOKENS, help="giới hạn token mỗi chunk (header + nội dung)")
    ap.add_argument("--tokenizer", default="BAAI/bge-m3", help="tên/đường dẫn tokenizer HuggingFace dùng để đếm token")
    return ap.parse_args(argv)


def load_token_counter(name):
    """Hàm đếm token theo tokenizer thật của mô hình embedding (có token đặc biệt)."""
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(name)
    tok.model_max_length = 10 ** 6          # chỉ đếm, không cắt; tắt cảnh báo độ dài
    return lambda text: len(tok(text, add_special_tokens=True)["input_ids"])


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def main(argv=None):
    global BASE, OCR, MAN, CLEAN
    args = parse_args(sys.argv[1:] if argv is None else argv)
    BASE = args.base
    OCR, MAN, CLEAN = (os.path.join(BASE, x) for x in ("ocr_text", "manual_tables", "clean_text"))
    count_tokens = load_token_counter(args.tokenizer)
    budget = args.max_tokens
    meta = load_json(os.path.join(BASE, "metadata.json"))
    man = load_json(os.path.join(MAN, "manifest.json"))
    fixer = OcrFixer(load_json(os.path.join(MAN, "ocr_fixes.json")))
    os.makedirs(CLEAN, exist_ok=True)
    chunks, warnings = [], []
    cleanup_report = {}

    for d in meta["van_ban"]:
        doc_id = d["doc_id"]
        rep = cleanup_report[doc_id] = {"dong_rac_da_bo": [], "chuoi_rac_thay_bang_dong_cham": 0, "fixed_lines": {}}
        items = load_lines(os.path.join(OCR, doc_id + ".txt"), man["strip_re"].get(doc_id, []), fixer, rep)
        items = apply_patches(items, doc_id, man["patches"])
        sua_doi = {a: s for s in man.get("sua_doi_boi", {}).get(doc_id, []) for a in s["articles"]}
        pl_num, pl_roman, mau_num = 0, False, 0
        muc_re = re.compile(man["muc_start_re"][doc_id]) if doc_id in man["muc_start_re"] else None
        keep_print = set(man["chuong_giu_nguyen_theo_ban_in"].get(doc_id, []))
        title_muc = doc_id in man["muc_titlecase_reset_per_chuong"]
        dup_dieu_ok = set(man["dieu_trung_so_ban_in"].get(doc_id, []))

        # ---- 1) dựng văn bản sạch + danh sách dòng có offset ----
        doc_text, pos = [], 0
        def emit(text, doc_text=doc_text):  # bind: doc_text là list riêng của từng văn bản (chỉ append)
            nonlocal pos
            s = pos; doc_text.append(text); pos += len(text) + 1
            return (text, s, s + len(text))

        segs = []                 # mỗi seg: dict(...)
        cur = None
        page = 1
        phan_idx = 1              # 1: quyết định; 2+: văn bản kèm theo
        last_dieu, last_muc, muc_mode = 0, 0, False
        dieu_chuong_cnt = 0
        chuong_no, chuong_title, chuong_prev, chuong_cnt = None, None, 0, 0
        in_phuluc = False
        pl_count, skip_noinhan = 0, False
        sub_muc = None
        pending_title_for = None   # seg cần lấy dòng tiêu đề kế tiếp (chương / phụ lục)
        preamble = dict(kind="mo_dau", phan="quyet_dinh", chuong=None, article="Phần mở đầu", title="", khoan=None,
                        page_start=1, page_end=1, units=[], manual=False)
        cur = preamble

        def close(segs=segs):  # bind: segs là list riêng của từng văn bản (chỉ append)
            nonlocal cur
            if cur is not None and (cur["units"] or cur.get("heading_in_body") or (cur["kind"] == "phuluc" and cur.get("head"))):
                segs.append(cur)
            cur = None

        def phan_code(phan_idx):  # nhận phan_idx làm tham số vì biến này đổi sau khi định nghĩa hàm
            return "quyet_dinh" if phan_idx == 1 else "van_ban_kem_theo"

        idx = 0
        while idx < len(items):
            pg, ln = items[idx]; idx += 1
            if pg == "PAGE":
                page = ln
                skip_noinhan = False      # khối 'Nơi nhận' kết thúc ở ranh giới trang, không nuốt biểu mẫu trang sau
                if cur is not None:
                    cur["page_end"] = max(cur["page_end"], page)
                continue
            if pg == "MANUAL":
                blk = ln
                if blk["kind"] == "inline":
                    # bảng chép tay chèn giữa Điều: tách thành từng dòng (offset riêng) để có thể cắt theo token
                    u = emit(blk["text"])
                    off = u[1]
                    for line in blk["text"].split("\n"):
                        if line.strip():
                            cur["units"].append((line, off, off + len(line), True))
                        off += len(line) + 1
                    cur["page_end"] = max(cur["page_end"], blk["page_end"])
                    cur["ocr_corrected"] = True
                else:
                    close()
                    in_phuluc = blk["label"].startswith("Phụ lục")
                    if in_phuluc:      # nhãn Phụ lục OCR hỏng kế tiếp phải suy theo Phụ lục chép tay này
                        _, pl_num, pl_roman = normalize_phuluc_label(blk["label"].split(" ", 2)[-1], pl_num, pl_roman)
                    u = emit(blk["text"])
                    cur = dict(kind="manual", phan=blk["phan"] if "phan" in blk else phan_code(phan_idx),
                               chuong=None, article=blk["label"], title=blk["title"], khoan=None,
                               page_start=blk["page_start"], page_end=blk["page_end"], units=[u],
                               manual=True, ocr_corrected=True)
                    page = blk["page_end"]
                    if blk["label"].startswith("Mục "):
                        last_muc = int(blk["label"].split()[1])
                    close()
                    cur = dict(kind="body", phan=phan_code(phan_idx), chuong=None, article=None, title="", khoan=None,
                               page_start=page, page_end=page, units=[], manual=False)
                    cur_dummy = True
                continue
            page_here = page
            # ---- Nơi nhận / chữ ký: bỏ tới heading kế ----
            if NOINHAN_RE.match(ln):
                skip_noinhan = True; continue
            if skip_noinhan and BM_CODE_RE.match(ln):
                skip_noinhan = False      # gặp mã biểu mẫu mới -> dừng bỏ khối Nơi nhận
            cm = CHUONG_RE.match(ln)
            if cm and not in_phuluc:
                # cần dòng tiêu đề viết hoa theo sau thì mới là heading chương
                nxt = next((items[j][1] for j in range(idx, min(idx + 3, len(items))) if items[j][0] not in ("PAGE", "MANUAL")), "")
                if is_upperish(nxt):
                    skip_noinhan = False
                    close()
                    chuong_cnt += 1
                    raw = cm.group(1)
                    val = parse_roman(raw) if raw else None
                    exp = chuong_prev + 1
                    flag = None
                    if chuong_cnt in keep_print and val:
                        use = val; flag = f"số chương in trùng/lệch trong bản gốc (OCR đọc '{raw}')"
                    else:
                        use = exp
                        if val != exp:
                            flag = f"nhãn chương OCR '{raw}' sửa theo thứ tự thành {to_roman(exp)}"
                    if flag:
                        warnings.append(f"{doc_id} p{page_here}: {flag}")
                    chuong_prev = use
                    sub_muc = None
                    if title_muc:
                        last_muc = 0
                    if phan_idx == 1 and last_dieu >= 1:
                        phan_idx = 2; last_dieu = 0
                    chuong_no = to_roman(use) if not (chuong_cnt in keep_print and val) else to_roman(val)
                    chuong_title = None
                    # gom tiêu đề (1-3 dòng viết hoa)
                    tl = []
                    while idx < len(items) and items[idx][0] not in ("PAGE", "MANUAL") and is_upperish(items[idx][1]) and len(tl) < 3 \
                            and not DIEU_RE.match(items[idx][1]) and not SUBMUC_RE.match(items[idx][1]):
                        tl.append(items[idx][1]); idx += 1
                    chuong_title = " ".join(tl)
                    cur = dict(kind="chuong", head=[emit(ln)] + [emit(t) for t in tl], phan=phan_code(phan_idx), chuong=f"Chương {chuong_no} - {chuong_title}",
                               article=f"Chương {chuong_no}", title=chuong_title, khoan=None,
                               page_start=page_here, page_end=page_here, units=[], manual=False, flag=flag)
                    continue
            sm = SUBMUC_RE.match(ln) if (chuong_no and not in_phuluc and not muc_mode and phan_idx >= 2) else None
            if sm and is_upperish(sm.group(2)):
                digits = re.sub(r"\D", "", sm.group(1))
                if digits:
                    skip_noinhan = False
                    close()
                    tl = [sm.group(2).strip()]
                    while idx < len(items) and items[idx][0] not in ("PAGE", "MANUAL") and is_upperish(items[idx][1]) and len(tl) < 3 \
                            and not DIEU_RE.match(items[idx][1]) and not SUBMUC_RE.match(items[idx][1]) and not CHUONG_RE.match(items[idx][1]):
                        tl.append(items[idx][1]); idx += 1
                    sub_muc = f"Mục {int(digits[-1]) if len(digits)>1 and digits[0] in '1' and False else int(digits[0])} - " + " ".join(tl)
                    cur = dict(kind="body", phan=phan_code(phan_idx), chuong=None, article=None, title="", khoan=None,
                               page_start=page_here, page_end=page_here, units=[], manual=False, head=[emit(ln)] + [emit(t) for t in tl[1:]])
                    continue
            pm = PHULUC_RE.match(ln)
            mm = MAU_RE.match(ln) if (in_phuluc or phan_idx >= 2 or last_dieu) else None
            if pm or mm:
                skip_noinhan = False
                close()
                in_phuluc = True
                pl_count += 1
                if pm:
                    raw_pl = pm.group(2) or ""
                    pl_lab, pl_num, pl_roman = normalize_phuluc_label(raw_pl, pl_num, pl_roman)
                    if raw_pl and pl_lab != raw_pl:
                        warnings.append(f"{doc_id} p{page_here}: nhãn Phụ lục OCR '{raw_pl}' sửa theo thứ tự thành {pl_lab}")
                    lab = "Phụ lục" + (f" {pl_lab}" if pl_lab else "")
                else:
                    mau_lab, mau_num, mau_fixed = normalize_mau_label(mm.group(2), mau_num)
                    if mau_fixed:
                        warnings.append(f"{doc_id} p{page_here}: nhãn Mẫu số OCR '{mm.group(2)}' sửa theo thứ tự thành {mau_lab}")
                    lab = f"Mẫu số {mau_lab}"
                tl = []
                while idx < len(items) and items[idx][0] not in ("PAGE", "MANUAL") and is_upperish(items[idx][1]) and len(tl) < 2 \
                        and not PHULUC_RE.match(items[idx][1]):
                    tl.append(items[idx][1]); idx += 1
                cur = dict(kind="phuluc", head=[emit(ln)] + [emit(t) for t in tl], phan="phu_luc", chuong=None, article=lab, title=" ".join(tl), khoan=None,
                           page_start=page_here, page_end=page_here, units=[], manual=False, n_pl=pl_count)
                continue
            if muc_re is not None and not muc_mode and muc_re.match(ln):
                muc_mode = True; phan_idx = 2
                last_dieu = 0
            if muc_mode and not in_phuluc:
                mu = MUC_RE.match(ln)
                ok_title = (len(mu.group(2)) <= 90 and not mu.group(2).rstrip().endswith((".", ";", ",")) and mu.group(2)[:1].isupper()) if (mu and title_muc) \
                    else bool(mu and is_upperish(mu.group(2)) and not any(c.islower() for c in mu.group(2)))
                if mu and int(mu.group(1)) == last_muc + 1 and ok_title:
                    skip_noinhan = False
                    close()
                    last_muc = int(mu.group(1))
                    cur = dict(kind="muc", head=[emit(ln)], phan="van_ban_kem_theo", chuong=(f"Chương {chuong_no} - {chuong_title}" if chuong_no else None),
                               chuong_no=chuong_no, article=(f"Chương {chuong_no}, Mục {last_muc}" if title_muc and chuong_no else f"Mục {last_muc}"),
                               title=mu.group(2).strip(), khoan=None, page_start=page_here, page_end=page_here,
                               units=[], manual=False)
                    continue
            dm = DIEU_RE.match(ln) if not (in_phuluc or muc_mode) else None
            if dm and dm.group(2)[:1].isupper():
                n = int(dm.group(1))
                ok = False
                if n == last_dieu + 1 or n == last_dieu + 2 and last_dieu >= 1 or (last_dieu == 0 and n <= 2):
                    ok = True
                elif n == 1 and last_dieu >= 2:
                    phan_idx += 1; last_dieu = 0; ok = True
                elif n == last_dieu and n in dup_dieu_ok and chuong_cnt > dieu_chuong_cnt:
                    ok = True
                    warnings.append(f"{doc_id} p{page_here}: Điều {n} in trùng số trong bản gốc (đã đối chiếu), giữ nguyên")
                if ok:
                    if n > last_dieu + 1 and last_dieu >= 1:
                        warnings.append(f"{doc_id} p{page_here}: nhảy từ Điều {last_dieu} sang Điều {n} (có thể thiếu heading)")
                    skip_noinhan = False
                    close()
                    last_dieu = n
                    ttl = dm.group(2).strip()
                    heads = [emit(ln)]
                    # tên Điều bị xuống dòng: dòng kế bắt đầu chữ thường -> ghép vào tên
                    if phan_idx >= 2 and idx < len(items) and items[idx][0] not in ("PAGE", "MANUAL") \
                            and is_title_continuation(ttl, items[idx][1]):
                        ttl = f"{ttl} {items[idx][1].strip()}"
                        heads.append(emit(items[idx][1])); idx += 1
                    ttl = re.sub(r"[\s'\"’”:;\-–]+$", "", ttl).rstrip(".")   # bỏ đuôi rác OCR ('' : - :) ở tên Điều
                    long_title = (phan_idx == 1) or len(ttl) > 120
                    cur = dict(kind="dieu", head=heads, sub_muc=sub_muc, heading_in_body=long_title, phan=phan_code(phan_idx), chuong=(f"Chương {chuong_no} - {chuong_title}" if chuong_no and phan_idx >= 2 else None),
                               article=f"Điều {n}", title=("" if long_title else ttl), khoan=None,
                               page_start=page_here, page_end=page_here, units=[], manual=False, dieu_no=n)
                    continue
                else:
                    warnings.append(f"{doc_id} p{page_here}: bỏ qua heading giả '{ln[:50]}' (số {n}, kỳ vọng {last_dieu + 1})")
            if skip_noinhan:
                continue
            if cur is None:
                cur = dict(kind="body", phan=phan_code(phan_idx), chuong=None, article=None, title="", khoan=None,
                           page_start=page_here, page_end=page_here, units=[], manual=False)
            cur["units"].append(emit(ln))
            cur["page_end"] = max(cur["page_end"], page_here)
        close()

        open(os.path.join(CLEAN, doc_id + ".txt"), "w", encoding="utf-8").write("\n".join(doc_text) + "\n")

        # ---- 2) segs -> chunks ----
        ctx_doc = f"[{d['so_hieu']} - {d['tieu_de']}]"
        pl_seen = Counter()
        def body_len(sg):
            return sum(len(u[0]) + 1 for u in sg["units"])
        merged, i = [], 0
        while i < len(segs):
            sg = segs[i]
            if sg["kind"] == "phuluc" and merged and merged[-1]["kind"] == "phuluc" and not merged[-1].get("manual"):
                # đoạn mục lục các mẫu: >= 4 mẫu ngắn liên tiếp gộp vào Phụ lục đứng trước
                j = i
                while j < len(segs) and segs[j]["kind"] == "phuluc" and body_len(segs[j]) < 500:
                    j += 1
                run = segs[i:j]
                if len(run) >= 4 or (body_len(sg) < 250):
                    take = run if len(run) >= 4 else [sg]
                    for r in take:
                        merged[-1]["units"] += r["head"] + r["units"]
                        merged[-1]["page_end"] = max(merged[-1]["page_end"], r["page_end"])
                    i += len(take); continue
            merged.append(sg); i += 1
        segs = merged
        for seg_no, sg in enumerate(segs):
            units = sg["units"]
            if sg.get("heading_in_body"):
                units = sg["head"] + units
            if not units and not (sg["kind"] == "phuluc" and sg.get("head")):
                continue
            if not units:
                units = sg["head"]
            if sg["kind"] == "mo_dau" and sum(len(u[0]) for u in units) < 150:
                continue
            art = sg["article"] or "Nội dung khác"
            code = {"quyet_dinh": "qd", "van_ban_kem_theo": "vb", "phu_luc": "pl"}[sg["phan"]]
            if sg["kind"] == "dieu":
                cid = f"{doc_id}#{code}-d{sg['dieu_no']}"
            elif sg["kind"] == "muc":
                cid = f"{doc_id}#{code}-" + (f"c{sg['chuong_no']}" if sg.get("chuong_no") else "") + f"m{art.split()[-1]}"
            elif sg["kind"] == "chuong":
                cid = f"{doc_id}#{code}-ch{art.split()[-1]}"
            elif sg["kind"] == "phuluc":
                cid = f"{doc_id}#pl-" + re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKD", art.lower()).encode("ascii", "ignore").decode())
            elif sg["kind"] == "manual" and art.startswith("Mục "):
                cid = f"{doc_id}#{code}-m{art.split()[1]}"
            elif sg["kind"] == "manual":
                cid = f"{doc_id}#{code}-{re.sub(r'[^a-z0-9]+','', unicodedata.normalize('NFKD', art.lower()).encode('ascii','ignore').decode())}"
            else:
                pl_seen["x"] += 1
                cid = f"{doc_id}#{code}-" + ("modau" if sg["kind"] == "mo_dau" else f"x{pl_seen['x']}")
            head_art = art + (f". {sg['title']}" if sg["title"] and sg["kind"] in ("dieu", "muc") else (f" - {sg['title']}" if sg["title"] else ""))
            ctx = ctx_doc + (f" {sg['chuong']}" if sg.get("chuong") else "") + (f" | {sg['sub_muc']}" if sg.get("sub_muc") else "") + f" | {head_art}"

            amend = sua_doi.get(art)
            if amend:
                ctx += f" | [ĐÃ ĐƯỢC SỬA ĐỔI, BỔ SUNG BỞI {amend['by']}]"

            # parts: [(nhãn khoản/phần, [units])]; unit = (text, start, end), header bảng lặp lại có offset None
            parts = []
            if sg["manual"]:
                full, base_off = units[0][0], units[0][1]
                for txt, lab in split_manual(full):
                    parts.append((lab, manual_units(txt, full, base_off)))
            else:
                total = sum(len(u[0]) + 1 for u in units)
                if sg["kind"] == "dieu" and total > MAX_CHARS:
                    for lo, hi, us in split_by_khoan(units):
                        parts.append((khoan_label(lo, hi), us))
                else:                                # phụ lục / mục / chương: để token splitter chẻ theo câu
                    parts.append((None, units))
            parts = fit_parts(parts, ctx, count_tokens, budget)
            # loai_noi_dung tính 1 lần trên toàn seg để mọi phần tách (-p1,-p2,...) kế thừa đúng
            seg_loai = content_type(sg, art, "\n".join(u[0] for u in units))
            if art in man.get("phu_luc_mau_bieu", {}).get(doc_id, []):
                seg_loai = "mau_bieu"
            # chunk thủ tục/mẫu biểu/văn bản viên chức: không nằm trong tìm kiếm mặc định
            seg_searchable = not (amend or seg_loai in ("mau_bieu", "mo_dau", "quyet_dinh")
                                  or doc_id in man.get("khong_tim_kiem_mac_dinh", {}))

            for k, (lab, us) in enumerate(parts, 1):
                offs = [u for u in us if u[1] is not None]
                s0, e0 = offs[0][1], offs[-1][2]
                if k == 1 and sg.get("head") and not sg.get("heading_in_body"):
                    s0 = min(s0, sg["head"][0][1])
                suffix = f"-p{k}" if len(parts) > 1 else ""
                head = ctx + (f" | {lab}" if lab else "")
                cit_art = art + (f", {lab}" if lab and lab.startswith("Khoản") else "")
                body = "\n".join(u[0] for u in us).strip()
                text = head + "\n" + body
                chunks.append({
                    "_seg": (doc_id, seg_no), "_suffix": suffix,
                    "chunk_id": cid + suffix,
                    "doc_id": doc_id, "so_hieu": d["so_hieu"], "doc_title": d["tieu_de"], "nam": d["nam"],
                    "chu_de": d["chu_de"], "doi_tuong": d["doi_tuong"],
                    "hieu_luc": "bi_sua_doi" if amend else d["hieu_luc"],
                    "bi_sua_doi_boi": amend["by"] if amend else None,
                    "ngay_ban_hanh": d.get("ngay_ban_hanh"),
                    "effective_date": d.get("effective_date"),
                    "ap_dung": d.get("ap_dung"),
                    "phan": sg["phan"], "chuong": sg.get("chuong"), "muc": sg.get("sub_muc"),
                    "article": art, "article_title": sg["title"] or None,
                    "khoan": lab if lab and lab.startswith("Khoản") else None,
                    "part_label": lab if lab and not lab.startswith("Khoản") else None,
                    "page": str(sg["page_start"]) if sg["page_start"] == sg["page_end"] else f"{sg['page_start']}-{sg['page_end']}",
                    "page_start": sg["page_start"], "page_end": sg["page_end"],
                    "citation": f"[{d['so_hieu']} - {cit_art}]",
                    "text": text,
                    "n_chars": len(body), "n_tokens": count_tokens(text), "char_start": s0, "char_end": e0,
                    "loai_noi_dung": seg_loai,
                    "tim_kiem_mac_dinh": seg_searchable,
                    "ocr_corrected": bool(sg.get("ocr_corrected")),
                    "ocr_noisy_table": art in man["bang_ocr_nhieu"].get(doc_id, []),
                    "ocr_fixes": sum(rep["fixed_lines"].get(u[0], 0) for u in us if u[1] is not None),
                })

    # ---- kiểm tra ----
    # chunk_id trùng (vd. nhiều "Phụ lục" không số trong cùng văn bản): thêm trang bắt đầu, không phụ thuộc thứ tự
    chunks = disambiguate_ids(chunks)
    ids = [c["chunk_id"] for c in chunks]
    dup = [k for k, v in Counter(ids).items() if v > 1]
    if dup:
        warnings.append("CHUNK_ID TRÙNG: " + ", ".join(dup[:20]))
    with open(os.path.join(BASE, "chunks.jsonl"), "w", encoding="utf-8") as w:
        for c in chunks:
            w.write(json.dumps(c, ensure_ascii=False) + "\n")
    with open(os.path.join(BASE, "chunks_warnings.txt"), "w", encoding="utf-8") as w:
        w.write("\n".join(warnings) + "\n")

    report_out = {
        "_ghi_chu": "Thống kê làm sạch OCR của chunk.py v3. ocr_text/ giữ nguyên bản OCR gốc để đối chiếu.",
        "so_lan_sua_dau_theo_cum_tu": dict(fixer.counts.most_common()),
        "theo_van_ban": {
            k: {"so_lan_sua_dau": sum(v["fixed_lines"].values()),
                "chuoi_rac_thay_bang_dong_cham": v["chuoi_rac_thay_bang_dong_cham"],
                "so_dong_rac_da_bo": len(v["dong_rac_da_bo"]), "dong_rac_da_bo": v["dong_rac_da_bo"]}
            for k, v in cleanup_report.items()},
    }
    with open(os.path.join(BASE, "ocr_cleanup_report.json"), "w", encoding="utf-8") as w:
        json.dump(report_out, w, ensure_ascii=False, indent=1)

    per_doc = Counter(c["doc_id"] for c in chunks)
    lens = [c["n_chars"] for c in chunks]
    toks = sorted(c["n_tokens"] for c in chunks)
    stats = {"tong_chunk": len(chunks), "trung_binh_chars": round(sum(lens) / len(lens)),
             "min_chars": min(lens), "max_chars": max(lens),
             "tokenizer": args.tokenizer, "max_tokens_cau_hinh": budget,
             "token_min": toks[0], "token_trung_vi": toks[len(toks) // 2],
             "token_p95": toks[min(len(toks) - 1, int(0.95 * len(toks)))], "token_max": toks[-1],
             "chunk_vuot_max_tokens": sum(t > budget for t in toks),
             "chunk_id_trung": len(dup), "chunk_ocr_corrected": sum(c["ocr_corrected"] for c in chunks),
             "chunk_bang_ocr_nhieu_chua_chep_tay": sum(c["ocr_noisy_table"] for c in chunks),
             "chunk_bi_sua_doi": sum(bool(c["bi_sua_doi_boi"]) for c in chunks),
             "chunk_tim_kiem_mac_dinh": sum(c["tim_kiem_mac_dinh"] for c in chunks),
             "chunk_theo_loai_noi_dung": dict(Counter(c["loai_noi_dung"] for c in chunks)),
             "tong_so_lan_sua_dau_ocr": sum(fixer.counts.values()),
             "tong_dong_rac_da_bo": sum(len(v["dong_rac_da_bo"]) for v in cleanup_report.values()),
             "so_canh_bao": len(warnings), "chunk_theo_van_ban": dict(per_doc)}
    with open(os.path.join(BASE, "chunks_stats.json"), "w", encoding="utf-8") as w:
        json.dump(stats, w, ensure_ascii=False, indent=2)
    with open(os.path.join(BASE, "chunks_preview.md"), "w", encoding="utf-8") as w:
        w.write(f"# Preview chunking v3 ({len(chunks)} chunk)\n\nTB {stats['trung_binh_chars']} ký tự/chunk, min {stats['min_chars']}, max {stats['max_chars']}; "
                f"token trung vị {stats['token_trung_vi']}, max {stats['token_max']} (giới hạn {budget})\n\n")
        for doc_id in per_doc:
            w.write(f"## {doc_id} ({per_doc[doc_id]} chunk)\n\n")
            for c in [x for x in chunks if x["doc_id"] == doc_id][:3]:
                w.write(f"- **{c['chunk_id']}** · {c['citation']} · trang {c['page']} · {c['n_chars']} ký tự\n  > {c['text'][:240].replace(chr(10), ' ')}...\n\n")
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

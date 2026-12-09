#!/usr/bin/env python3
# -*- coding: utf-8 -*-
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
"""
import json, os, re, sys, unicodedata
from collections import Counter

BASE = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/deliver"
OCR = os.path.join(BASE, "ocr_text")
MAN = os.path.join(BASE, "manual_tables")
CLEAN = os.path.join(BASE, "clean_text")
MAX_CHARS = 1600      # Điều dài hơn mức này thì tách theo khoản
MAX_TABLE = 2400      # bảng chép tay: tối đa ký tự mỗi chunk (tách theo nhóm dòng, lặp header)

PAGE_RE = re.compile(r"^=====\s*PAGE\s+(\d+)\s*=====\s*$")
DIEU_RE = re.compile(r"^\s*[ĐD]i[êeéèẻẽẹềếểễệ]u\s+(\d{1,3})\s*[\.\:,]*\s+(\S.*)$")
CHUONG_RE = re.compile(r"^\s*(?:CHƯƠNG|Chương)\s*([IVXLYÏHĨỊ1]*)\s*$", re.IGNORECASE)
PHULUC_RE = re.compile(r"^\s*(PHỤ LỤC|Phụ lục)\s*([0-9IVXHÏĨ]{0,4})\s*[:;\.]?\s*$")
MAU_RE = re.compile(r"^\s*(Mẫu số|Mẫu sô|MẪU SỐ|Mẫu)\s*([0-9Il]{1,3})\s*[!:;\.]?\s*$")
KHOAN_RE = re.compile(r"^\s*(\d{1,2})\s*[\.,]\s+(\S.*)$")
SUBMUC_RE = re.compile(r"^\s*Mục\s+([0-9Il]{1,3})\s*[-–:]\s*(.+)$")
MUC_RE = re.compile(r"^\s*(\d)\s*\.\s+(\S.{3,})$")
NOINHAN_RE = re.compile(r"^\s*Nơi nhận\b", re.IGNORECASE)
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


def load_lines(path, strip_res):
    """[(page, text)] bỏ marker trang, số trang rò rỉ, header lặp. Giữ cả dấu mốc trang."""
    out, page, first = [], 1, True
    for raw in open(path, encoding="utf-8"):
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
        out.append((page, line.strip()))
    return out


def apply_patches(items, doc_id, patches):
    """Thay vùng OCR hỏng bằng bảng chép tay. Trả list item; item đặc biệt: ('MANUAL', block)."""
    for p in [p for p in patches if p["doc_id"] == doc_id]:
        s_re, e_re = re.compile(p["start_re"]), re.compile(p["end_re"])
        s = next((i for i, it in enumerate(items) if it[0] != "PAGE" and s_re.match(it[1])), None)
        if s is None:
            raise SystemExit(f"patch {doc_id}: không thấy start_re {p['start_re']}")
        e = next((i for i in range(s + 1, len(items)) if items[i][0] != "PAGE" and e_re.match(items[i][1])), None)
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
    # khoản đơn vẫn quá dài (không có khoản/bảng): chẻ theo dòng
    out = []
    for lo, hi, us in merged:
        if sum(len(x[0]) + 1 for x in us) <= MAX_CHARS * 1.15:
            out.append((lo, hi, us)); continue
        for g in pack_units(us, MAX_CHARS):
            out.append((lo, hi, g))
    return out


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
                if re.fullmatch(r"\d+", first) and cur:
                    groups.append(cur); cur = []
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


def main():
    meta = json.load(open(os.path.join(BASE, "metadata.json"), encoding="utf-8"))
    man = json.load(open(os.path.join(MAN, "manifest.json"), encoding="utf-8"))
    os.makedirs(CLEAN, exist_ok=True)
    chunks, warnings = [], []

    for d in meta["van_ban"]:
        doc_id = d["doc_id"]
        items = load_lines(os.path.join(OCR, doc_id + ".txt"), man["strip_re"].get(doc_id, []))
        items = apply_patches(items, doc_id, man["patches"])
        muc_re = re.compile(man["muc_start_re"][doc_id]) if doc_id in man["muc_start_re"] else None
        keep_print = set(man["chuong_giu_nguyen_theo_ban_in"].get(doc_id, []))
        title_muc = doc_id in man["muc_titlecase_reset_per_chuong"]
        dup_dieu_ok = set(man["dieu_trung_so_ban_in"].get(doc_id, []))

        # ---- 1) dựng văn bản sạch + danh sách dòng có offset ----
        doc_text, pos = [], 0
        def emit(text):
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

        def close():
            nonlocal cur
            if cur is not None and (cur["units"] or cur.get("heading_in_body") or (cur["kind"] == "phuluc" and cur.get("head"))):
                segs.append(cur)
            cur = None

        def phan_code():
            return "quyet_dinh" if phan_idx == 1 else "van_ban_kem_theo"

        idx = 0
        while idx < len(items):
            pg, ln = items[idx]; idx += 1
            if pg == "PAGE":
                page = ln
                if cur is not None:
                    cur["page_end"] = max(cur["page_end"], page)
                continue
            if pg == "MANUAL":
                blk = ln
                if blk["kind"] == "inline":
                    u = emit(blk["text"])
                    cur["units"].append(u + (True,))
                    cur["page_end"] = max(cur["page_end"], blk["page_end"])
                    cur["ocr_corrected"] = True
                else:
                    close()
                    in_phuluc = blk["label"].startswith("Phụ lục")
                    u = emit(blk["text"])
                    cur = dict(kind="manual", phan=blk["phan"] if "phan" in blk else phan_code(),
                               chuong=None, article=blk["label"], title=blk["title"], khoan=None,
                               page_start=blk["page_start"], page_end=blk["page_end"], units=[u],
                               manual=True, ocr_corrected=True)
                    page = blk["page_end"]
                    if blk["label"].startswith("Mục "):
                        last_muc = int(blk["label"].split()[1])
                    close()
                    cur = dict(kind="body", phan=phan_code(), chuong=None, article=None, title="", khoan=None,
                               page_start=page, page_end=page, units=[], manual=False)
                    cur_dummy = True
                continue
            page_here = page
            # ---- Nơi nhận / chữ ký: bỏ tới heading kế ----
            if NOINHAN_RE.match(ln):
                skip_noinhan = True; continue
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
                    cur = dict(kind="chuong", head=[emit(ln)] + [emit(t) for t in tl], phan=phan_code(), chuong=f"Chương {chuong_no} - {chuong_title}",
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
                    cur = dict(kind="body", phan=phan_code(), chuong=None, article=None, title="", khoan=None,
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
                    lab = "Phụ lục" + (f" {pm.group(2)}" if pm.group(2) else "")
                else:
                    lab = f"Mẫu số {mm.group(2)}"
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
                    ttl = dm.group(2).strip().rstrip(".")
                    long_title = (phan_idx == 1) or len(ttl) > 120
                    hu = emit(ln)
                    cur = dict(kind="dieu", head=[hu], sub_muc=sub_muc, heading_in_body=long_title, phan=phan_code(), chuong=(f"Chương {chuong_no} - {chuong_title}" if chuong_no and phan_idx >= 2 else None),
                               article=f"Điều {n}", title=("" if long_title else ttl), khoan=None,
                               page_start=page_here, page_end=page_here, units=[], manual=False, dieu_no=n)
                    continue
                else:
                    warnings.append(f"{doc_id} p{page_here}: bỏ qua heading giả '{ln[:50]}' (số {n}, kỳ vọng {last_dieu + 1})")
            if skip_noinhan:
                continue
            if cur is None:
                cur = dict(kind="body", phan=phan_code(), chuong=None, article=None, title="", khoan=None,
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
        for sg in segs:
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

            parts = []   # (khoan_label, text, start, end, page_s, page_e)
            if sg["manual"]:
                full = units[0][0]
                for txt, lab in split_manual(full):
                    # vị trí: tìm dòng đầu và cuối của mảnh trong full để quy ra offset
                    first = txt.split("\n")[-1 if False else 0]
                    s0 = units[0][1] + full.find(txt.split("\n")[0]) if full.find(txt.split("\n")[0]) >= 0 else units[0][1]
                    last_line = txt.split("\n")[-1]
                    e_idx = full.find(last_line)
                    e0 = units[0][1] + (e_idx + len(last_line) if e_idx >= 0 else len(full))
                    parts.append((lab, txt, s0, e0))
            else:
                total = sum(len(u[0]) + 1 for u in units)
                if sg["kind"] == "dieu" and total > MAX_CHARS:
                    for lo, hi, us in split_by_khoan(units):
                        lab = None if lo is None else (f"Khoản {lo}" if lo == hi else f"Khoản {lo}-{hi}")
                        parts.append((lab, "\n".join(u[0] for u in us), us[0][1], us[-1][2]))
                elif total > MAX_CHARS * 1.15:       # phụ lục / mục / chương dài: gói theo dòng
                    for g in pack_units(units, MAX_CHARS):
                        parts.append((None, "\n".join(u[0] for u in g), g[0][1], g[-1][2]))
                else:
                    parts.append((None, "\n".join(u[0] for u in units), units[0][1], units[-1][2]))

            for k, (lab, txt, s0, e0) in enumerate(parts, 1):
                if k == 1 and sg.get("head") and not sg.get("heading_in_body"):
                    s0 = min(s0, sg["head"][0][1])
                suffix = f"-p{k}" if len(parts) > 1 else ""
                head = ctx + (f" | {lab}" if lab else "")
                cit_art = art + (f", {lab}" if lab and lab.startswith("Khoản") else "")
                body = txt.strip()
                chunks.append({
                    "chunk_id": cid + suffix,
                    "doc_id": doc_id, "so_hieu": d["so_hieu"], "doc_title": d["tieu_de"], "nam": d["nam"],
                    "chu_de": d["chu_de"], "doi_tuong": d["doi_tuong"], "hieu_luc": d["hieu_luc"],
                    "effective_date": d.get("effective_date"),
                    "phan": sg["phan"], "chuong": sg.get("chuong"), "muc": sg.get("sub_muc"),
                    "article": art, "article_title": sg["title"] or None,
                    "khoan": lab if lab and lab.startswith("Khoản") else None,
                    "part_label": lab if lab and not lab.startswith("Khoản") else None,
                    "page": str(sg["page_start"]) if sg["page_start"] == sg["page_end"] else f"{sg['page_start']}-{sg['page_end']}",
                    "page_start": sg["page_start"], "page_end": sg["page_end"],
                    "citation": f"[{d['so_hieu']} - {cit_art}]",
                    "text": head + "\n" + body,
                    "n_chars": len(body), "char_start": s0, "char_end": e0,
                    "ocr_corrected": bool(sg.get("ocr_corrected")),
                    "ocr_noisy_table": art in man["bang_ocr_nhieu"].get(doc_id, []),
                })

    # ---- kiểm tra ----
    seen = Counter()
    for c in chunks:
        seen[c["chunk_id"]] += 1
        if seen[c["chunk_id"]] > 1:
            c["chunk_id"] += f"-dup{seen[c['chunk_id']]}"
    ids = [c["chunk_id"] for c in chunks]
    dup = [k for k, v in Counter(ids).items() if v > 1]
    if dup:
        warnings.append("CHUNK_ID TRÙNG: " + ", ".join(dup[:20]))
    with open(os.path.join(BASE, "chunks.jsonl"), "w", encoding="utf-8") as w:
        for c in chunks:
            w.write(json.dumps(c, ensure_ascii=False) + "\n")
    with open(os.path.join(BASE, "chunks_warnings.txt"), "w", encoding="utf-8") as w:
        w.write("\n".join(warnings) + "\n")

    per_doc = Counter(c["doc_id"] for c in chunks)
    lens = [c["n_chars"] for c in chunks]
    stats = {"tong_chunk": len(chunks), "trung_binh_chars": round(sum(lens) / len(lens)),
             "min_chars": min(lens), "max_chars": max(lens),
             "chunk_id_trung": len(dup), "chunk_ocr_corrected": sum(c["ocr_corrected"] for c in chunks),
             "chunk_bang_ocr_nhieu_chua_chep_tay": sum(c["ocr_noisy_table"] for c in chunks),
             "so_canh_bao": len(warnings), "chunk_theo_van_ban": dict(per_doc)}
    json.dump(stats, open(os.path.join(BASE, "chunks_stats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    with open(os.path.join(BASE, "chunks_preview.md"), "w", encoding="utf-8") as w:
        w.write(f"# Preview chunking v2 ({len(chunks)} chunk)\n\nTB {stats['trung_binh_chars']} ký tự/chunk, min {stats['min_chars']}, max {stats['max_chars']}\n\n")
        for doc_id in per_doc:
            w.write(f"## {doc_id} ({per_doc[doc_id]} chunk)\n\n")
            for c in [x for x in chunks if x["doc_id"] == doc_id][:3]:
                w.write(f"- **{c['chunk_id']}** · {c['citation']} · trang {c['page']} · {c['n_chars']} ký tự\n  > {c['text'][:240].replace(chr(10), ' ')}...\n\n")
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

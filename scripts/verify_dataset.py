#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiểm thử dataset sau chunking (Phần 3 của prompt v3->v4). Chạy: uv run python scripts/verify_dataset.py dataset_processed

In ra từng tiêu chí PASS/FAIL. Thoát mã != 0 nếu có tiêu chí FAIL.
"""
import glob
import json
import os
import re
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "dataset_processed"


def load_chunks():
    with open(os.path.join(BASE, "chunks.jsonl"), encoding="utf-8") as fh:
        return [json.loads(l) for l in fh]


def clean_texts():
    out = {}
    for p in glob.glob(os.path.join(BASE, "clean_text", "*.txt")):
        out[os.path.basename(p)[:-4]] = open(p, encoding="utf-8").read()
    return out


def body_of(chunk):
    return chunk["text"].split("\n", 1)[1] if "\n" in chunk["text"] else ""


def main():
    chunks = load_chunks()
    texts = clean_texts()
    results = []

    def check(name, ok, detail=""):
        results.append((ok, name, detail))

    # 1. Không còn cụm bị đảo nghĩa
    bad = ["đồng thôi học", "tư văn nghệ", "tình hình thức", "không cố vấn đê",
           "cố vấn đề", "Ban Giám hiệu trưởng", "học bổng kkht"]
    hits = {b: sum(t.count(b) for t in texts.values()) for b in bad}
    hits = {b: n for b, n in hits.items() if n}
    check("1. Không còn cụm sửa dấu đảo nghĩa", not hits, str(hits))

    # 2. Số thông tư còn nguyên; Điều 3 của 1030 không cụt
    t1030 = texts["1030_2024_thi_dua_khen_thuong"]
    ok2a = t1030.count("01/2006/TTLT-BGD&ĐT-BNV-BTC") >= 2
    d3 = [c for c in chunks if c["doc_id"] == "1030_2024_thi_dua_khen_thuong" and c["article"] == "Điều 3"]
    ok2b = bool(d3) and not any(body_of(c).rstrip().endswith(("thi hành Quyết", "Quyết")) for c in d3)
    check("2. 01/2006/TTLT nguyên vẹn & Điều 3 (1030) không cụt", ok2a and ok2b,
          f"tt={t1030.count('01/2006/TTLT-BGD&ĐT-BNV-BTC')} d3_ok={ok2b}")

    # 3. Không mất biểu mẫu sau khi lọc Nơi nhận
    def has(doc, needle):
        return needle in texts[doc]
    m1314 = [has("1314_2026_quy_che_ctsv", m) for m in ("MẪU 2", "MẪU 5", "MẪU 6")]
    ok3 = all(m1314) and has("2022_2026_quy_trinh_ky_luat", "BM.05.CTSV.02")
    check("3. Không mất biểu mẫu sau lọc 'Nơi nhận'", ok3,
          f"1314 M2/M5/M6={m1314} 2022 BM05={has('2022_2026_quy_trinh_ky_luat', 'BM.05.CTSV.02')}")

    # 4. mau_bieu + thủ tục (mo_dau, qd-d1, qd-d3) đều tim_kiem_mac_dinh=false
    viol = [c["chunk_id"] for c in chunks
            if (c["loai_noi_dung"] in ("mau_bieu", "mo_dau")
                or re.search(r"#qd-d[13]\b", c["chunk_id"])) and c["tim_kiem_mac_dinh"]]
    check("4. mau_bieu/mo_dau/qd-d1/qd-d3 đều tim_kiem_mac_dinh=false", not viol, str(viol[:10]))

    # 5. Mỗi phần không-cuối của một Điều/Khoản phải KẾT THÚC ở dấu ngắt câu/mệnh đề (cắt sạch),
    #    bỏ qua bảng OCR nhiễu (đã gắn cờ chờ đối chiếu PDF) và dòng bảng.
    def _junky_tail(line):   # mã rìa trang OCR (<=15 ký tự, không có từ >=3 chữ cái): bỏ khi xét đuôi
        return len(line.strip()) <= 15 and not re.search(r"[A-Za-zÀ-ỹĐđ]{3,}", line)

    def clean_end(c):
        lines = [l for l in body_of(c).split("\n") if l.strip()]
        while lines and _junky_tail(lines[-1]):
            lines.pop()
        t = lines[-1].rstrip() if lines else ""
        return (not t) or t[-1] in ".;:!?%" or "|" in t   # hết câu/mệnh đề, dòng bảng, hay % (bảng số)
    by_art = {}
    for c in chunks:
        by_art.setdefault((c["doc_id"], c["article"]), []).append(c)
    mids = []
    for parts in by_art.values():
        parts.sort(key=lambda c: c["chunk_id"])
        for k, c in enumerate(parts[:-1]):         # mọi phần trừ phần cuối của Điều
            nxt_is_khoan = bool(re.match(r"\d+\.", body_of(parts[k + 1]).lstrip()))   # cắt đúng ranh giới khoản
            if (c["loai_noi_dung"] == "noi_dung" and not c.get("ocr_noisy_table")
                    and not clean_end(c) and not nxt_is_khoan):
                mids.append(c["chunk_id"])
    d6 = [c for c in chunks if c["chunk_id"].startswith("1018_2026_hoc_bong#vb-d6")]
    d6_lonely = len(d6) > 1 and any(len(body_of(c).strip().split("\n")) == 1 for c in d6)
    check("5. Cắt sạch ở ranh giới câu/mệnh đề & 1018#vb-d6 không tách lẻ 1 dòng", not mids and not d6_lonely,
          f"cat_giua_cau={len(mids)} {mids[:8]} d6_parts={len(d6)}")

    # 6. Offset char_start/char_end khớp clean_text 100%
    off_bad = []
    for c in chunks:
        src = texts[c["doc_id"]]
        seg = re.sub(r"\s+", "", src[c["char_start"]:c["char_end"]])
        tail = re.sub(r"\s+", "", body_of(c))[-40:]
        if tail and tail[-20:] not in seg:
            off_bad.append(c["chunk_id"])
    check("6. Offset khớp clean_text", not off_bad, f"{len(off_bad)} lỗi {off_bad[:5]}")

    print(f"Kiểm thử dataset: {BASE} ({len(chunks)} chunk)\n")
    all_ok = True
    for ok, name, detail in results:
        all_ok &= ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  — {detail}" if detail and not ok else ""))
    print("\n" + ("TẤT CẢ PASS" if all_ok else "CÓ TIÊU CHÍ FAIL"))
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()

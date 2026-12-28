#!/usr/bin/env python3
"""Chunk v2 - văn bản quy chế EPU theo Chương -> Điều -> Khoản (RULES.md §2).

Đọc : <base>/metadata.json, <base>/ocr_text/<doc_id>.txt, <base>/manual_tables/manifest.json
Ghi : <base>/chunks.jsonl, <base>/clean_text/<doc_id>.txt (văn bản sạch, gốc của char_start/char_end),
      <base>/chunks_stats.json, <base>/chunks_preview.md, <base>/chunks_warnings.txt

Logic cắt nằm ở src/rag/ingestion/parser.py, dùng chung với luồng nạp văn bản của trang quản trị.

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
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
from rag.ingestion.parser import (  # noqa: E402
    CHUONG_RE,
    DIEU_RE,
    MAU_RE,
    MAX_TOKENS,
    PAGE_RE,
    PAGENUM_RE,
    PHULUC_RE,
    SUBMUC_RE,
    disambiguate_ids,
    nfc,
    parse_document,
)
from rag.ingestion.text_cleanup import OcrFixer, collapse_garbage_tokens, is_junk_line  # noqa: E402

BASE = OCR = MAN = CLEAN = ""  # gán trong main() từ tham số dòng lệnh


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
        parsed = parse_document(d, items, count_tokens, budget, man=man, fixed_lines=rep["fixed_lines"])
        with open(os.path.join(CLEAN, doc_id + ".txt"), "w", encoding="utf-8") as w:
            w.write(parsed.clean_text)
        warnings += parsed.warnings
        chunks += parsed.chunks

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

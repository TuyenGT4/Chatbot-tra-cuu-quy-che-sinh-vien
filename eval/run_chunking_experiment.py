"""Thí nghiệm chunking ngoại tuyến (in-memory): so sánh các cấu hình cắt văn bản trên golden set v2.

KHÔNG gọi LLM, KHÔNG đọc/ghi PostgreSQL, KHÔNG ghi vào dataset_processed/ (chunk.py chạy trên bản sao tạm).
Truy xuất mô phỏng đúng HybridRetriever: dense = cosine chính xác trên vector bge-m3 chuẩn hóa L2 (pgvector quét
exact, không HNSW), BM25 = rag.retrieval.bm25_search.BM25Index (tokenizer underthesea + index_text), RRF k=60
(rag.retrieval.rrf.rrf_fuse), 20 ứng viên mỗi nhánh, top-5, chỉ chunk tim_kiem_mac_dinh=True.

Cấu hình:
  C1     fixed-size 480 token, overlap 50, cắt thẳng clean_text/ (lưu ý: clean_text ĐÃ chứa bảng chép tay)
  C1-ocr như C1 nhưng cắt ocr_text/ sau bước lọc rác của chunk.py, KHÔNG thay bảng chép tay (đối chứng ngây thơ)
  C2     dataset_processed/chunks.jsonl hiện tại (baseline)
  C3     C2 + gộp chunk ngắn (<200 token) liền kề cùng văn bản/Chương/nhóm hiệu lực, sau gộp <=480 token
  C4     chunk.py --max-tokens 640 (bản sao tạm) + overlap 64 token giữa các mảnh -pN của cùng một đoạn

Chấm điểm độc lập chunk_id: xem `evidence_coverage` (độ phủ tập 5-gram token của phần thân chunk kỳ vọng).

Chạy: PYTHONPATH=src:. uv run python -m eval.run_chunking_experiment [--out docs/eval/exp_chunking.md]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import cache, lru_cache
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "src", ROOT / "scripts", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from eval.metrics import hit_at_k, mean, mrr_at_k, percentile, recall_at_k  # noqa: E402
from rag.generation.prompt import format_chunk  # noqa: E402
from rag.retrieval.bm25_search import BM25Index  # noqa: E402
from rag.retrieval.rrf import rrf_fuse  # noqa: E402
from rag.retrieval.types import Candidate  # noqa: E402

DATA = ROOT / "dataset_processed"
CACHE = ROOT / ".cache" / "chunking_exp"
GOLDEN = ROOT / "eval" / "golden_set_v2.json"
RAW_V2 = ROOT / "eval" / "results_retrieval_v2.json"
MODEL = "BAAI/bge-m3"
TOP_K, N_CAND, RRF_K = 5, 20, 60
FIXED_WINDOW, FIXED_OVERLAP = 480, 50
MERGE_SHORT, MERGE_MAX = 200, 480
C4_MAX, C4_OVERLAP = 640, 64
NGRAM = 5
TAU_MAIN, TAUS = 0.5, (0.3, 0.5, 0.7)
TRAP_SHARE = 0.3          # chunk của QĐ 331 có >= 30% 5-gram thuộc nội dung bẫy => tính là rò rỉ
Q010_ID, Q010_TARGET = "q010", "71_2024_chuc_nang_phong_ctsv#vb-cIIm1"
SPLIT_SUFFIX = re.compile(r"-p(\d+)$")
CONFIG_ORDER = ("C1", "C1-ocr", "C2", "C3", "C4")
CONFIG_DESC = {
    "C1": "Fixed-size 480/overlap 50 trên clean_text (đã có bảng chép tay)",
    "C1-ocr": "Fixed-size 480/overlap 50 trên OCR đã lọc rác, KHÔNG bảng chép tay",
    "C2": "Structure-aware hiện tại (chunks.jsonl)",
    "C3": "C2 + gộp chunk ngắn <200 token",
    "C4": "chunk.py --max-tokens 640 + overlap 64 giữa mảnh -pN",
}


# ----------------------------------------------------------------------------- dữ liệu
def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def as_row(c: dict[str, Any]) -> dict[str, Any]:
    """Chuẩn hóa về dạng dòng DB: cột `content` <= trường `text` (giống rag.ingest.chunk_to_row)."""
    return {**c, "content": c["text"]}


@lru_cache(maxsize=1)
def hf_tokenizer():
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL)
    tok.model_max_length = 10 ** 6
    return tok


@cache
def count_tokens(text: str) -> int:
    """Đếm như scripts/chunk.py: tokenizer bge-m3, có token đặc biệt."""
    return len(hf_tokenizer()(text, add_special_tokens=True)["input_ids"])


# ----------------------------------------------------------------------------- C1: fixed-size
def window_text(doc_text: str, header: str) -> list[str]:
    """Cửa sổ trượt FIXED_WINDOW token (tính cả header + token đặc biệt), chồng FIXED_OVERLAP token."""
    offs = hf_tokenizer()(doc_text, add_special_tokens=False, return_offsets_mapping=True)["offset_mapping"]
    size = FIXED_WINDOW - count_tokens(header + "\n")
    step = size - FIXED_OVERLAP
    out, i = [], 0
    while i < len(offs):
        j = min(i + size, len(offs))
        out.append(header + "\n" + doc_text[offs[i][0]:offs[j - 1][1]].strip())
        if j == len(offs):
            break
        i += step
    return out


def ocr_without_patches(doc_id: str, manifest: dict, fixer: Any) -> str:
    """ocr_text sau bước lọc rác/sửa dấu của chunk.py nhưng KHÔNG thay bảng chép tay (bỏ apply_patches)."""
    import chunk as chunk_mod  # scripts/chunk.py: chỉ gọi load_lines (thuần, không ghi file)

    rep = {"dong_rac_da_bo": [], "chuoi_rac_thay_bang_dong_cham": 0, "fixed_lines": {}}
    items = chunk_mod.load_lines(str(DATA / "ocr_text" / f"{doc_id}.txt"), manifest["strip_re"].get(doc_id, []),
                                 fixer, rep)
    return "\n".join(t for p, t in items if p != "PAGE")


def build_fixed(source: str) -> list[dict[str, Any]]:
    meta = json.loads((DATA / "metadata.json").read_text(encoding="utf-8"))
    manifest = json.loads((DATA / "manual_tables" / "manifest.json").read_text(encoding="utf-8"))
    skip_docs = manifest.get("khong_tim_kiem_mac_dinh", {})
    fixer = None
    if source == "ocr":
        from text_cleanup import OcrFixer

        fixer = OcrFixer(json.loads((DATA / "manual_tables" / "ocr_fixes.json").read_text(encoding="utf-8")))
    chunks = []
    for d in meta["van_ban"]:
        doc_id = d["doc_id"]
        text = ((DATA / "clean_text" / f"{doc_id}.txt").read_text(encoding="utf-8") if source == "clean"
                else ocr_without_patches(doc_id, manifest, fixer))
        header = f"[{d['so_hieu']} - {d['tieu_de']}]"
        for n, t in enumerate(window_text(text, header), start=1):
            chunks.append({
                "chunk_id": f"{doc_id}#w{n:03d}", "doc_id": doc_id, "so_hieu": d["so_hieu"], "doc_title": d["tieu_de"],
                "chu_de": d["chu_de"], "hieu_luc": d["hieu_luc"], "ap_dung": d.get("ap_dung"), "article_title": None,
                "citation": f"[{d['so_hieu']} - đoạn {n}]", "page": None, "text": t, "n_tokens": count_tokens(t),
                "tim_kiem_mac_dinh": doc_id not in skip_docs,  # chỉ giữ quy tắc cấp văn bản (1030)
                "bi_sua_doi_boi": None, "loai_noi_dung": "fixed", "ocr_noisy_table": False,
            })
    return chunks


# ----------------------------------------------------------------------------- C3: gộp chunk ngắn
def merge_key(c: dict[str, Any]) -> tuple:
    return (c["doc_id"], c.get("phan"), c.get("chuong"), c.get("hieu_luc"), c.get("tim_kiem_mac_dinh"),
            c.get("loai_noi_dung"))


def mergeable(c: dict[str, Any]) -> bool:
    return c["n_tokens"] < MERGE_SHORT and not c.get("bi_sua_doi_boi")


def combine(group: list[dict[str, Any]]) -> dict[str, Any]:
    """Nối nguyên văn (giữ header từng chunk con để còn tên Điều); citation/article_title nối bằng '; '."""
    if len(group) == 1:
        return group[0]
    text = "\n".join(c["text"] for c in group)
    titles = [c.get("article_title") for c in group if c.get("article_title")]
    return {**group[0], "chunk_id": group[0]["chunk_id"] + f"+{len(group) - 1}", "text": text,
            "n_tokens": count_tokens(text), "citation": "; ".join(c["citation"] for c in group),
            "article_title": "; ".join(titles) or None, "merged_from": [c["chunk_id"] for c in group]}


def build_merged(base: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    group: list[dict[str, Any]] = []
    for c in base:
        if (group and mergeable(c) and mergeable(group[-1]) and merge_key(c) == merge_key(group[-1])
                and count_tokens("\n".join(x["text"] for x in [*group, c])) <= MERGE_MAX):
            group.append(c)
            continue
        if group:
            out.append(combine(group))
        group = [c]
    if group:
        out.append(combine(group))
    return out


# ----------------------------------------------------------------------------- C4: chunk.py 640 + overlap
def run_chunk_py(max_tokens: int) -> list[dict[str, Any]]:
    """Chạy scripts/chunk.py trên BẢN SAO tạm của dataset_processed (không bao giờ ghi vào thư mục thật)."""
    tmp = Path(tempfile.mkdtemp(prefix=f"chunk_{max_tokens}_"))
    try:
        shutil.copy(DATA / "metadata.json", tmp / "metadata.json")
        shutil.copytree(DATA / "ocr_text", tmp / "ocr_text")
        shutil.copytree(DATA / "manual_tables", tmp / "manual_tables")
        subprocess.run([sys.executable, str(ROOT / "scripts" / "chunk.py"), str(tmp), "--max-tokens", str(max_tokens)],
                       check=True, capture_output=True)
        return load_jsonl(tmp / "chunks.jsonl")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def tail_tokens(text: str, n: int) -> str:
    offs = hf_tokenizer()(text, add_special_tokens=False, return_offsets_mapping=True)["offset_mapping"]
    return text[offs[-n][0]:].strip() if len(offs) > n else text.strip()


def add_overlap(chunks: Sequence[dict[str, Any]], n: int) -> list[dict[str, Any]]:
    """Mảnh -pK (K>=2) nhận thêm n token cuối phần thân của mảnh -p(K-1) cùng đoạn, chèn ngay sau dòng header."""
    out: list[dict[str, Any]] = []
    prev: tuple[str, str] | None = None
    for c in chunks:
        m = SPLIT_SUFFIX.search(c["chunk_id"])
        base = c["chunk_id"][: m.start()] if m else None
        own_body = c["text"].partition("\n")[2]
        if m and int(m.group(1)) >= 2 and prev and prev[0] == base:
            head = c["text"].partition("\n")[0]
            text = f"{head}\n{tail_tokens(prev[1], n)}\n{own_body}"
            c = {**c, "text": text, "n_tokens": count_tokens(text), "overlap_tokens": n}
        prev = (base, own_body) if m else None
        out.append(c)
    return out


# ----------------------------------------------------------------------------- embedding + truy xuất
def embed_cached(texts: Sequence[str], name: str) -> np.ndarray:
    """Vector bge-m3 chuẩn hóa L2; cache theo hash (model + toàn bộ nội dung) để chạy lại không embed lại."""
    key = hashlib.sha256("\x00".join([MODEL, *texts]).encode("utf-8")).hexdigest()[:16]
    path = CACHE / f"{name}_{key}.npy"
    if path.exists():
        return np.load(path)
    from rag.embedder import BgeM3Embedder

    print(f"[{name}] embedding {len(texts)} đoạn...", flush=True)
    vecs = np.asarray(BgeM3Embedder(MODEL).encode(list(texts)), dtype=np.float32)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(path, vecs)
    return vecs


@dataclass
class Corpus:
    name: str
    chunks: list[dict[str, Any]]
    vecs: np.ndarray
    bm25: BM25Index = field(init=False)
    by_id: dict[str, dict[str, Any]] = field(init=False)

    def __post_init__(self) -> None:
        self.idx = [i for i, c in enumerate(self.chunks) if c["tim_kiem_mac_dinh"]]
        self.bm25 = BM25Index.build([as_row(self.chunks[i]) for i in self.idx])
        self.by_id = {c["chunk_id"]: c for c in self.chunks}

    def dense_all(self, qvec: np.ndarray) -> list[Candidate]:
        """Xếp hạng TOÀN BỘ chunk searchable theo cosine; hòa điểm theo chunk_id (giống ORDER BY của SQL)."""
        sims = self.vecs[self.idx] @ qvec
        ids = [self.chunks[i]["chunk_id"] for i in self.idx]
        order = sorted(range(len(ids)), key=lambda j: (-float(sims[j]), ids[j]))
        return [Candidate(ids[j], float(sims[j]), r) for r, j in enumerate(order, 1)]

    def bm25_all(self, query: str) -> list[Candidate]:
        scores = self.bm25.bm25.get_scores(self.bm25.tokenizer(query))
        ids = self.bm25.chunk_ids
        order = sorted(range(len(ids)), key=lambda i: (-scores[i], ids[i]))
        return [Candidate(ids[i], float(scores[i]), r) for r, i in enumerate(order, 1)]

    def retrieve(self, query: str, qvec: np.ndarray) -> dict[str, Any]:
        dense_full, bm25_full = self.dense_all(qvec), self.bm25_all(query)
        sparse = [c for c in bm25_full if c.score > 0][:N_CAND]       # đúng BM25Index.search (điểm > 0)
        fused = rrf_fuse(dense_full[:N_CAND], sparse, RRF_K)
        cos = {c.chunk_id: c.score for c in dense_full}
        top = [f.chunk_id for f in fused[:TOP_K]]
        return {"top": top, "fused": fused, "dense_full": dense_full, "bm25_full": bm25_full,
                "max_dense": max((cos[c] for c in top), default=0.0)}


# ----------------------------------------------------------------------------- chấm điểm theo nội dung
@cache
def grams(text: str) -> frozenset:
    """Tập 5-gram token (\\w+, chữ thường, NFC); văn bản < 5 token thì dùng unigram."""
    toks = re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())
    n = NGRAM if len(toks) >= NGRAM else 1
    return frozenset(tuple(toks[i:i + n]) for i in range(len(toks) - n + 1))


def body(text: str) -> str:
    """Phần thân chunk: bỏ dòng header đầu tiên ([số hiệu - tên] ... | Điều ...)."""
    return text.partition("\n")[2] or text


def evidence_coverage(expected: dict[str, Any], retrieved: dict[str, Any]) -> float:
    """Tỷ lệ 5-gram của THÂN chunk kỳ vọng xuất hiện trong chunk truy xuất; = 0 nếu khác doc_id.

    Chunk truy xuất được tính là HIT cho chunk kỳ vọng khi coverage >= tau (mặc định 0,5).
    """
    if expected["doc_id"] != retrieved["doc_id"]:
        return 0.0
    exp = grams(body(expected["text"]))
    return len(exp & grams(retrieved["text"])) / len(exp) if exp else 0.0


def evidence_scores(top: Sequence[str], corpus: Corpus, expected: Sequence[dict[str, Any]], tau: float) -> dict:
    hits = [[evidence_coverage(e, corpus.by_id[cid]) >= tau for e in expected] for cid in top]
    rec = {k: sum(any(h[j] for h in hits[:k]) for j in range(len(expected))) / len(expected) for k in (1, 3, 5)}
    first = next((r for r, h in enumerate(hits, 1) if any(h)), None)
    docs = {e["doc_id"] for e in expected}
    union = frozenset().union(*(grams(corpus.by_id[c]["text"]) for c in top if corpus.by_id[c]["doc_id"] in docs))
    union_rec = mean([float(len(grams(body(e["text"])) & union) / max(1, len(grams(body(e["text"])))) >= tau)
                      for e in expected])
    return {"r1": rec[1], "r3": rec[3], "r5": rec[5], "hit5": float(first is not None),
            "mrr5": 1.0 / first if first else 0.0, "r5_union": union_rec}


def trap_leak(top: Sequence[str], corpus: Corpus, traps: Sequence[dict[str, Any]],
              base: dict[str, dict[str, Any]]) -> list[str]:
    """Chunk top-5 rò rỉ nội dung QĐ 331 đã bị 543 sửa: thuộc văn bản 331 VÀ (phủ >= 0,5 một chunk bẫy,
    HOẶC >= TRAP_SHARE số 5-gram thân của chính nó thuộc nội dung RIÊNG của các chunk bẫy).

    "Nội dung riêng" = 5-gram của chunk bẫy trừ đi 5-gram có trong các chunk 331 KHÔNG bị sửa (vd Điều 3 liệt kê
    lại tên các tiêu chí), để không tính nhầm Điều còn hiệu lực là rò rỉ.
    """
    trap_ids = {t["chunk_id"] for t in traps}
    valid = frozenset().union(*(grams(body(c["text"])) for c in base.values()
                                if c["doc_id"] == traps[0]["doc_id"] and c["chunk_id"] not in trap_ids))
    trap_union = frozenset().union(*(grams(body(t["text"])) for t in traps)) - valid
    leaked = []
    for cid in top:
        c = corpus.by_id[cid]
        if c["doc_id"] != traps[0]["doc_id"]:
            continue
        own = grams(body(c["text"]))
        if len(own & trap_union) / max(1, len(own)) >= TRAP_SHARE or any(
                evidence_coverage(t, c) >= TAU_MAIN for t in traps):
            leaked.append(cid)
    return leaked


# ----------------------------------------------------------------------------- đánh giá một cấu hình
def first_cover_rank(fused: Sequence[Any], corpus: Corpus, target: dict[str, Any]) -> tuple[int | None, str | None]:
    for r, f in enumerate(fused, 1):
        if evidence_coverage(target, corpus.by_id[f.chunk_id]) >= TAU_MAIN:
            return r, f.chunk_id
    return None, None


def branch_rank(cands: Sequence[Candidate], cid: str) -> tuple[int | None, float | None]:
    return next(((c.rank, c.score) for c in cands if c.chunk_id == cid), (None, None))


def q010_status(res: dict[str, Any], corpus: Corpus, target: dict[str, Any]) -> dict[str, Any]:
    rank, cid = first_cover_rank(res["fused"], corpus, target)
    if cid is None:  # ngoài top-20 cả 2 nhánh: tìm chunk phủ target trong toàn bộ danh sách dense
        cid = next((c.chunk_id for c in res["dense_full"]
                    if evidence_coverage(target, corpus.by_id[c.chunk_id]) >= TAU_MAIN), None)
    d_rank, d_cos = branch_rank(res["dense_full"], cid) if cid else (None, None)
    b_rank, b_score = branch_rank(res["bm25_full"], cid) if cid else (None, None)
    return {"chunk": cid, "rrf_rank": rank, "in_top5": bool(rank and rank <= TOP_K), "dense_rank": d_rank,
            "dense_cos": d_cos, "bm25_rank": b_rank, "bm25_score": b_score, "n_tokens": corpus.by_id[cid]["n_tokens"]
            if cid else None}


def ctx_tokens(top: Sequence[str], corpus: Corpus) -> tuple[int, int]:
    """(tổng token nội dung chunk, tổng token khối <doan_trich> đúng như prompt.format_chunk) của top-5."""
    rows = [as_row(corpus.by_id[c]) for c in top]
    return (sum(count_tokens(r["content"]) for r in rows),
            sum(count_tokens(format_chunk(i, r)) for i, r in enumerate(rows, 1)))


def evaluate(corpus: Corpus, items: list[dict], qvecs: dict[str, np.ndarray], base: dict[str, dict]) -> list[dict]:
    recs = []
    for it in items:
        res = corpus.retrieve(it["question"], qvecs[it["id"]])
        rec = {"id": it["id"], "split": it["split"], "nhom": it["nhom"], "in_scope": it["in_scope"],
               "known_gap": bool(it.get("known_gap")), "top": res["top"], "max_dense": res["max_dense"]}
        rec["ctx_content"], rec["ctx_prompt"] = ctx_tokens(res["top"], corpus)
        if it["in_scope"]:
            expected = [base[c] for c in it["expected_chunk_ids"]]
            rec["ev"] = {t: evidence_scores(res["top"], corpus, expected, t) for t in TAUS}
            rec["raw"] = {"r1": recall_at_k(res["top"], it["expected_chunk_ids"], 1),
                          "r3": recall_at_k(res["top"], it["expected_chunk_ids"], 3),
                          "r5": recall_at_k(res["top"], it["expected_chunk_ids"], 5),
                          "hit5": hit_at_k(res["top"], it["expected_chunk_ids"], 5),
                          "mrr5": mrr_at_k(res["top"], it["expected_chunk_ids"], 5)}
        if it.get("trap_chunk_ids"):
            rec["leak"] = trap_leak(res["top"], corpus, [base[c] for c in it["trap_chunk_ids"]], base)
        if it["id"] == Q010_ID:
            rec["q010"] = q010_status(res, corpus, base[Q010_TARGET])
            rec["q010_top5_detail"] = [
                {"chunk_id": f.chunk_id, "rrf": f.rrf_score, "dense_rank": f.dense_rank, "dense": f.dense_score,
                 "bm25_rank": f.bm25_rank, "bm25": f.bm25_score} for f in res["fused"][:TOP_K]]
        recs.append(rec)
    return recs


# ----------------------------------------------------------------------------- tổng hợp + báo cáo
def select(recs: list[dict], group: str) -> list[dict]:
    core = [r for r in recs if r["in_scope"] and not r["known_gap"]]
    if group == "in40":
        return core
    if group == "conflict":
        return [r for r in core if r["nhom"] == "xung_dot_331_543"]
    return [r for r in core if r["split"] == group]


def agg(rows: list[dict], key: str, tau: float | None = TAU_MAIN) -> dict[str, float]:
    src = [r["ev"][tau] if key == "ev" else r["raw"] for r in rows]
    return {m: mean([s[m] for s in src]) for m in src[0]} | {"n": len(rows)} if src else {"n": 0}


def corpus_stats(corpus: Corpus) -> dict[str, Any]:
    toks = [c["n_tokens"] for c in corpus.chunks]
    stoks = [corpus.chunks[i]["n_tokens"] for i in corpus.idx]
    return {"total": len(toks), "searchable": len(corpus.idx), "p50": percentile(toks, 50),
            "p95": percentile(toks, 95), "max": max(toks), "s_p50": percentile(stoks, 50),
            "s_p95": percentile(stoks, 95), "over_480": sum(t > 480 for t in toks)}


def fmt_q010(q: dict[str, Any] | None) -> str:
    if not q or not q["chunk"]:
        return "không có chunk phủ ≥0,5"
    rank = f"hạng RRF {q['rrf_rank']}" if q["rrf_rank"] else "ngoài danh sách RRF"
    return (f"{'CÓ' if q['in_top5'] else 'không'} vào top-5 ({rank}; dense #{q['dense_rank']} "
            f"cos {q['dense_cos']:.3f}; BM25 #{q['bm25_rank']} {q['bm25_score']:.2f})")


def main_table(results: dict[str, dict]) -> list[str]:
    lines = ["| Cấu hình | Tổng chunk | Searchable | Token p50 / p95 (max) | ER@1 | ER@3 | ER@5 | ER@5 (hợp top-5) "
             "| Hit@5 | MRR@5 | Rò rỉ 331 cũ (/9) | Ctx tokens@5 (nội dung) | Ctx tokens@5 (khối prompt) | q010 |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name in CONFIG_ORDER:
        if name not in results:
            continue
        r, s = results[name], results[name]["stats"]
        a = agg(select(r["recs"], "in40"), "ev")
        core = select(r["recs"], "in40")
        lines.append(
            f"| {name} | {s['total']} | {s['searchable']} | {s['p50']:.0f} / {s['p95']:.0f} ({s['max']}) "
            f"| {a['r1']:.3f} | {a['r3']:.3f} | {a['r5']:.3f} | {a['r5_union']:.3f} | {a['hit5']:.3f} | {a['mrr5']:.3f} "
            f"| {r['leak_q']}/{r['n_trap']} | {mean([x['ctx_content'] for x in core]):.0f} "
            f"| {mean([x['ctx_prompt'] for x in core]):.0f} | {fmt_q010(r['q010'])} |")
    return lines


def group_table(results: dict[str, dict], group: str) -> list[str]:
    lines = ["| Cấu hình | n | ER@1 | ER@3 | ER@5 | Hit@5 | MRR@5 |", "|---|---|---|---|---|---|---|"]
    for name in CONFIG_ORDER:
        if name in results:
            a = agg(select(results[name]["recs"], group), "ev")
            lines.append(f"| {name} | {a['n']} | {a['r1']:.3f} | {a['r3']:.3f} | {a['r5']:.3f} | {a['hit5']:.3f} "
                         f"| {a['mrr5']:.3f} |")
    return lines


def tau_table(results: dict[str, dict]) -> list[str]:
    head = " | ".join(f"τ={t} ER@5 / Hit@5 / MRR@5" for t in TAUS)
    lines = [f"| Cấu hình | {head} |", "|---|" + "---|" * len(TAUS)]
    for name in CONFIG_ORDER:
        if name in results:
            rows = select(results[name]["recs"], "in40")
            cells = [agg(rows, "ev", t) for t in TAUS]
            lines.append(f"| {name} | " + " | ".join(f"{a['r5']:.3f} / {a['hit5']:.3f} / {a['mrr5']:.3f}"
                                                     for a in cells) + " |")
    return lines


def sanity_section(c2: dict[str, Any]) -> list[str]:
    rows = select(c2["recs"], "in40")
    raw, ev = agg(rows, "raw", None), agg(rows, "ev")
    diff = [r["id"] for r in rows if any(abs(r["raw"][m] - r["ev"][TAU_MAIN][m]) > 1e-9 for m in ("r1", "r3", "r5",
                                                                                                    "mrr5"))]
    lines = ["| Nguồn | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 |", "|---|---|---|---|---|---|---|",
             "| docs/eval/eval_retrieval_v2.md (pgvector, chính thức) | 40 | 0.549 | 0.844 | 0.917 | 1.000 | 0.896 |",
             f"| C2 in-memory, chấm chunk_id thô | {raw['n']} | {raw['r1']:.3f} | {raw['r3']:.3f} | {raw['r5']:.3f} "
             f"| {raw['hit5']:.3f} | {raw['mrr5']:.3f} |",
             f"| C2 in-memory, chấm theo nội dung (τ=0,5) | {ev['n']} | {ev['r1']:.3f} | {ev['r3']:.3f} | "
             f"{ev['r5']:.3f} | {ev['hit5']:.3f} | {ev['mrr5']:.3f} |", ""]
    lines.append(f"- Top-5 hybrid in-memory trùng khớp TỪNG PHẦN TỬ và THỨ TỰ với `eval/results_retrieval_v2.json`: "
                 f"**{c2['same_lists']}/50** câu" + (f" (lệch: {', '.join(c2['diff_lists'])})" if c2["diff_lists"]
                                                     else ""))
    lines.append(f"- Câu mà chấm theo nội dung (τ=0,5) khác chấm chunk_id thô ở R@1/R@3/R@5/MRR@5: "
                 f"{len(diff)}/40" + (f" ({', '.join(diff)})" if diff else ""))
    return lines


def render(results: dict[str, dict], c4_raw_n: int) -> str:
    c2 = results["C2"]
    s = {k: v["stats"] for k, v in results.items()}
    out = [
        "# Thí nghiệm chunking: so sánh cấu hình cắt văn bản (in-memory, golden set v2)", "",
        f"- Thời điểm chạy: {datetime.now(UTC).isoformat(timespec='seconds')}; script `eval/run_chunking_experiment.py`",
        f"- Truy xuất mô phỏng HybridRetriever: dense = cosine chính xác trên vector `{MODEL}` chuẩn hóa L2; BM25 = "
        "`BM25Index.build` (tokenizer underthesea + `index_text` = số hiệu + tên điều + nội dung); `rrf_fuse` k=60; "
        f"{N_CAND} ứng viên mỗi nhánh; top-{TOP_K}; chỉ chunk `tim_kiem_mac_dinh=True`. KHÔNG gọi LLM, KHÔNG dùng DB.",
        "- Tập đo: 40 câu trong phạm vi (không tính `q040` known_gap); nhóm xung đột 331/543: 9 câu; rò rỉ đo trên "
        "9 câu có `trap_chunk_ids` (q032–q040, có q040).", "",
        "## 1. Sanity check C2 (bắt buộc trước khi so sánh)", "", *sanity_section(c2), "",
        "## 2. Bảng so sánh chính (40 câu trong phạm vi, τ = 0,5)", "", *main_table(results), "",
        "Ghi chú cột: ER = Evidence Recall (chấm theo nội dung, mục 5). `ER@5 (hợp top-5)` = chunk kỳ vọng được phủ "
        "≥ τ bởi HỢP nội dung top-5 (cho phép bằng chứng nằm vắt qua 2 cửa sổ). Ctx tokens@5 = trung bình tổng token "
        "bge-m3 (có token đặc biệt) của 5 chunk nạp vào LLM: `nội dung` = trường content; `khối prompt` = nguyên khối "
        "`<doan_trich>` do `prompt.format_chunk` dựng (thêm trích dẫn, tên văn bản, áp dụng, hiệu lực, trang).", "",
        "## 3. Nhóm xung đột 331/543 (9 câu, không q040)", "", *group_table(results, "conflict"), "",
        "## 4. Tách dev / test (40 câu: dev 29, test 11)", "", "### dev", "", *group_table(results, "dev"), "",
        "### test", "", *group_table(results, "test"), "",
        "## 5. Hàm chấm độc lập chunk_id và độ nhạy ngưỡng τ", "",
        "- `body(chunk)` = text bỏ dòng header đầu tiên. `grams(x)` = tập 5-gram token `\\w+` (NFC, chữ thường).",
        "- `coverage(e, r)` = |grams(body(e)) ∩ grams(r)| / |grams(body(e))| nếu `e.doc_id == r.doc_id`, ngược lại 0.",
        "- Chunk truy xuất r là HIT cho chunk kỳ vọng e khi `coverage ≥ τ`. ER@k = tỷ lệ chunk kỳ vọng có ≥1 HIT trong "
        "top-k (trung bình theo câu); Hit@5 = có ≥1 HIT bất kỳ; MRR@5 = 1/hạng HIT đầu tiên.", "",
        *tau_table(results), "",
        "## 6. Thống kê kho chunk", "",
        "| Cấu hình | Mô tả | Tổng | Searchable | Token p50 | Token p95 | Max | Searchable p50 / p95 | >480 token |",
        "|---|---|---|---|---|---|---|---|---|",
        *[f"| {k} | {CONFIG_DESC[k]} | {v['total']} | {v['searchable']} | {v['p50']:.0f} | {v['p95']:.0f} | {v['max']} "
          f"| {v['s_p50']:.0f} / {v['s_p95']:.0f} | {v['over_480']} |" for k, v in s.items()], "",
        f"- C4: chunk.py `--max-tokens {C4_MAX}` sinh {c4_raw_n} chunk; overlap {C4_OVERLAP} token thêm cho "
        f"{results['C4']['n_overlap']} mảnh -pN (nên một số chunk vượt {C4_MAX} tới tối đa {s['C4']['max']}). "
        "bge-m3 nhận tới 8192 token nên không bị cắt; nếu đổi sang multilingual-e5 (512) thì C4 KHÔNG dùng được.",
        f"- C3: {results['C3']['n_merged_groups']} nhóm gộp, bỏ đi {s['C2']['total'] - s['C3']['total']} chunk.", "",
        "## 7. Chi tiết rò rỉ 331 và q010", "",
        *[f"- {k}: rò rỉ {v['leak_q']}/{v['n_trap']} câu" + (" — " + "; ".join(v["leak_detail"]) if v["leak_detail"]
                                                                else "") for k, v in results.items()], "",
        *[f"- q010 / {k}: {fmt_q010(v['q010'])} — chunk phủ: `{v['q010']['chunk']}`" for k, v in results.items()],
        "",
    ]
    return "\n".join(out)


# ----------------------------------------------------------------------------- điều phối
def build_configs() -> tuple[dict[str, list[dict[str, Any]]], int]:
    c2 = load_jsonl(DATA / "chunks.jsonl")
    c4_raw = run_chunk_py(C4_MAX)
    return ({"C1": build_fixed("clean"), "C1-ocr": build_fixed("ocr"), "C2": c2, "C3": build_merged(c2),
             "C4": add_overlap(c4_raw, C4_OVERLAP)}, len(c4_raw))


def compare_raw_lists(recs: list[dict]) -> tuple[int, list[str]]:
    ref = {r["id"]: r["ranked"] for r in json.loads(RAW_V2.read_text(encoding="utf-8")) if r["mode"] == "hybrid"}
    diff = [r["id"] for r in recs if ref.get(r["id"]) != r["top"]]
    return len(recs) - len(diff), diff


def run_all(only: Sequence[str]) -> tuple[dict[str, dict], int]:
    items = json.loads(GOLDEN.read_text(encoding="utf-8"))["items"]
    base = {c["chunk_id"]: c for c in load_jsonl(DATA / "chunks.jsonl")}
    qv = embed_cached([it["question"] for it in items], "queries")
    qvecs = {it["id"]: qv[i] for i, it in enumerate(items)}
    configs, c4_raw_n = build_configs()
    results = {}
    for name in [n for n in CONFIG_ORDER if n in only]:
        chunks = configs[name]
        corpus = Corpus(name, chunks, embed_cached([c["text"] for c in chunks], name.replace("-", "_")))
        recs = evaluate(corpus, items, qvecs, base)
        leaks = [r for r in recs if "leak" in r]
        res = {"recs": recs, "stats": corpus_stats(corpus), "n_trap": len(leaks),
               "leak_q": sum(bool(r["leak"]) for r in leaks),
               "leak_detail": [f"{r['id']}: {', '.join(r['leak'])}" for r in leaks if r["leak"]],
               "q010": next(r["q010"] for r in recs if r["id"] == Q010_ID),
               "n_overlap": sum("overlap_tokens" in c for c in chunks),
               "n_merged_groups": sum("merged_from" in c for c in chunks)}
        if name == "C2":
            res["same_lists"], res["diff_lists"] = compare_raw_lists(recs)
        results[name] = res
        print(f"[{name}] xong: {res['stats']}", flush=True)
    return results, c4_raw_n


def main() -> None:
    ap = argparse.ArgumentParser(description="Thí nghiệm chunking in-memory (không LLM, không DB)")
    ap.add_argument("--out", default=str(ROOT / "docs" / "eval" / "exp_chunking.md"))
    ap.add_argument("--details", default=str(CACHE / "details.json"), help="bản ghi từng câu (để audit)")
    ap.add_argument("--configs", nargs="*", default=list(CONFIG_ORDER))
    args = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    gi = CACHE.parent / ".gitignore"
    if not gi.exists():  # .cache/ chưa nằm trong .gitignore của repo: tự bỏ qua cả thư mục cache
        gi.write_text("*\n", encoding="utf-8")
    results, c4_raw_n = run_all(args.configs)
    Path(args.details).write_text(json.dumps({k: {"recs": v["recs"], "stats": v["stats"]} for k, v in results.items()},
                                             ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    if "C2" in results and {"C3", "C4"} <= results.keys():
        Path(args.out).write_text(render(results, c4_raw_n), encoding="utf-8")
        print(f"Đã ghi {args.out}")


if __name__ == "__main__":
    main()

"""Tạo phiếu duyệt golden set: mỗi câu hỏi kèm nội dung chunk đang gắn nhãn và top-5 hybrid.

Người dùng đọc phiếu, đối chiếu PDF gốc, rồi báo câu nào đúng / cần sửa nhãn.
Không gọi DB: đọc kết quả hybrid đã lưu ở eval/results_retrieval.json (chạy run_eval trước;
câu chưa có trong file kết quả sẽ hiện top-5 rỗng).

Chạy: PYTHONPATH=src:. uv run python -m eval.build_review_sheet
"""
from __future__ import annotations

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

SNIPPET_CHARS = 450
Hybrid = Mapping[str, tuple[Sequence[str], float]]


def snippet(text: str, limit: int = SNIPPET_CHARS) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[:limit] + "…"


def _chunk_line(chunk_id: str, chunks: Mapping[str, Mapping[str, Any]]) -> str:
    chunk = chunks.get(chunk_id)
    if chunk is None:
        return f"`{chunk_id}` — **KHÔNG TỒN TẠI trong chunks.jsonl**"
    return f"`{chunk_id}` {chunk['citation']}"


def _item_block(item: Mapping[str, Any], chunks: Mapping[str, Mapping[str, Any]], hybrid: Hybrid) -> list[str]:
    state = "✔ đã duyệt" if item.get("verified") else "chưa duyệt"
    group = item.get("nhom", item.get("type", "?"))
    lines = [f"### {item['id']} · {item['split']} · {group} · {state}", "", f"**Hỏi:** {item['question']}", ""]
    if item.get("ghi_chu"):
        lines += [f"*Ghi chú:* {item['ghi_chu']}", ""]
    ranked, max_dense = hybrid.get(item["id"], ([], 0.0))
    if item["in_scope"]:
        lines.append("**Nhãn hiện tại (`expected_chunk_ids`):**")
        for cid in item["expected_chunk_ids"]:
            lines.append(f"- {_chunk_line(cid, chunks)}")
            if cid in chunks:
                lines.append(f"  > {snippet(chunks[cid]['text'])}")
        if item.get("expected_citations"):
            lines.append(f"Trích dẫn mong đợi: {', '.join(item['expected_citations'])}")
        if item.get("trap_chunk_ids"):
            lines.append(f"Bẫy: {len(item['trap_chunk_ids'])} chunk QĐ 331 đã bị sửa đổi không được xuất hiện")
        lines += ["", "**Hybrid top-5** (✅ = đang nằm trong nhãn):"]
        expected = set(item["expected_chunk_ids"])
        for rank, cid in enumerate(ranked, 1):
            mark = "✅" if cid in expected else "⬜"
            lines.append(f"{rank}. {mark} {_chunk_line(cid, chunks)}")
            if cid not in expected and cid in chunks:
                lines.append(f"   > {snippet(chunks[cid]['text'], 250)}")
    else:
        top = _chunk_line(ranked[0], chunks) if ranked else "(không có)"
        lines.append(f"Ngoài phạm vi. Hybrid top-1: {top}; dense_score cao nhất {max_dense:.3f}")
    lines += ["", "Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi", ""]
    return lines


def build_sheet(items: Sequence[Mapping[str, Any]], chunks: Mapping[str, Mapping[str, Any]], hybrid: Hybrid) -> str:
    done = sum(1 for it in items if it.get("verified"))
    lines = [
        "# Phiếu duyệt golden set (GĐ2)",
        "",
        f"Đã duyệt: {done}/{len(items)}. Nhãn là ỨNG VIÊN do Claude gợi ý; hãy đối chiếu PDF gốc.",
        "",
        "Cách duyệt: với mỗi câu, xem các chunk nhãn có thật sự chứa câu trả lời không, và các chunk ⬜ trong",
        "top-5 có chunk nào cũng trả lời được không (nếu có thì thêm vào nhãn). Chỉ cần báo lại theo dạng:",
        "`q001 đúng`, `q046 thêm <chunk_id>`, `q020 bỏ <chunk_id>`, `q030 bỏ câu`. Câu không nhắc tới = đúng.",
        "",
    ]
    for item in items:
        lines += _item_block(item, chunks, hybrid)
    return "\n".join(lines)


def load_inputs(golden: Path, chunks_path: Path, results: Path) -> tuple[list[dict], dict[str, dict], dict]:
    items = json.loads(golden.read_text(encoding="utf-8"))["items"]
    with chunks_path.open(encoding="utf-8") as fh:
        chunks = {c["chunk_id"]: c for c in map(json.loads, fh)}
    hybrid = {
        r["id"]: (r["ranked"], r["max_dense"])
        for r in json.loads(results.read_text(encoding="utf-8"))
        if r["mode"] == "hybrid"
    }
    return items, chunks, hybrid


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--golden", default="eval/golden_set.json")
    ap.add_argument("--chunks", default="dataset_processed/chunks.jsonl")
    ap.add_argument("--results", default="eval/results_retrieval.json")
    ap.add_argument("--out", default="docs/eval/golden_set_review.md")
    args = ap.parse_args()
    items, chunks, hybrid = load_inputs(Path(args.golden), Path(args.chunks), Path(args.results))
    Path(args.out).write_text(build_sheet(items, chunks, hybrid), encoding="utf-8")
    print(f"Đã ghi {args.out} ({len(items)} câu)")


if __name__ == "__main__":
    main()

"""Test tổng hợp chỉ số đánh giá toàn trình GĐ6 và cơ chế checkpoint/resume/429 (không cần DB, bge-m3 hay Gemini).

Mọi dữ liệu là [MOCK]; con số trong test là số giả lập, không phải nội dung quy chế (RULES.md §1).
"""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from eval import e2e_metrics as em  # noqa: E402
from eval import run_e2e_eval as run  # noqa: E402

PRIMARY = "gemini:model-chinh"

ITEMS = [
    {"id": "q01", "question": "[MOCK] hỏi 1", "split": "dev", "nhom": "nhom_a", "in_scope": True,
     "expected_chunk_ids": ["c1"], "expected_citations": ["[MOCK-1 - Điều 1]"]},
    {"id": "q02", "question": "[MOCK] hỏi 2", "split": "dev", "nhom": "nhom_a", "in_scope": True,
     "expected_chunk_ids": ["c2", "c3"], "expected_citations": ["[MOCK-1 - Điều 2]"]},
    {"id": "q03", "question": "[MOCK] hỏi 3", "split": "test", "nhom": "nhom_b", "in_scope": True,
     "expected_chunk_ids": ["c4"], "expected_citations": ["[MOCK-2 - Điều 1]"], "trap_chunk_ids": ["bay1"]},
    {"id": "q04", "question": "[MOCK] ngoài 1", "split": "dev", "nhom": "ngoai_pham_vi", "in_scope": False,
     "expected_chunk_ids": [], "expected_citations": []},
    {"id": "q05", "question": "[MOCK] ngoài 2", "split": "test", "nhom": "ngoai_pham_vi", "in_scope": False,
     "expected_chunk_ids": [], "expected_citations": []},
    {"id": "q06", "question": "[MOCK] gap", "split": "test", "nhom": "nhom_b", "in_scope": True, "known_gap": True,
     "expected_chunk_ids": ["cgap"], "expected_citations": ["[MOCK-3 - Điều 2]"], "trap_chunk_ids": ["bay1"]},
]
ITEMS_BY_ID = {it["id"]: it for it in ITEMS}
CHUNKS = {
    "c1": {"text": "[MOCK] mức 3,5 và 10 ngày"}, "c2": {"text": "[MOCK] 1.000.000 đồng"},
    "c3": {"text": "[MOCK] khác"}, "c4": {"text": "[MOCK] 2,0 điểm"}, "bay1": {"text": "[MOCK] cũ"},
}


def rec(id_, status, *, top=0.8, provider=PRIMARY, answer="", checks=(), retrieved=(), sources=(), timings=None,
        threshold=0.5, warnings=()):
    item = ITEMS_BY_ID[id_]
    return {
        "id": id_, "split": item["split"], "nhom": item["nhom"], "in_scope": item["in_scope"],
        "known_gap": bool(item.get("known_gap")), "question": item["question"], "status": status, "answer": answer,
        "provider": provider, "top_score": top, "threshold": threshold, "retrieved_ids": list(retrieved),
        "sources": [{"chunk_id": s} for s in sources],
        "citations": [{"raw": raw, "valid": valid, "exact": valid, "chunk_ids": list(ids)} for raw, valid, ids in checks],
        "warnings": list(warnings), "timings_ms": timings or {"retrieve": 300.0, "ttft": 900.0, "total": 3000.0},
    }


@pytest.fixture
def records():
    return [
        rec("q01", "answered", answer="[MOCK] Mức 3,50 trong 10 ngày [MOCK-1 - Điều 1].",
            checks=[("MOCK-1 - Điều 1", True, ["c1"])], retrieved=["c1", "c3"], sources=["c1"]),
        rec("q02", "answered", answer="1. [MOCK] Số 99 [MOCK-1 - Điều 9]",
            checks=[("MOCK-1 - Điều 9", False, []), ("MOCK-1 - Điều 2", True, ["c3"])],
            retrieved=["c3"], sources=["c3"]),
        rec("q03", "refused_llm", top=0.6, answer="[MOCK] từ chối", retrieved=["c4", "bay1"],
            timings={"retrieve": 350.0, "ttft": 800.0, "total": 2000.0}),
        rec("q04", "refused_threshold", top=0.3, provider=None, timings={"retrieve": 320.0, "total": 320.0}),
        rec("q05", "answered", top=0.6, answer="[MOCK] bịa", checks=[("MOCK-9", True, ["c1"])], retrieved=["c1"]),
        rec("q06", "answered", answer="[MOCK] Từ học kỳ 2 năm học 2025-2026.", retrieved=["x"], top=0.7),
    ]


# ---------------- 1 & 2: trả lời / từ chối ----------------

def test_in_scope_by_group_excludes_known_gap_and_out_of_scope(records):
    groups = em.in_scope_by_group(records)
    assert groups["TẤT CẢ"]["n"] == 3 and groups["nhom_a"]["answered"] == 2
    assert groups["nhom_b"]["n"] == 1 and groups["nhom_b"]["refused_llm"] == 1  # q06 (gap) không được đếm


def test_error_records_are_never_counted(records):
    records.append(rec("q01", "error"))
    assert em.in_scope_by_group(records)["TẤT CẢ"]["n"] == 3


def test_out_scope_summary_splits_layer1_layer2_and_wrong_answers(records):
    s = em.out_scope_summary(records)
    assert s["n"] == 2 and s["refused_threshold"] == 1 and s["answered"] == 1 and s["rejected"] == 1


# ---------------- 3: trích dẫn & số liệu ----------------

def test_number_canonicalisation_and_extraction():
    assert em.canonical_number("3,50") == em.canonical_number("3.5") == "3.5"
    assert em.canonical_number("1.000.000") == "1000000"
    assert em.canonical_number("10") == "10"
    text = "1. Mức 3,5 [QĐ 77 - Điều 4]\n2. Tổng 1.000.000 đồng"
    assert em.extract_numbers(text) == ["3.5", "1000000"]  # bỏ số thứ tự đầu dòng và số trong ngoặc trích dẫn


def test_unsupported_numbers_checks_against_retrieved_context():
    assert em.unsupported_numbers("Mức 3,50 và 99", ["[MOCK] 3,5 điểm"]) == ["99"]
    assert em.unsupported_numbers("không có số", ["[MOCK] 1"]) == []


def test_citation_summary_counts_validity_hits_and_numbers(records):
    s = em.citation_summary(records, ITEMS_BY_ID, CHUNKS)
    assert s["n_answers"] == 2 and s["n_checks"] == 3 and s["n_valid"] == 2
    assert s["answers_all_valid"] == 1 and s["answers_no_citation"] == 0
    assert s["id_hit"] == 2 and s["mean_id_recall"] == pytest.approx((1 + 0.5) / 2)
    assert s["text_hit"] == 2  # q01 đúng nguyên văn; q02 khớp "MOCK-1 - Điều 2"
    assert s["retrieved_hit"] == 2
    assert s["answers_with_bad_numbers"] == 1  # q02 có số 99 không nằm trong ngữ cảnh


def test_numbers_from_prompt_metadata_are_not_flagged():
    chunks = {"c1": {"text": "[MOCK] không có số", "ap_dung": "[MOCK] từ 03/5/2021 đến 2026",
                     "citation": "[MOCK-1 - Điều 4]"}}
    row = em.citation_row(rec("q01", "answered", answer="[MOCK] áp dụng từ 03/5/2021, năm 2026 và mức 77",
                              retrieved=["c1"]), ITEMS_BY_ID["q01"], chunks)
    assert row["bad_numbers"] == ["77"]  # năm/ngày nằm trong `ap_dung` mà LLM đã thấy; 77 thì không


def test_citation_row_marks_answer_without_citation():
    row = em.citation_row(rec("q01", "answered", answer="[MOCK] trả lời không trích dẫn", retrieved=["c1"]),
                          ITEMS_BY_ID["q01"], CHUNKS)
    assert not row["has_citation"] and not row["all_valid"] and not row["id_hit"] and row["retrieved_hit"]


# ---------------- 4: bẫy & q040 ----------------

def test_trap_leaks_report_retrieved_and_cited(records):
    leaks = em.trap_leaks(records, ITEMS_BY_ID)
    assert leaks["n"] == 2 and leaks["retrieved"] == ["q03"] and leaks["cited"] == []
    records[2]["sources"].append({"chunk_id": "bay1"})
    assert em.trap_leaks(records, ITEMS_BY_ID)["cited"] == ["q03"]


def test_trap_leaks_ignores_error_records(records):
    records[2]["status"] = "error"
    assert em.trap_leaks(records, ITEMS_BY_ID)["n"] == 1


def test_semester_regex_is_surface_check_only():
    ok = em.mentions_semester_2_2025_2026("Áp dụng từ Học kỳ 2 năm học 2025 - 2026.")
    assert ok == {"hoc_ky_2": True, "nam_hoc_2025_2026": True}
    assert em.mentions_semester_2_2025_2026("Từ học kỳ 1 năm học 2024-2025") == {
        "hoc_ky_2": False, "nam_hoc_2025_2026": False}
    assert em.mentions_semester_2_2025_2026("HK II 2025/2026") == {"hoc_ky_2": True, "nam_hoc_2025_2026": True}


# ---------------- 5: độ trễ ----------------

def test_latency_counts_only_primary_provider_llm_calls(records):
    records.append(rec("q01", "answered", provider="openai_compat:khac",
                       timings={"retrieve": 1.0, "ttft": 1.0, "total": 9e9}))
    lat = em.latency_summary(records, PRIMARY)
    # câu do model chính trả lời: q01, q02, q03, q05, q06 (bỏ câu Lớp 1 và câu của model khác)
    assert lat["ttft"]["n"] == 5 and lat["other_provider"]["n"] == 1
    assert lat["total"]["p95"] < 9e9
    assert lat["retrieve_all"]["n"] == len(records)


def test_latency_empty_has_none_percentiles():
    assert em.latency_summary([], PRIMARY)["ttft"] == {"n": 0, "p50": None, "p95": None}


# ---------------- 6: độ nhạy ngưỡng ----------------

def test_outcome_at_threshold_reuses_layer2_and_flags_unknown():
    r = rec("q01", "answered", top=0.56)
    assert em.outcome_at_threshold(r, 0.50) == "answered"
    assert em.outcome_at_threshold(r, 0.57) == "refused_threshold"
    blocked = rec("q04", "refused_threshold", top=0.3, threshold=0.5)
    assert em.outcome_at_threshold(blocked, 0.57) == "refused_threshold"
    assert em.outcome_at_threshold(blocked, 0.2) is None  # ngưỡng thấp hơn lúc chạy: chưa từng gửi LLM
    assert em.outcome_at_threshold({"status": "answered", "top_score": None}, 0.5) == "refused_threshold"


def test_sensitivity_table_flips_borderline_questions(records):
    records[0]["top_score"] = 0.56  # q01 trả lời được ở 0,50 và 0,55 nhưng bị chặn ở 0,57
    rows = {r["threshold"]: r for r in em.sensitivity_table(records)}
    assert rows[0.50]["in"]["answered"] == 2 and rows[0.55]["in"]["answered"] == 2
    assert rows[0.57]["in"]["answered"] == 1 and rows[0.57]["in"]["refused_threshold"] == 1
    # câu ngoài phạm vi: q04 (0,3) luôn bị Lớp 1 chặn; q05 (0,6) vẫn lọt qua cả 0,57 nên vẫn trả lời sai
    assert rows[0.57]["out"]["refused_threshold"] == 1 and rows[0.57]["out"]["answered"] == 1
    assert all(r["in"]["unknown"] == 0 and r["out"]["unknown"] == 0 for r in rows.values())


def test_coverage_counts_done_per_split(records):
    cov = em.coverage(records[:3] + [rec("q04", "error")], ITEMS)
    assert cov["all"] == (3, 6) and cov["dev"] == (2, 3) and cov["test"] == (1, 3)


# ---------------- checkpoint / resume / 429 ----------------

def result(status="answered", warnings=(), provider=PRIMARY):
    return {"status": status, "answer": "[MOCK]", "provider": provider, "top_score": 0.8, "threshold": 0.5,
            "retrieved_ids": [], "sources": [], "citations": [], "warnings": list(warnings),
            "timings_ms": {"retrieve": 1.0, "total": 2.0}}


def test_select_pending_filters_split_done_and_limit():
    assert [i["id"] for i in run.select_pending(ITEMS, "test", set(), None)] == ["q03", "q05", "q06"]
    assert [i["id"] for i in run.select_pending(ITEMS, "dev", {"q01"}, None)] == ["q02", "q04"]
    assert [i["id"] for i in run.select_pending(ITEMS, "all", set(), 2)] == ["q01", "q02"]


def test_run_batch_checkpoints_after_every_question(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    written_before_each_call = []

    def ask(q):
        written_before_each_call.append(len(em.load_records(ckpt)))
        return result()
    summary = run.run_batch(ask, ITEMS[:3], ckpt, log=lambda m: None)
    assert written_before_each_call == [0, 1, 2] and summary["done"] == 3
    saved = em.load_records(ckpt)
    assert [r["id"] for r in saved] == ["q01", "q02", "q03"] and saved[0]["nhom"] == "nhom_a" and "ts" in saved[0]


def test_quota_429_stops_cleanly_without_saving_that_question(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    calls = []

    def ask(q):
        calls.append(q)
        if len(calls) == 3:
            return result("error", warnings=["Tất cả provider LLM đều lỗi: gemini:x: HTTP 429 RESOURCE_EXHAUSTED"])
        return result()
    summary = run.run_batch(ask, ITEMS, ckpt, log=lambda m: None)
    assert summary["quota_stop"] and summary["stopped_at"] == "q03" and summary["done"] == 2
    assert len(calls) == 3  # không hỏi tiếp sau 429
    assert [r["id"] for r in em.load_records(ckpt)] == ["q01", "q02"]  # giữ nguyên câu đã chạy


def test_non_quota_error_is_skipped_not_saved_and_run_continues(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    answers = iter([result("error", warnings=["gemini:x: timeout"]), result()])
    summary = run.run_batch(lambda q: next(answers), ITEMS[:2], ckpt, log=lambda m: None)
    assert summary["errors"] == ["q01"] and summary["done"] == 1 and not summary["quota_stop"]
    assert [r["id"] for r in em.load_records(ckpt)] == ["q02"]


def test_resume_runs_only_missing_questions(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    run.run_batch(lambda q: result(), ITEMS[:2], ckpt, log=lambda m: None)
    done = {r["id"] for r in em.load_records(ckpt)}
    pending = run.select_pending(ITEMS, "all", done, None)
    asked = []
    run.run_batch(lambda q: asked.append(q) or result(), pending, ckpt, log=lambda m: None)
    assert asked == [it["question"] for it in ITEMS[2:]] and len(em.load_records(ckpt)) == len(ITEMS)


def test_pause_only_after_calls_that_used_llm(tmp_path):
    sleeps = []
    answers = iter([result(provider=None), result()])
    run.run_batch(lambda q: next(answers), ITEMS[:2], tmp_path / "r.jsonl", pause_s=5, log=lambda m: None,
                  sleep=sleeps.append)
    assert sleeps == [5]


def test_checkpoint_lines_are_valid_json_and_missing_file_is_empty(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    run.append_record(ckpt, {"id": "q01", "status": "answered", "ghi_chu": "[MOCK] tiếng Việt có dấu"})
    assert json.loads(ckpt.read_text(encoding="utf-8").strip())["ghi_chu"] == "[MOCK] tiếng Việt có dấu"
    assert em.load_records(tmp_path / "khong-co.jsonl") == []


# ---------------- báo cáo & CLI ----------------

META = {"primary": "model-chinh", "primary_provider": PRIMARY, "thinking": "minimal", "threshold": 0.5, "top_k": 5}


def test_report_has_six_sections_and_reports_gap_question(records):
    text = run.render_report(records, ITEMS, CHUNKS, META)
    for heading in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5.", "## 6.", "## Phụ lục"):
        assert heading in text
    assert "ĐẦY ĐỦ" in text and "SƠ BỘ" not in text
    assert "nêu \"học kỳ 2\": **có**" in text and "nêu \"2025-2026\": **có**" in text
    assert "Chunk bẫy lọt vào ngữ cảnh truy xuất: **1/2**" in text


def test_report_marks_incomplete_runs_and_missing_gap_question(records):
    text = run.render_report([r for r in records if r["id"] != "q06"], ITEMS, CHUNKS, META)
    assert "SƠ BỘ" in text and "Chưa chạy `q040`" in text


def test_main_refuses_to_overwrite_existing_checkpoint_without_resume(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    ckpt.write_text('{"id": "q01", "status": "answered"}\n', encoding="utf-8")
    golden = tmp_path / "g.json"
    golden.write_text(json.dumps({"items": ITEMS}), encoding="utf-8")
    with pytest.raises(SystemExit, match="resume"):
        run.main(["--golden", str(golden), "--checkpoint", str(ckpt), "--split", "test",
                  "--out", str(tmp_path / "out.md")])


def test_main_report_only_writes_report_from_checkpoint(tmp_path, records):
    ckpt = tmp_path / "r.jsonl"
    ckpt.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")
    golden = tmp_path / "g.json"
    golden.write_text(json.dumps({"items": ITEMS}), encoding="utf-8")
    chunks = tmp_path / "c.jsonl"
    chunks.write_text("\n".join(json.dumps({"chunk_id": k, **v}) for k, v in CHUNKS.items()), encoding="utf-8")
    out = tmp_path / "out.md"
    code = run.main(["--report-only", "--golden", str(golden), "--checkpoint", str(ckpt), "--chunks", str(chunks),
                     "--out", str(out)])
    assert code == 0 and "## 6." in out.read_text(encoding="utf-8")


# ---------------- model chính theo LLM_PROVIDER_CHAIN ----------------

CHAIN = "openai_compat:mock/a, gemini:mock-b"


def settings(monkeypatch, chain, compat_key="test-key"):
    from rag.config import Settings

    for key, value in {"GEMINI_API_KEY": "test-key", "FALLBACK_API_KEY": compat_key, "GEMINI_MODEL": "model-chinh",
                       "LLM_FALLBACK_PROVIDER": "none", "LLM_PROVIDER_CHAIN": chain}.items():
        monkeypatch.setenv(key, value)
    return Settings(_env_file=None)


@pytest.mark.parametrize("chain,primary,label", [
    ("", PRIMARY, "model-chinh"), (CHAIN, "openai_compat:mock/a", "openai_compat:mock/a")])
def test_report_meta_and_strict_primary_follow_configured_chain(monkeypatch, records, chain, primary, label):
    from rag.generation.llm_client import build_llm_client

    s = settings(monkeypatch, chain)
    meta = run.report_meta(s)
    assert (meta["primary_provider"], meta["primary"]) == (primary, label)
    llm = run.primary_only(build_llm_client(s), meta["primary_provider"])
    assert llm.provider_names == (primary,)
    text = run.render_report(records, ITEMS, CHUNKS, {**meta, "checkpoint": "eval/rieng.jsonl"})
    assert f"Model chính: `{label}`" in text and "`eval/rieng.jsonl`" in text and f"do `{primary}` trả lời" in text
    assert ("`LLM_PROVIDER_CHAIN`" in text) is bool(chain)


def test_strict_primary_stops_when_first_tier_was_skipped(monkeypatch):
    from rag.generation.llm_client import build_llm_client

    s = settings(monkeypatch, CHAIN, compat_key="")
    with pytest.raises(SystemExit, match="mock-b"):
        run.primary_only(build_llm_client(s), run.report_meta(s)["primary_provider"])


@pytest.mark.parametrize("code", ["402", "403", "429"])
def test_out_of_credit_stops_batch(code):
    assert run.hit_quota(result("error", warnings=[f"openai_compat:mock/a: HTTP {code}"]))


@pytest.mark.parametrize("option", ["--checkpoint", "--out"])
def test_main_never_touches_default_files_of_another_model(tmp_path, monkeypatch, option):
    from rag.config import get_settings

    ckpt, out = tmp_path / "v2.jsonl", tmp_path / "v2.md"
    ckpt.write_text(json.dumps({"id": "q01", "status": "answered", "provider": PRIMARY}) + "\n", encoding="utf-8")
    out.write_text("- Model chính: `model-chinh`", encoding="utf-8")
    before = (ckpt.read_bytes(), out.read_bytes())
    monkeypatch.setattr(run, "CHECKPOINT", str(ckpt))
    monkeypatch.setattr(run, "REPORT", str(out))
    settings(monkeypatch, CHAIN)
    get_settings.cache_clear()
    other = {"--checkpoint": ["--checkpoint", str(ckpt), "--out", str(tmp_path / "x.md")],
             "--out": ["--checkpoint", str(tmp_path / "x.jsonl"), "--out", str(out)]}[option]
    try:
        with pytest.raises(SystemExit, match=option):
            run.main(["--fresh", *other])
    finally:
        get_settings.cache_clear()
    assert (ckpt.read_bytes(), out.read_bytes()) == before

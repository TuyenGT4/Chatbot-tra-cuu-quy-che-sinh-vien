"""Test đánh giá hội thoại đa lượt (không cần API, DB, bge-m3 hay LLM thật).

Mọi dữ liệu là [MOCK]; không chứa nội dung quy chế thật (RULES.md §1).
"""
import json
import os
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from eval import run_multiturn_eval as mt  # noqa: E402

PRIMARY = "gemini:model-chinh"

CHAINS = [
    {"id": "c1", "turns": [
        {"kind": "first", "in_scope": True, "question": "[MOCK] hỏi 1", "expected_chunk_ids": ["a"],
         "rewrite_must_contain": []},
        {"kind": "followup", "in_scope": True, "question": "[MOCK] còn cái đó?", "ideal_standalone": "[MOCK] đủ ý",
         "expected_chunk_ids": ["b"], "rewrite_must_contain": ["chủ đề mock"], "rewrite_must_not_contain": ["nhiễm"]},
    ]},
    {"id": "c2", "turns": [
        {"kind": "first", "in_scope": True, "question": "[MOCK] hỏi 2", "expected_chunk_ids": ["c"],
         "rewrite_must_contain": []},
        {"kind": "topic_switch_out", "in_scope": False, "question": "[MOCK] ngoài phạm vi",
         "expected_chunk_ids": [], "rewrite_must_contain": []},
    ]},
]


def _sse(events):
    out = []
    for name, data in events:
        out += [f"event: {name}", f"data: {json.dumps(data, ensure_ascii=False)}", ""]
    return out


def _result(session, question, retrieved, status="answered", provider=PRIMARY, rewritten=False, turn=1):
    timings = {"retrieve": 100.0, "wall": 1000.0 * turn}
    if provider:
        timings["ttft"] = 500.0
    if turn > 1:
        timings["rewrite"] = 300.0
    return {"session_id": session, "standalone_question": question, "rewritten": rewritten,
            "rewrite_reason": "ok" if rewritten else "first_turn", "top_score": 0.7, "passed_threshold": True,
            "retrieved_ids": retrieved, "status": status, "answer": "[MOCK] trả lời", "provider": provider,
            "citations": [{"raw": "[MOCK]", "valid": True}], "timings_ms": timings, "error": None}


class FakeAPI:
    """Giả lập API: tạo phiên, mỗi phiên nhớ lịch sử; có thể trả lỗi ở lần chat thứ N (đếm toàn cục)."""

    def __init__(self, fail_at=None, fail_status="error", provider=PRIMARY):
        self.calls, self.sessions, self.fail_at, self.fail_status, self.provider = 0, {}, fail_at, fail_status, provider

    def create_session(self):
        sid = f"s{len(self.sessions) + 1}"
        self.sessions[sid] = []
        return sid

    def chat(self, message, session_id):
        self.calls += 1
        if self.fail_at == self.calls:
            if self.fail_status == "error":
                return {"status": "error", "error": {"code": "llm_unavailable"}}
            return {"status": "http_error", "http_status": self.fail_status, "error": "x"}
        hist = self.sessions[session_id]
        hist.append(message)
        if "ngoài" in message:
            return _result(session_id, message, ["z"], status="refused_threshold", provider=None, turn=2)
        if len(hist) == 1:
            return _result(session_id, message, ["a", "c"], provider=self.provider)
        return _result(session_id, f"{message} chủ đề mock", ["b"], provider=self.provider, rewritten=True, turn=2)


def _quiet():
    return {"log": lambda _m: None, "sleep": lambda _s: None}


def test_parse_sse_and_collect_turn_builds_full_result():
    lines = _sse([
        ("meta", {"session_id": "s1"}),
        ("delta", {"text": "Xin "}), ("delta", {"text": "chào"}),
        ("sources", {"status": "answered", "answer": "Xin chào", "sources": [{"chunk_id": "a"}], "citations": [],
                     "warnings": []}),
        ("done", {"session_id": "s1", "message_id": 9, "status": "answered"}),
    ])
    res = mt.collect_turn(mt.parse_sse(lines))
    assert res["answer_stream"] == "Xin chào" and res["answer"] == "Xin chào"
    assert res["source_ids"] == ["a"]
    assert res["events"] == ["meta", "delta", "delta", "sources", "done"]
    assert res["session_id"] == "s1" and res["message_id"] == 9


def _saved(**over):
    """Dòng trả lời như `PgOpsRepository.trace` đọc từ chat_messages."""
    return {"status": "answered", "question": "[MOCK] còn cái đó?", "standalone_question": "[MOCK] câu độc lập",
            "top_score": 0.61, "provider": PRIMARY, "timings_ms": {"wall": 12.0},
            "retrieval_trace": {"threshold": 0.5, "rewrite_reason": "ok", "chunks": [{"chunk_id": "a"}]}, **over}


def test_diagnostics_maps_saved_message():
    assert mt.diagnostics(_saved()) == {
        "status": "answered", "standalone_question": "[MOCK] câu độc lập", "rewritten": True, "rewrite_reason": "ok",
        "top_score": 0.61, "passed_threshold": True, "retrieved_ids": ["a"], "provider": PRIMARY,
        "timings_ms": {"wall": 12.0}}
    kept = mt.diagnostics(_saved(standalone_question=None, top_score=0.3, status="refused_threshold", provider=None,
                                 timings_ms=None))
    assert kept["standalone_question"] == "[MOCK] còn cái đó?" and kept["rewritten"] is False
    assert kept["passed_threshold"] is False and kept["timings_ms"] == {}
    assert mt.diagnostics(_saved(top_score=None))["passed_threshold"] is False


def test_collect_turn_marks_error_event():
    res = mt.collect_turn(mt.parse_sse(_sse([("error", {"code": "llm_unavailable", "message": "x"})])))
    assert res["status"] == "error" and res["error"]["code"] == "llm_unavailable"


def test_score_turn_flags_hit_rewrite_refusal_fallback_and_citations():
    spec = CHAINS[0]["turns"][1]
    good = mt.score_turn(spec, _result("s", "[MOCK] Chủ Đề Mock", ["b"], provider="openai_compat:x"), PRIMARY)
    assert good == {"hit": True, "rewrite_ok": True, "refusal_ok": None, "wrongly_refused": False,
                    "fallback_used": True, "n_citations": 1, "n_valid_citations": 1}
    polluted = mt.score_turn(spec, _result("s", "chủ đề mock bị nhiễm", ["b"]), PRIMARY)
    assert polluted["rewrite_ok"] is False  # có từ khóa cấm của chủ đề cũ
    bad = mt.score_turn(spec, _result("s", "khác", ["q"], status="refused_threshold", provider=None), PRIMARY)
    assert bad["hit"] is False and bad["rewrite_ok"] is False and bad["wrongly_refused"] is True
    out = mt.score_turn(CHAINS[1]["turns"][1], _result("s", "x", ["z"], status="refused_llm"), PRIMARY)
    assert out["refusal_ok"] is True and out["hit"] is None and out["rewrite_ok"] is None


def test_score_turn_doc_level_hit_for_known_gap():
    spec = {"kind": "followup", "in_scope": True, "expected_chunk_ids": [], "expected_doc_ids": ["docx"]}
    assert mt.score_turn(spec, {"retrieved_ids": ["docy#1", "docx#pl"]}, None)["hit"] is True
    assert mt.score_turn(spec, {"retrieved_ids": ["docy#1"]}, None)["hit"] is False


def test_run_all_creates_one_session_per_chain_and_delays_each_turn(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    slept = []
    summary = mt.run_all(FakeAPI(), CHAINS, ckpt, PRIMARY, delay_s=2.0, log=lambda _m: None, sleep=slept.append)
    active = mt.active_records(mt.load_records(ckpt))
    assert summary == {"turns": 4, "stopped": None}
    assert [r["turn"] for r in active["c1"]] == [1, 2]
    assert active["c1"][0]["session_id"] == active["c1"][1]["session_id"] == "s1"
    assert active["c2"][0]["session_id"] == "s2"
    assert active["c1"][1]["rewritten_query"].endswith("chủ đề mock") and active["c1"][0]["rewritten_query"] is None
    assert slept == [2.0] * 4


def test_resume_continues_same_session_after_llm_error(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    api = FakeAPI(fail_at=2)
    first = mt.run_all(api, CHAINS, ckpt, PRIMARY, **_quiet())
    assert first["stopped"] and first["turns"] == 1  # lượt lỗi không được ghi
    again = mt.run_all(api, CHAINS, ckpt, PRIMARY, **_quiet())
    active = mt.active_records(mt.load_records(ckpt))
    assert again["stopped"] is None and again["turns"] == 3
    assert active["c1"][1]["session_id"] == active["c1"][0]["session_id"]
    assert mt.run_all(api, CHAINS, ckpt, PRIMARY, **_quiet())["turns"] == 0  # chuỗi xong thì bỏ qua


def test_resume_restarts_chain_when_session_gone(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    mt.append_record(ckpt, {"chain_id": "c1", "turn": 1, "session_id": "cu", "kind": "first"})
    api = FakeAPI(fail_at=1, fail_status=404)
    api.sessions["cu"] = []
    summary = mt.run_all(api, CHAINS[:1], ckpt, PRIMARY, **_quiet())
    active = mt.active_records(mt.load_records(ckpt))
    assert summary["turns"] == 2 and [r["turn"] for r in active["c1"]] == [1, 2]
    assert active["c1"][0]["session_id"] != "cu"


def test_http_error_other_than_404_stops_run(tmp_path):
    summary = mt.run_all(FakeAPI(fail_at=1, fail_status=500), CHAINS, tmp_path / "r.jsonl", PRIMARY, **_quiet())
    assert summary["turns"] == 0 and "500" in summary["stopped"]


def test_baseline_no_rewrite_only_in_scope_followups():
    rows = mt.baseline_no_rewrite(CHAINS, lambda q: (["b"], 0.7) if "đủ ý" in q else (["x"], 0.4), 0.5)
    assert rows == [{"chain_id": "c1", "turn": 2, "raw_hit": False, "raw_ids": ["x"], "raw_top_dense": 0.4,
                     "raw_passes_threshold": False, "ideal_hit": True, "ideal_ids": ["b"]}]


def test_latency_table_splits_turns_and_adds_rewrite_to_ttft(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    mt.run_all(FakeAPI(), CHAINS, ckpt, PRIMARY, providers=[PRIMARY, "openai_compat:x"], **_quiet())
    rows = {(k, g): v for k, g, v in mt.latency_table(mt.active_records(mt.load_records(ckpt)), PRIMARY)}
    g = mt.GROUP_UNKNOWN  # FakeAPI không kèm log server nên provider bước rewrite là "không rõ"
    assert rows[("rewrite (lượt 2)", g)]["n"] == 1  # lượt 2 của c2 (FakeAPI) không gọi rewrite nên không tính
    assert rows[("retrieve (mọi lượt)", "mọi lượt (không gọi LLM)")]["n"] == 4
    assert rows[("TTFT lượt 1", mt.GROUP_PRIMARY)]["n"] == 2
    assert rows[("TTFT lượt 2 (sau rewrite)", mt.GROUP_PRIMARY)]["n"] == 1  # lượt Lớp 1 không có TTFT
    assert rows[("rewrite + TTFT lượt 2", g)]["p50"] == pytest.approx(800.0)


def _rec(turn, rewrite, generate, ttft, rewrite_ms=300.0):
    return {"chain_id": f"c{ttft}", "turn": turn, "session_id": f"s{ttft}", "rewrite_provider": rewrite,
            "generate_provider": generate, "provider": generate,
            "timings_ms": {"ttft": ttft, "rewrite": rewrite_ms, "retrieve": 10.0, "wall": ttft + 1}}


def test_latency_table_keeps_fallback_numbers_out_of_gemini_rows():
    fb = "openai_compat:x"
    active = {"a": [_rec(2, PRIMARY, PRIMARY, 1000.0)], "b": [_rec(2, fb, PRIMARY, 2000.0)],
              "c": [_rec(2, PRIMARY, fb, 9000.0)]}
    rows = {(k, g): v for k, g, v in mt.latency_table(active, PRIMARY)}
    assert rows[("TTFT lượt 2 (sau rewrite)", mt.GROUP_PRIMARY)]["n"] == 2  # theo provider của chính bước generate
    assert rows[("TTFT lượt 2 (sau rewrite)", mt.GROUP_FALLBACK)]["p50"] == pytest.approx(9000.0)
    assert rows[("rewrite (lượt 2)", mt.GROUP_FALLBACK)]["n"] == 1
    assert rows[("wall lượt 2", mt.GROUP_PRIMARY)]["n"] == 1  # chỉ lượt mà mọi bước đều do Gemini
    assert rows[("wall lượt 2", mt.GROUP_FALLBACK)]["n"] == 2


LOG_RW = f"WARNING LLM {PRIMARY} {mt.LOG_GENERATE_FALLBACK}: {PRIMARY}: HTTP 504"
LOG_GEN = f"WARNING LLM {PRIMARY} {mt.LOG_STREAM_FALLBACK}: {PRIMARY}: timeout"


@pytest.mark.parametrize("reason,log,rewrite,hops", [
    ("first_turn", [], None, 0),
    ("ok", [], PRIMARY, 0),
    ("ok", [LOG_RW], "openai_compat:x", 0),
    ("ok", [LOG_RW, LOG_GEN], "openai_compat:x", 1),
    ("ok", [LOG_GEN], PRIMARY, 1),
    ("llm_error", [LOG_RW], "lỗi mọi provider (dùng câu gốc)", 0),
    ("ok", None, "không rõ (chạy không kèm --api-log)", None),
])
def test_step_providers_reads_rewrite_provider_from_server_log(reason, log, rewrite, hops):
    res = {"rewrite_reason": reason, "provider": "openai_compat:x" if hops else PRIMARY, "server_log": log}
    out = mt.step_providers(res, [PRIMARY, "openai_compat:x"])
    assert out["rewrite_provider"] == rewrite and out["generate_fallback_hops"] == hops
    assert out["generate_provider"] == res["provider"]


def _read(message_id):
    return mt.diagnostics(_saved())


def test_http_api_collects_only_new_server_log_lines(tmp_path):
    log = tmp_path / "api.log"
    log.write_text("INFO cũ\n" + LOG_RW + "\n", encoding="utf-8")  # dòng của lượt trước: không được tính
    body = "\n".join(_sse([("done", {"session_id": "s1", "message_id": 1, "status": "answered"})])) + "\n"

    import httpx

    def handler(request):
        with log.open("a", encoding="utf-8") as fh:
            fh.write("INFO 200 OK\n" + LOG_GEN + "\n")
        return httpx.Response(200, text=body)
    api = mt.HttpChatAPI("http://mock", _read, transport=httpx.MockTransport(handler), log_path=log)
    assert api.chat("[MOCK] hỏi", "s1")["server_log"] == [LOG_GEN]
    assert "server_log" not in mt.HttpChatAPI("http://mock", _read, transport=httpx.MockTransport(handler)).chat("q", "s")


class _Prov:
    def __init__(self, name, text="OK"):
        self.name, self.text = name, text

    def generate(self, system, user):
        return self.text

    def stream(self, system, user):
        yield self.text


def test_check_fallback_routes_to_second_provider():
    from rag.generation.llm_client import FallbackLLMClient

    settings = SimpleNamespace(llm_fallback_provider="openai_compat")
    res = mt.check_fallback(settings, FallbackLLMClient([_Prov("chinh"), _Prov("du_phong")]))
    assert res["ok"] is True and res["generate_provider"] == "du_phong" == res["stream_provider"]
    assert res["generate_fallback_errors"] and "429" in res["generate_fallback_errors"][0]


def test_check_fallback_reports_missing_fallback():
    from rag.generation.llm_client import FallbackLLMClient

    res = mt.check_fallback(SimpleNamespace(llm_fallback_provider="none"), FallbackLLMClient([_Prov("chinh")]))
    assert res["ok"] is False and "dự phòng" in res["error"]


def test_render_report_tables_and_partial_banner(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    mt.run_all(FakeAPI(provider="openai_compat:x"), CHAINS[:1], ckpt, PRIMARY, **_quiet())
    meta = {"api": "http://mock", "primary": PRIMARY, "chain": [PRIMARY, "openai_compat:x"]}
    base = mt.baseline_no_rewrite(CHAINS, lambda q: (["x"], 0.4), 0.5)
    fb = {"ok": True, "configured_chain": [PRIMARY, "openai_compat:x"], "ts": "t"}
    report = mt.render_report(CHAINS, mt.load_records(ckpt), meta, base, fb)
    assert "SƠ BỘ" in report and "2/4 lượt" in report
    assert "| c2 | [MOCK] hỏi 2 | [MOCK] ngoài phạm vi | (chưa chạy)" in report
    assert "vừa trúng chunk kỳ vọng vừa qua Lớp 1 ở 0/1" in report
    assert "c1#1, c1#2" in report and "**ĐẠT**" in report and "rewrite + TTFT lượt 2" in report
    assert "Provider thực sự phục vụ từng bước" in report and "| c1#2 |" in report


@pytest.mark.parametrize("kind,chain", [
    ("gemini", ["gemini:a", "gemini:b"]), ("openai_compat", ["gemini:a", "openai_compat:f"]), ("none", ["gemini:a"])])
def test_settings_meta_lists_fallback_chain(kind, chain):
    s = SimpleNamespace(gemini_model="a", gemini_fallback_model="b", llm_fallback_provider=kind,
                        fallback_api_key="k", fallback_model="f")
    meta = mt.settings_meta(s, "http://x")
    assert meta["chain"] == chain and f"LLM_FALLBACK_PROVIDER={kind}" in meta["fallback_env"]
    if kind == "openai_compat":
        assert "openai_compat:f" in meta["fallback_env"] and "KHÔNG phải `gemini:b`" in meta["fallback_env"]


def test_settings_meta_uses_provider_chain_over_legacy_variables():
    s = SimpleNamespace(gemini_model="a", gemini_fallback_model="b", llm_fallback_provider="gemini",
                        fallback_api_key="k", fallback_model="f",
                        llm_provider_chain="openai_compat:mock/x,openai_compat:mock/y,gemini:z")
    meta = mt.settings_meta(s, "http://x")
    assert meta["primary"] == "openai_compat:mock/x"
    assert meta["chain"] == ["openai_compat:mock/x", "openai_compat:mock/y", "gemini:z"]
    assert "LLM_PROVIDER_CHAIN" in meta["fallback_env"] and "LLM_FALLBACK_PROVIDER" not in meta["fallback_env"]
    fb = {"ok": True, "configured_chain": ["gemini:a", "openai_compat:f"]}
    report = mt.render_report(CHAINS, [], meta, None, fb)
    assert "Model chính: `openai_compat:mock/x`" in report and "đo với chuỗi khác" in report


def test_main_refuses_default_report_of_another_model(tmp_path, monkeypatch):
    from rag.config import get_settings

    out = tmp_path / "chinh-thuc.md"
    out.write_text("- Model chính: `gemini:model-cu`", encoding="utf-8")
    monkeypatch.setattr(mt, "REPORT", str(out))
    monkeypatch.setenv("LLM_PROVIDER_CHAIN", "openai_compat:mock/x")
    get_settings.cache_clear()
    try:
        with pytest.raises(SystemExit, match="--out"):
            mt.main(["--report-only", "--checkpoint", str(tmp_path / "r.jsonl"), "--out", str(out)])
    finally:
        get_settings.cache_clear()
    assert out.read_text(encoding="utf-8") == "- Model chính: `gemini:model-cu`"


def _transport(responses):
    import httpx

    seen = []

    def handler(request):
        seen.append((request.method, request.url.path, json.loads(request.content) if request.content else None))
        status, body, headers = responses.pop(0)
        return httpx.Response(status, text=body, headers=headers)
    return httpx.MockTransport(handler), seen


def test_http_api_creates_session_streams_sse_and_retries_once_on_rate_limit():
    body = "\n".join(_sse([
        ("meta", {"session_id": "s9"}),
        ("delta", {"text": "[MOCK] từ chối"}),
        ("sources", {"status": "refused", "answer": "[MOCK] từ chối", "sources": []}),
        ("done", {"session_id": "s9", "message_id": 7, "status": "refused"})])) + "\n"
    transport, seen = _transport([(201, '{"session_id": "s9", "created_at": "2026-01-01T00:00:00Z"}', {}),
                                  (429, "", {"Retry-After": "1"}), (200, body, {})])
    slept, read = [], []

    def read_diagnostics(message_id):
        read.append(message_id)
        return mt.diagnostics(_saved(status="refused_threshold", provider=None))
    api = mt.HttpChatAPI("http://mock", read_diagnostics, transport=transport, sleep=slept.append)
    sid = api.create_session()
    res = api.chat("[MOCK] hỏi", sid)
    assert sid == "s9" and res["status"] == "refused_threshold" and res["session_id"] == "s9"
    assert slept == [1.0] and read == [7]  # status gốc lấy từ DB, SSE chỉ có `refused`
    assert seen[0][:2] == ("POST", "/api/sessions")
    assert seen[-1] == ("POST", "/api/chat", {"message": "[MOCK] hỏi", "session_id": "s9"})


def test_http_api_errors():
    transport, _ = _transport([(500, "x", {}), (404, '{"detail":"x"}', {})])
    api = mt.HttpChatAPI("http://mock", _read, transport=transport)
    with pytest.raises(mt.StopRun):
        api.create_session()
    res = api.chat("[MOCK] hỏi", "khong-co")
    assert res["status"] == "http_error" and res["http_status"] == 404


def test_main_report_only_and_refuses_overwrite(tmp_path, monkeypatch):
    ckpt, out = tmp_path / "r.jsonl", tmp_path / "rep.md"
    mt.run_all(FakeAPI(), CHAINS[:1], ckpt, PRIMARY, **_quiet())
    monkeypatch.setattr(mt, "BASELINE", str(tmp_path / "none.json"))
    monkeypatch.setattr(mt, "FALLBACK_CHECK", str(tmp_path / "none2.json"))
    set_path = tmp_path / "set.json"
    set_path.write_text(json.dumps({"chains": CHAINS}, ensure_ascii=False), encoding="utf-8")
    args = ["--set", str(set_path), "--checkpoint", str(ckpt), "--out", str(out)]
    assert mt.main([*args, "--report-only"]) == 0
    assert "2/4 lượt" in out.read_text(encoding="utf-8")
    with pytest.raises(SystemExit):
        mt.main(args)  # checkpoint đã có dữ liệu mà không --resume/--fresh


def test_multiturn_set_matches_spec():
    chains = mt.load_chains(mt.SET)
    searchable, docs = set(), set()
    with open("dataset_processed/chunks.jsonl", encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            docs.add(d["doc_id"])
            if d["tim_kiem_mac_dinh"]:
                searchable.add(d["chunk_id"])
    assert [c["id"] for c in chains] == ["mt01", "mt02", "mt03", "mt04", "mt05"]
    assert all(len(c["turns"]) == 2 and c["turns"][0]["kind"] == "first" for c in chains)
    for c in chains:
        for t in c["turns"]:
            assert set(t["expected_chunk_ids"]) <= searchable
            assert set(t.get("expected_doc_ids") or []) <= docs
            assert bool(t["expected_chunk_ids"] or t.get("expected_doc_ids")) == t["in_scope"]
    assert chains[4]["turns"][1]["in_scope"] is False and chains[3]["turns"][1]["kind"] == "topic_switch"


def test_client_timeout_marks_session_tainted_and_resume_restarts_chain(tmp_path):
    ckpt = tmp_path / "r.jsonl"
    api = FakeAPI(fail_at=2, fail_status="client_timeout")
    real_chat = api.chat

    def chat(message, session_id):
        if api.calls + 1 == api.fail_at:
            api.calls += 1
            return {"status": "client_timeout", "error": "ReadTimeout"}
        return real_chat(message, session_id)
    api.chat = chat
    first = mt.run_all(api, CHAINS[:1], ckpt, PRIMARY, **_quiet())
    assert "phiên mới" in first["stopped"] and mt.active_records(mt.load_records(ckpt))["c1"] == []
    again = mt.run_all(api, CHAINS[:1], ckpt, PRIMARY, **_quiet())
    seq = mt.active_records(mt.load_records(ckpt))["c1"]
    assert again["turns"] == 2 and [r["turn"] for r in seq] == [1, 2]
    assert seq[0]["session_id"] == seq[1]["session_id"] == "s2"  # phiên s1 bị bỏ


def test_http_api_maps_client_timeout_and_transport_errors():
    import httpx

    def timeout(request):
        raise httpx.ReadTimeout("treo", request=request)

    def broken(request):
        raise httpx.ConnectError("đứt", request=request)
    assert mt.HttpChatAPI("http://mock", _read, transport=httpx.MockTransport(timeout)).chat("q", "s")["status"] == \
        "client_timeout"
    res = mt.HttpChatAPI("http://mock", _read, transport=httpx.MockTransport(broken)).chat("q", "s")
    assert res["status"] == "http_error" and "ConnectError" in res["error"]

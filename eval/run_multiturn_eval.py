"""Đánh giá hội thoại đa lượt qua API thật (POST /api/sessions + POST /api/chat SSE) trên eval/multiturn_set.json.

Đo: viết lại câu hỏi nối tiếp có mang đúng ngữ cảnh / không bị nhiễm ngữ cảnh cũ, truy xuất sau viết lại có trúng
chunk kỳ vọng, câu ngoài phạm vi có bị từ chối, độ trễ thật (rewrite, retrieve, TTFT, wall) và lượt nào do model
dự phòng trả lời. Cần API đang chạy (`PYTHONPATH=src uv run uvicorn rag.api.main:app --port 8000`) và `.env` trỏ tới
đúng DB của API đó: luồng SSE không kèm số đo nội bộ, nên sau mỗi lượt script đọc chúng từ `chat_messages`. Mỗi chuỗi một
phiên mới; checkpoint ghi sau TỪNG lượt; --resume bỏ qua chuỗi đã xong và chạy tiếp chuỗi dở trong đúng phiên cũ.

    PYTHONPATH=src:. uv run python -m eval.run_multiturn_eval --fresh --delay-s 6.5 --api-log api.log  # ~15 request Gemini
    PYTHONPATH=src:. uv run python -m eval.run_multiturn_eval --resume --delay-s 6.5 --api-log api.log # chạy tiếp
    PYTHONPATH=src:. uv run python -m eval.run_multiturn_eval --check-fallback        # 2 request tới model dự phòng
    PYTHONPATH=src:. uv run python -m eval.run_multiturn_eval --baseline-no-rewrite   # chỉ truy xuất, không gọi LLM
    PYTHONPATH=src:. uv run python -m eval.run_multiturn_eval --report-only
"""
from __future__ import annotations

import argparse
import json
import os
import time
import uuid
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from eval.metrics import percentile
from eval.provider_chain import configured_chain, keep_other_model_results

SET = "eval/multiturn_set.json"
CHECKPOINT = "eval/results_multiturn.jsonl"
BASELINE = "eval/results_multiturn_baseline.json"
FALLBACK_CHECK = "eval/results_fallback_check.json"
REPORT = "docs/eval/eval_multiturn_api.md"
API = "http://127.0.0.1:8000"
EXIT_STOPPED = 3
REFUSED = ("refused_threshold", "refused_llm")
SHORT_ANSWER = 220
# Câu log của FallbackLLMClient (src/rag/generation/llm_client.py): trên đường API, bước rewrite gọi generate()
# (không stream) còn bước trả lời gọi stream(), nên hai câu log dưới đây tách bạch được provider của từng bước.
LOG_GENERATE_FALLBACK = "lỗi tạm thời, chuyển provider dự phòng"
LOG_STREAM_FALLBACK = "lỗi tạm thời khi stream, chuyển provider dự phòng"
LOG_REWRITE_FAILED = "Viết lại câu hỏi thất bại"
LOG_MARKERS = (LOG_GENERATE_FALLBACK, LOG_STREAM_FALLBACK, LOG_REWRITE_FAILED, "Gọi LLM thất bại")


class StopRun(Exception):
    """Dừng gọn (hết hạn mức LLM, API lỗi); các lượt đã ghi checkpoint được giữ nguyên."""


class SessionGone(Exception):
    """Phiên cũ không còn trên server (404): phải chạy lại chuỗi trong phiên mới."""


class ChatAPI(Protocol):
    def create_session(self) -> str: ...

    def chat(self, message: str, session_id: str) -> dict[str, Any]: ...


# ---------------------------- dữ liệu & checkpoint ----------------------------

def load_chains(path: str | Path) -> list[dict[str, Any]]:
    return json.loads(Path(path).read_text(encoding="utf-8"))["chains"]


def load_records(path: str | Path) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def append_record(path: str | Path, record: dict[str, Any]) -> None:
    with Path(path).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def active_records(records: Sequence[dict]) -> dict[str, list[dict]]:
    """Mỗi chuỗi: các lượt liên tiếp 1..k của phiên ghi gần nhất (phiên cũ bị bỏ nếu chuỗi đã chạy lại)."""
    out: dict[str, list[dict]] = {}
    for chain_id in dict.fromkeys(r["chain_id"] for r in records):
        rows = [r for r in records if r["chain_id"] == chain_id]
        session = rows[-1]["session_id"]
        by_turn = {r["turn"]: r for r in rows if r["session_id"] == session}
        seq, k = [], 1
        while k in by_turn:
            seq.append(by_turn[k])
            k += 1
        out[chain_id] = seq
    return out


# ---------------------------- HTTP / SSE ----------------------------

def parse_sse(lines: Iterable[str]) -> Iterator[tuple[str, dict[str, Any]]]:
    event, data = None, []
    for raw in lines:
        line = raw.rstrip("\r")
        if not line:
            if event and data:
                yield event, json.loads("\n".join(data))
            event, data = None, []
        elif line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:"):
            data.append(line[5:].strip())
    if event and data:
        yield event, json.loads("\n".join(data))


def collect_turn(events: Iterable[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    out: dict[str, Any] = {"answer_stream": "", "error": None, "events": []}
    for name, data in events:
        out["events"].append(name)
        if name == "meta":
            out["session_id"] = data["session_id"]
        elif name == "delta":
            out["answer_stream"] += data.get("text", "")
        elif name == "sources":
            out.update(status=data["status"], answer=data["answer"], warnings=data.get("warnings") or [],
                       citations=data.get("citations") or [],
                       source_ids=[s.get("chunk_id") for s in data.get("sources") or []])
        elif name == "done":
            out["message_id"] = data["message_id"]
        elif name == "error":
            out.update(status="error", error=data)
    return out


def diagnostics(message: Mapping[str, Any]) -> dict[str, Any]:
    """Số đo nội bộ của một lượt, từ dòng trả lời trong DB (`PgOpsRepository.trace`). `status` là giá trị gốc, tách
    Lớp 1/Lớp 2, thay cho `refused` của SSE."""
    trace = message["retrieval_trace"]
    top = message["top_score"]
    return {"status": message["status"], "standalone_question": message["standalone_question"] or message["question"],
            "rewritten": message["standalone_question"] is not None, "rewrite_reason": trace["rewrite_reason"],
            "top_score": top, "passed_threshold": top is not None and top >= trace["threshold"],
            "retrieved_ids": [c["chunk_id"] for c in trace["chunks"]], "provider": message["provider"],
            "timings_ms": message["timings_ms"] or {}}


def db_diagnostics(pool) -> Callable[[int], dict[str, Any]]:
    from rag.api.repository_ops import PgOpsRepository

    repo = PgOpsRepository(pool)

    def read(message_id: int) -> dict[str, Any]:
        detail = repo.trace(message_id, None, 0)
        if detail is None:
            raise StopRun(f"DB trong .env không có tin nhắn {message_id}: API đang dùng một DB khác")
        return diagnostics(detail.message)
    return read


class HttpChatAPI:
    """Client của API thật: tạo phiên bằng POST /api/sessions, hỏi bằng POST /api/chat (SSE), đọc số đo bằng
    `read_diagnostics(message_id)`."""

    def __init__(self, base_url: str, read_diagnostics: Callable[[int], dict[str, Any]], timeout_s: float = 180.0,
                 transport=None, sleep: Callable[[float], None] = time.sleep,
                 log_path: str | Path | None = None) -> None:
        import httpx

        self._read_diagnostics = read_diagnostics
        self._http = httpx.Client(base_url=base_url, timeout=timeout_s, transport=transport)
        self._sleep = sleep
        self._log = Path(log_path) if log_path else None

    def _log_offset(self) -> int:
        return self._log.stat().st_size if self._log and self._log.exists() else 0

    def _log_since(self, offset: int) -> list[str] | None:
        if not self._log or not self._log.exists():
            return None
        with self._log.open("rb") as fh:
            fh.seek(offset)
            return fh.read().decode("utf-8", "replace").splitlines()

    def create_session(self) -> str:
        resp = self._http.post("/api/sessions")
        if resp.status_code != 201:
            raise StopRun(f"Tạo phiên thất bại: HTTP {resp.status_code} {resp.text[:200]}")
        return resp.json()["session_id"]

    def chat(self, message: str, session_id: str) -> dict[str, Any]:
        import httpx

        offset = self._log_offset()
        try:
            res = self._chat(message, session_id)
        except httpx.TimeoutException as exc:  # server không gửi gì quá timeout_s (LLM treo)
            return {"status": "client_timeout", "error": f"{type(exc).__name__}: {exc}"}
        except httpx.TransportError as exc:
            return {"status": "http_error", "http_status": None, "error": f"{type(exc).__name__}: {exc}"}
        if "message_id" in res:
            res.update(self._read_diagnostics(res["message_id"]))
        lines = self._log_since(offset)
        if lines is not None:
            res["server_log"] = [ln for ln in lines if any(m in ln for m in LOG_MARKERS)]
        return res

    def _chat(self, message: str, session_id: str) -> dict[str, Any]:
        body = {"message": message, "session_id": session_id}
        for _ in range(2):  # chờ một lần khi bị slowapi giới hạn tần suất (429 + Retry-After)
            with self._http.stream("POST", "/api/chat", json=body) as resp:
                if resp.status_code == 429:
                    self._sleep(float(resp.headers.get("Retry-After", "60")))
                    continue
                if resp.status_code != 200:
                    resp.read()
                    return {"status": "http_error", "http_status": resp.status_code, "error": resp.text[:300]}
                return collect_turn(parse_sse(resp.iter_lines()))
        return {"status": "http_error", "http_status": 429, "error": "API giới hạn tần suất hai lần liên tiếp"}


# ---------------------------- chấm từng lượt ----------------------------

def score_turn(spec: dict[str, Any], res: dict[str, Any], primary: str | None) -> dict[str, Any]:
    retrieved = res.get("retrieved_ids") or []
    expected = set(spec.get("expected_chunk_ids") or [])
    docs = set(spec.get("expected_doc_ids") or [])
    if expected:
        hit = bool(expected & set(retrieved))
    elif docs:
        hit = any(cid.split("#")[0] in docs for cid in retrieved)
    else:
        hit = None
    standalone = (res.get("standalone_question") or "").lower()
    must = spec.get("rewrite_must_contain") or []
    must_not = spec.get("rewrite_must_not_contain") or []
    rewrite_ok = None
    if spec["kind"] != "first" and (must or must_not):
        rewrite_ok = all(m.lower() in standalone for m in must) and not any(m.lower() in standalone for m in must_not)
    refused = res.get("status") in REFUSED
    provider = res.get("provider")
    return {
        "hit": hit,
        "rewrite_ok": rewrite_ok,
        "refusal_ok": refused if not spec["in_scope"] else None,
        "wrongly_refused": refused if spec["in_scope"] else None,
        "fallback_used": bool(provider and primary and provider != primary),
        "n_citations": len(res.get("citations") or []),
        "n_valid_citations": sum(bool(c.get("valid")) for c in res.get("citations") or []),
    }


def step_providers(res: dict[str, Any], chain: Sequence[str]) -> dict[str, Any]:
    """Provider thực sự phục vụ bước rewrite và bước generate của một lượt.

    generate: lấy từ cột `provider` trong DB (chính xác). rewrite: DB không lưu provider nên suy từ log server của lượt đó:
    số lần `generate()` báo chuyển dự phòng = số provider đầu chuỗi bị bỏ qua. Không có log thì ghi "không rõ"."""
    gen = res.get("provider")
    reason = res.get("rewrite_reason")
    log = res.get("server_log")
    if reason == "first_turn":
        rewrite = None
    elif reason == "llm_error":
        rewrite = "lỗi mọi provider (dùng câu gốc)"
    elif log is None:
        rewrite = "không rõ (chạy không kèm --api-log)"
    else:
        hops = sum(LOG_GENERATE_FALLBACK in ln and LOG_STREAM_FALLBACK not in ln for ln in log)
        rewrite = chain[hops] if hops < len(chain) else "không rõ"
    stream_hops = None if log is None else sum(LOG_STREAM_FALLBACK in ln for ln in log)
    return {"rewrite_provider": rewrite, "generate_provider": gen, "generate_fallback_hops": stream_hops}


def make_record(chain_id: str, turn_no: int, spec: dict, res: dict, primary: str | None,
                chain: Sequence[str] = ()) -> dict[str, Any]:
    answer = res.get("answer") or ""
    return {"chain_id": chain_id, "turn": turn_no, "kind": spec["kind"], "in_scope": spec["in_scope"],
            "known_gap": bool(spec.get("known_gap")), "question": spec["question"],
            "rewritten_query": res.get("standalone_question") if res.get("rewritten") else None,
            "answer_short": " ".join(answer.split())[:SHORT_ANSWER], **res, **score_turn(spec, res, primary),
            **step_providers(res, chain or ([primary] if primary else [])),
            "ts": datetime.now(UTC).isoformat(timespec="seconds")}


# ---------------------------- chạy ----------------------------

class SessionTainted(StopRun):
    """Client bỏ chờ giữa lượt: server có thể vẫn lưu lượt đó muộn, nên phiên này không còn sạch để chạy tiếp."""


def _check_result(chain_id: str, turn_no: int, res: dict[str, Any]) -> None:
    if res.get("status") == "http_error" and res.get("http_status") == 404:
        raise SessionGone(chain_id)
    if res.get("status") == "client_timeout":
        raise SessionTainted(f"[{chain_id}#{turn_no}] client hết thời gian chờ ({res.get('error')}); "
                             "--resume sẽ chạy lại chuỗi này từ lượt 1 trong phiên mới")
    if res.get("status") == "http_error":
        raise StopRun(f"[{chain_id}#{turn_no}] API trả HTTP {res.get('http_status')}: {res.get('error')}")
    if res.get("status") == "error":
        code = (res.get("error") or {}).get("code")
        raise StopRun(f"[{chain_id}#{turn_no}] lượt lỗi ({code}), không ghi lượt này; chạy lại bằng --resume")


def run_chain(api: ChatAPI, chain: dict, done: list[dict], ckpt: str | Path, primary: str | None, delay_s: float,
              log: Callable[[str], None], sleep: Callable[[float], None], summary: dict[str, Any],
              providers: Sequence[str] = ()) -> None:
    """Chạy các lượt còn thiếu của một chuỗi; `summary['turns']` tăng ngay sau mỗi lượt đã ghi checkpoint."""
    session_id = done[-1]["session_id"] if done else api.create_session()
    for turn_no in range(len(done) + 1, len(chain["turns"]) + 1):
        spec = chain["turns"][turn_no - 1]
        res = api.chat(spec["question"], session_id)
        _check_result(chain["id"], turn_no, res)
        rec = make_record(chain["id"], turn_no, spec, res, primary, providers)
        append_record(ckpt, rec)
        summary["turns"] += 1
        log(f"[{chain['id']}#{turn_no}] {rec['status']} hit={rec['hit']} rewritten={rec['rewritten']} "
            f"rewrite_by={rec['rewrite_provider']} generate_by={rec['generate_provider']} "
            f"q*={rec['standalone_question'][:90]!r}")
        if delay_s:
            sleep(delay_s)  # tránh giới hạn 10/phút của slowapi và 429 theo phút của Gemini


def run_all(api: ChatAPI, chains: Sequence[dict], ckpt: str | Path, primary: str | None, delay_s: float = 0.0,
            log: Callable[[str], None] = print, sleep: Callable[[float], None] = time.sleep,
            providers: Sequence[str] = ()) -> dict[str, Any]:
    summary: dict[str, Any] = {"turns": 0, "stopped": None}
    for chain in chains:
        done = active_records(load_records(ckpt)).get(chain["id"], [])
        if len(done) >= len(chain["turns"]):
            continue
        try:
            try:
                run_chain(api, chain, done, ckpt, primary, delay_s, log, sleep, summary, providers)
            except SessionGone:
                log(f"[{chain['id']}] phiên cũ không còn trên server, chạy lại chuỗi từ lượt 1")
                run_chain(api, chain, [], ckpt, primary, delay_s, log, sleep, summary, providers)
        except StopRun as exc:
            if isinstance(exc, SessionTainted):  # bản ghi đánh dấu: active_records() sẽ coi chuỗi là chưa chạy
                append_record(ckpt, {"chain_id": chain["id"], "turn": 0, "session_id": f"tainted:{uuid.uuid4()}",
                                     "kind": "marker", "error": str(exc),
                                     "ts": datetime.now(UTC).isoformat(timespec="seconds")})
            summary["stopped"] = str(exc)
            log(f"DỪNG: {exc}")
            break
    return summary


# ---------------------------- kiểm tra fallback & baseline (in-process) ----------------------------

class _ForcedRetryable:
    """Provider giả luôn báo 429 để buộc FallbackLLMClient chuyển sang provider dự phòng thật."""

    name = "forced_429"

    def generate(self, system: str, user: str) -> str:
        from rag.generation.llm_client import RetryableLLMError
        raise RetryableLLMError("forced_429: HTTP 429 (giả lập)", status=429)

    def stream(self, system: str, user: str) -> Iterator[str]:
        from rag.generation.llm_client import RetryableLLMError
        raise RetryableLLMError("forced_429: HTTP 429 (giả lập)", status=429)
        yield ""  # pragma: no cover — biến hàm thành generator như provider thật


def check_fallback(settings, client=None) -> dict[str, Any]:
    """Gọi THẬT provider dự phòng đã cấu hình, với provider chính bị thay bằng bản giả luôn báo 429."""
    from rag.generation.llm_client import FallbackLLMClient, build_llm_client

    configured = client or build_llm_client(settings)
    out: dict[str, Any] = {"configured_chain": list(configured.provider_names),
                           "fallback_kind": settings.llm_fallback_provider, "ok": False,
                           "ts": datetime.now(UTC).isoformat(timespec="seconds")}
    if len(configured.providers) < 2:
        out["error"] = "Không có provider dự phòng (kiểm tra LLM_FALLBACK_PROVIDER / FALLBACK_API_KEY trong .env)"
        return out
    forced = FallbackLLMClient([_ForcedRetryable(), *configured.providers[1:]])
    system, user = "[MOCK] Trả lời đúng một từ: OK", "[MOCK_DOC_01] Kiểm tra kết nối dự phòng."
    try:
        gen = forced.generate(system, user)
        stream = forced.stream(system, user)
        text = "".join(stream)
        out.update(generate_provider=gen.provider, generate_fallback_errors=list(gen.fallback_errors),
                   generate_text=gen.text[:80], stream_provider=stream.provider,
                   stream_fallback_errors=list(stream.fallback_errors), stream_text=text[:80],
                   ok=bool(gen.provider == configured.provider_names[1] and stream.provider == gen.provider
                           and gen.text.strip() and text.strip()))
    except Exception as exc:  # noqa: BLE001 — báo lỗi kiểm tra vào kết quả, không ném ra
        out["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
    return out


def baseline_no_rewrite(chains: Sequence[dict], retrieve: Callable[[str], tuple[list[str], float | None]],
                        threshold: float) -> list[dict[str, Any]]:
    """Truy xuất bằng CÂU GỐC (không viết lại) và câu độc lập lý tưởng cho lượt 2 trong phạm vi: không gọi LLM.

    `retrieve(q)` trả (chunk_id top-k, dense_score cao nhất); dưới `threshold` nghĩa là Lớp 1 sẽ từ chối."""
    rows = []
    for chain in chains:
        for i, t in enumerate(chain["turns"], 1):
            if t["kind"] == "first" or not t["in_scope"]:
                continue
            raw, raw_top = retrieve(t["question"])
            ideal, _ = retrieve(t["ideal_standalone"]) if t.get("ideal_standalone") else ([], None)
            rows.append({"chain_id": chain["id"], "turn": i,
                         "raw_hit": score_turn(t, {"retrieved_ids": raw}, None)["hit"], "raw_ids": raw,
                         "raw_top_dense": raw_top,
                         "raw_passes_threshold": raw_top is not None and raw_top >= threshold,
                         "ideal_hit": score_turn(t, {"retrieved_ids": ideal}, None)["hit"] if ideal else None,
                         "ideal_ids": ideal})
    return rows


# ---------------------------- báo cáo ----------------------------

_YES = {True: "đạt", False: "**chưa đạt**", None: "—"}


def _pct(k: int, n: int) -> str:
    return f"{k}/{n} ({k / n:.0%})" if n else "—"


def _stat(values: Sequence[float | None]) -> dict[str, Any]:
    vals = [float(v) for v in values if v is not None]
    return {"n": len(vals), "p50": percentile(vals, 50) if vals else None, "p95": percentile(vals, 95) if vals else None}


def _timing(r: dict, key: str) -> float | None:
    return (r.get("timings_ms") or {}).get(key)


GROUP_PRIMARY, GROUP_FALLBACK, GROUP_UNKNOWN = "model chính", "model dự phòng", "không rõ / lỗi"


def _group(provider: str | None, primary: str | None) -> str | None:
    """Nhóm provider của một bước: None nếu bước không gọi LLM (lượt 1 không rewrite, Lớp 1 không generate)."""
    if provider is None:
        return None
    if provider == primary:
        return GROUP_PRIMARY
    if provider.startswith(("gemini:", "openai_compat:")):
        return GROUP_FALLBACK
    return GROUP_UNKNOWN


def turn_group(r: dict, primary: str | None) -> str:
    """Nhóm cả lượt: chỉ "model chính" khi MỌI bước có gọi LLM đều do model chính phục vụ."""
    groups = {g for g in (_group(r.get("rewrite_provider"), primary),
                          _group(r.get("generate_provider", r.get("provider")), primary)) if g}
    if GROUP_FALLBACK in groups:
        return GROUP_FALLBACK
    if GROUP_UNKNOWN in groups:
        return GROUP_UNKNOWN
    return GROUP_PRIMARY


def latency_table(active: dict[str, list[dict]], primary: str | None = None) -> list[tuple[str, str, dict[str, Any]]]:
    """Các dòng (chỉ số, nhóm provider, thống kê): tách số đo của model dự phòng khỏi số đo của model chính."""
    rows = [r for seq in active.values() for r in seq]
    t2 = [r for r in rows if r["turn"] > 1]

    def gen_group(r: dict) -> str | None:
        return _group(r.get("generate_provider", r.get("provider")), primary)

    def rw_group(r: dict) -> str | None:
        return _group(r.get("rewrite_provider"), primary)

    specs: list[tuple[str, list[dict], Callable[[dict], float | None], Callable[[dict], str | None]]] = [
        ("rewrite (lượt 2)", t2, lambda r: _timing(r, "rewrite"), rw_group),
        ("retrieve (mọi lượt)", rows, lambda r: _timing(r, "retrieve"), lambda r: "mọi lượt (không gọi LLM)"),
        ("TTFT lượt 1", [r for r in rows if r["turn"] == 1], lambda r: _timing(r, "ttft"), gen_group),
        ("TTFT lượt 2 (sau rewrite)", t2, lambda r: _timing(r, "ttft"), gen_group),
        ("rewrite + TTFT lượt 2", [r for r in t2 if gen_group(r)],
         lambda r: (_timing(r, "ttft") or 0) + (_timing(r, "rewrite") or 0), lambda r: turn_group(r, primary)),
        ("wall lượt 1", [r for r in rows if r["turn"] == 1], lambda r: _timing(r, "wall"),
         lambda r: turn_group(r, primary)),
        ("wall lượt 2", t2, lambda r: _timing(r, "wall"), lambda r: turn_group(r, primary)),
    ]
    out: list[tuple[str, str, dict[str, Any]]] = []
    for label, subset, value, group in specs:
        buckets: dict[str, list[float | None]] = {}
        for r in subset:
            g = group(r)
            if g is not None:  # bước không gọi LLM (vd. TTFT của lượt bị Lớp 1 từ chối) không có số đo
                buckets.setdefault(g, []).append(value(r))
        if not buckets:
            out.append((label, "—", _stat([])))
        for g in sorted(buckets, key=lambda k: (k != GROUP_PRIMARY, k)):
            out.append((label, g, _stat(buckets[g])))
    return out


def summarize(active: dict[str, list[dict]], primary: str | None = None) -> dict[str, Any]:
    rows = [r for seq in active.values() for r in seq]
    t2 = [r for r in rows if r["turn"] > 1]
    graded = [r for r in t2 if r["rewrite_ok"] is not None]
    in_scope = [r for r in rows if r["in_scope"]]
    out_scope = [r for r in rows if not r["in_scope"]]
    hits = [r for r in in_scope if r["hit"] is not None]
    return {
        "n_turns": len(rows),
        "rewrite_ok": (sum(bool(r["rewrite_ok"]) for r in graded), len(graded)),
        "rewritten": (sum(bool(r["rewritten"]) for r in t2), len(t2)),
        "hit_in_scope": (sum(bool(r["hit"]) for r in hits), len(hits)),
        "wrongly_refused": (sum(bool(r["wrongly_refused"]) for r in in_scope), len(in_scope)),
        "out_scope_refused": (sum(bool(r["refusal_ok"]) for r in out_scope), len(out_scope)),
        "fallback_turns": [f"{r['chain_id']}#{r['turn']}" for r in rows
                           if r["fallback_used"] or _group(r.get("rewrite_provider"), primary) == GROUP_FALLBACK],
        "providers": sorted({r.get("provider") or "— (Lớp 1, không gọi LLM)" for r in rows}),
    }


def _ms(v: float | None) -> str:
    return "—" if v is None else f"{v / 1000:.2f} s"


def _outcome(r: dict) -> str:
    hit = {True: "trúng", False: "trượt", None: "—"}[r["hit"]]
    return (f"`{r['status']}`; Hit@5 {hit}; trích dẫn hợp lệ {r['n_valid_citations']}/{r['n_citations']}; "
            f"{r.get('provider') or 'không gọi LLM'}")


def _chain_table(chains: Sequence[dict], active: dict[str, list[dict]]) -> list[str]:
    lines = ["| Chuỗi | Lượt 1 | Lượt 2 gốc | Lượt 2 sau rewrite | Rewrite | Lượt 1: kết quả | Lượt 2: kết quả |",
             "|---|---|---|---|---|---|---|"]
    for chain in chains:
        seq = active.get(chain["id"], [])
        if len(seq) < 2:
            lines.append(f"| {chain['id']} | {chain['turns'][0]['question']} | {chain['turns'][1]['question']} "
                         "| (chưa chạy) | — | — | — |")
            continue
        r1, r2 = seq[0], seq[1]
        rq = r2["rewritten_query"] or f"(giữ nguyên, `{r2['rewrite_reason']}`)"
        lines.append(f"| {chain['id']} | {r1['question']} | {r2['question']} | {rq} | {_YES[r2['rewrite_ok']]} "
                     f"| {_outcome(r1)} | {_outcome(r2)} |")
    return lines


def _provider_table(active: dict[str, list[dict]], primary: str | None) -> list[str]:
    lines = ["| Lượt | Bước rewrite do | Bước generate do | Nhóm lượt (dùng cho bảng độ trễ) | Log fallback của lượt |",
             "|---|---|---|---|---|"]
    for chain_id, seq in active.items():
        for r in seq:
            rw = r.get("rewrite_provider") or "— (lượt 1, không viết lại)"
            gen = r.get("generate_provider", r.get("provider")) or "— (Lớp 1, không gọi LLM)"
            log = r.get("server_log")
            note = "không ghi (chạy không kèm --api-log)" if log is None else (
                "; ".join(ln.split(": ", 1)[-1][:90] for ln in log) or "không có")
            lines.append(f"| {chain_id}#{r['turn']} | `{rw}` | `{gen}` | {turn_group(r, primary)} | {note} |")
    return lines


def _baseline_lines(baseline: list[dict] | None, active: dict[str, list[dict]]) -> list[str]:
    if not baseline:
        return ["Chưa chạy `--baseline-no-rewrite`.", ""]
    api = {(r["chain_id"], r["turn"]): r for seq in active.values() for r in seq}
    yes = {True: "có", False: "**không**", None: "—"}
    lines = ["| Lượt | Câu gốc: Hit@5 | Câu gốc: dense max (qua Lớp 1?) | Câu độc lập lý tưởng: Hit@5 "
             "| Qua API (có rewrite): Hit@5 | Qua API: dense max |", "|---|---|---|---|---|---|"]
    for b in baseline:
        a = api.get((b["chain_id"], b["turn"]))
        top = b.get("raw_top_dense")
        raw_top = "—" if top is None else f"{top:.3f} ({'có' if b.get('raw_passes_threshold') else '**không**'})"
        api_top = "—" if not a or a.get("top_score") is None else f"{a['top_score']:.3f}"
        lines.append(f"| {b['chain_id']}#{b['turn']} | {yes[b['raw_hit']]} | {raw_top} | {yes[b['ideal_hit']]} "
                     f"| {yes[a['hit']] if a else '(chưa chạy)'} | {api_top} |")
    n = len(baseline)
    usable = sum(bool(b["raw_hit"] and b.get("raw_passes_threshold")) for b in baseline)
    return lines + ["", f"Câu gốc không viết lại: vừa trúng chunk kỳ vọng vừa qua Lớp 1 ở {_pct(usable, n)} lượt.", ""]


def _fallback_lines(fallback: dict | None, chain: Sequence[str]) -> list[str]:
    lines = ["- **Test giả lập trên API** (`tests/test_api_fallback.py`, chạy trong pytest, không tốn quota): "
             "TestClient + FallbackLLMClient với provider chính giả báo 429/timeout; SSE vẫn đủ "
             "`meta → delta → sources → done`, `provider` là provider dự phòng, không có sự kiện `error`."]
    if not fallback:
        return lines + ["- Test gọi thật model dự phòng: chưa chạy `--check-fallback`.", ""]
    status = "ĐẠT" if fallback.get("ok") else "KHÔNG ĐẠT"
    err = f"; lỗi: {fallback['error']}" if fallback.get("error") else ""
    if list(fallback.get("configured_chain", [])) != list(chain):
        err += "; **đo với chuỗi khác chuỗi đang cấu hình, không phản ánh dự phòng hiện tại**"
    return lines + [
        f"- **Test gọi thật** model dự phòng (`--check-fallback`, {fallback.get('ts', '')}): **{status}**; chuỗi "
        f"cấu hình {', '.join(fallback.get('configured_chain', []))}; generate → `{fallback.get('generate_provider')}`, "
        f"stream → `{fallback.get('stream_provider')}`{err}", ""]


def render_report(chains: Sequence[dict], records: Sequence[dict], meta: dict, baseline: list[dict] | None,
                  fallback: dict | None) -> str:
    active = active_records(records)
    total = sum(len(c["turns"]) for c in chains)
    primary = meta.get("primary")
    s = summarize(active, primary)
    complete = s["n_turns"] == total
    lat = latency_table(active, primary)
    lines = [f"# Đánh giá đa lượt qua FastAPI `/api/chat` ({'ĐẦY ĐỦ' if complete else 'SƠ BỘ'})", "",
             f"> Đã chạy {s['n_turns']}/{total} lượt của {len(chains)} chuỗi trong `eval/multiturn_set.json` qua "
             f"`POST /api/chat` ({meta['api']})." + ("" if complete else " Chạy tiếp bằng `--resume`."), "",
             f"- Thời điểm dựng báo cáo: {datetime.now(UTC).isoformat(timespec='seconds')}",
             f"- Model chính: `{meta['primary']}`; chuỗi provider cấu hình: {', '.join(meta['chain'])}",
             f"- Model dự phòng cấu hình trong `.env`: {meta.get('fallback_env', '—')}",
             f"- Model thực sự sinh câu trả lời: {', '.join(s['providers']) if s['n_turns'] else '—'}", "",
             "## 1. Chi tiết 5 chuỗi", "", *_chain_table(chains, active), "",
             "### 1.1. Provider thực sự phục vụ từng bước", "", *_provider_table(active, primary), "",
             "Bước generate lấy từ `chat_messages.provider`. DB không lưu provider của bước rewrite, nên cột này suy "
             "từ log server của đúng lượt đó: trên đường API, rewrite gọi `generate()` còn trả lời gọi `stream()`, "
             "và `FallbackLLMClient` ghi hai câu log khác nhau khi chuyển dự phòng ở mỗi hàm.", "",
             "## 2. Tổng hợp", "",
             f"- Rewrite lượt 2 đạt tiêu chí từ khóa (đủ từ khóa ngữ cảnh, không nhiễm chủ đề cũ): "
             f"{_pct(*s['rewrite_ok'])}; lượt 2 có viết lại: {_pct(*s['rewritten'])}",
             f"- Hit@5 lượt trong phạm vi: {_pct(*s['hit_in_scope'])}",
             f"- Lượt trong phạm vi bị từ chối nhầm: {_pct(*s['wrongly_refused'])}",
             f"- Lượt ngoài phạm vi bị từ chối đúng: {_pct(*s['out_scope_refused'])}",
             f"- Lượt do model dự phòng trả lời: {', '.join(s['fallback_turns']) or 'không có'}", "",
             "## 3. Độ trễ thật qua FastAPI", "",
             "| Chỉ số | Nhóm provider | n | p50 | p95 |", "|---|---|---|---|---|",
             *(f"| {k} | {g} | {v['n']} | {_ms(v['p50'])} | {_ms(v['p95'])} |" for k, g, v in lat), "",
             f"Số đo được tách theo provider để lượt do model dự phòng phục vụ không làm nhiễu độ trễ của "
             f"`{primary}`. Hàng rewrite/TTFT nhóm theo provider của chính bước đó; hàng wall và rewrite + TTFT xếp "
             f"vào nhóm \"{GROUP_PRIMARY}\" chỉ khi mọi bước có gọi LLM của lượt đều do model chính phục vụ.", "",
             "TTFT đo từ lúc pipeline bắt đầu truy xuất tới mẩu text đầu tiên của LLM; rewrite chạy TRƯỚC đó, nên độ "
             "trễ tới chữ đầu tiên người dùng thấy ở lượt 2 ≈ rewrite + TTFT. TTFT chỉ tính lượt có gọi LLM trả lời.", "",
             "## 4. Đối chứng không viết lại (chỉ truy xuất, không gọi LLM)", "", *_baseline_lines(baseline, active),
             "## 5. Nhánh fallback", "", *_fallback_lines(fallback, meta["chain"]),
             "## Phụ lục: câu trả lời đầy đủ", ""]
    for chain_id, seq in active.items():
        for r in seq:
            lines += [f"### {chain_id}#{r['turn']}: {r['question']}", "",
                      *("> " + ln for ln in (r.get("answer") or "(rỗng)").splitlines()), ""]
    return "\n".join(lines)


# ---------------------------- CLI ----------------------------

def settings_meta(settings, api: str) -> dict[str, Any]:
    s = settings
    chain = configured_chain(s)
    kind = s.llm_fallback_provider
    if getattr(s, "llm_provider_chain", "").strip():
        env = "`LLM_PROVIDER_CHAIN` → " + (", ".join(f"`{n}`" for n in chain[1:]) or "không có model dự phòng")
    elif kind == "openai_compat":
        env = (f"`LLM_FALLBACK_PROVIDER=openai_compat` → `openai_compat:{s.fallback_model}`"
               + ("" if s.fallback_api_key else " (THIẾU `FALLBACK_API_KEY`, dự phòng bị bỏ qua)")
               + f"; KHÔNG phải `gemini:{s.gemini_fallback_model}` (`GEMINI_FALLBACK_MODEL` chỉ dùng khi "
               "`LLM_FALLBACK_PROVIDER=gemini`)")
    elif kind == "gemini":
        env = f"`LLM_FALLBACK_PROVIDER=gemini` → `gemini:{s.gemini_fallback_model}`"
    else:
        env = f"`LLM_FALLBACK_PROVIDER={kind}` (không có model dự phòng)"
    return {"api": api, "primary": chain[0], "chain": chain, "fallback_env": env}


def _read_json(path: str) -> Any:
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _write_json(path: str, data: Any) -> None:
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _run_baseline(chains: Sequence[dict], settings) -> None:
    from rag.db import close_pool, get_pool
    from rag.embedder import BgeM3Embedder
    from rag.retrieval.retriever import HybridRetriever

    s = settings
    r = HybridRetriever(get_pool(), BgeM3Embedder(s.embedding_model, s.embedding_dim, s.embedding_batch_size),
                        top_k=s.retrieval_top_k)

    def retrieve(q: str) -> tuple[list[str], float | None]:
        res = r.retrieve(q)
        dense = [c.dense_score for c in res if c.dense_score is not None]
        return [c.chunk_id for c in res], (max(dense) if dense else None)
    try:
        rows = baseline_no_rewrite(chains, retrieve, s.similarity_threshold)
    finally:
        close_pool()
    _write_json(BASELINE, rows)
    print(f"Đã ghi {BASELINE}: {len(rows)} lượt 2 trong phạm vi")


def _run_api(args: argparse.Namespace, chains: Sequence[dict], ckpt: Path, meta: dict[str, Any]) -> dict[str, Any]:
    from rag.db import close_pool, get_pool

    try:
        api = HttpChatAPI(args.api, db_diagnostics(get_pool()), log_path=args.api_log)
        return run_all(api, chains, ckpt, meta["primary"], args.delay_s, providers=meta["chain"])
    finally:
        close_pool()


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Đánh giá hội thoại đa lượt qua /api/chat")
    ap.add_argument("--set", default=SET)
    ap.add_argument("--checkpoint", "--results", default=CHECKPOINT, help="File JSONL kết quả từng lượt")
    ap.add_argument("--out", default=REPORT, help="File báo cáo Markdown")
    ap.add_argument("--api", default=os.environ.get("API_BASE_URL", API))
    ap.add_argument("--delay-s", type=float, default=6.5, help="Nghỉ (giây) sau mỗi lượt (slowapi 10 request/phút)")
    ap.add_argument("--api-log", help="File log stdout/stderr của uvicorn, để suy provider của bước rewrite")
    ap.add_argument("--chains", nargs="*", help="Chỉ chạy các chuỗi này (ví dụ mt01 mt03)")
    grp = ap.add_mutually_exclusive_group()
    grp.add_argument("--resume", action="store_true", help="Bỏ qua chuỗi đã xong, chạy tiếp chuỗi dở đúng phiên cũ")
    grp.add_argument("--fresh", action="store_true", help="Xóa checkpoint cũ rồi chạy lại từ đầu")
    grp.add_argument("--report-only", action="store_true")
    grp.add_argument("--check-fallback", action="store_true", help="Buộc provider chính lỗi 429, gọi thật dự phòng")
    grp.add_argument("--baseline-no-rewrite", action="store_true", help="Truy xuất câu gốc (cần DB), không gọi LLM")
    return ap.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    from rag.config import get_settings

    args = _parse_args(argv)
    settings = get_settings()
    chains = load_chains(args.set)
    selected = [c for c in chains if not args.chains or c["id"] in set(args.chains)]
    meta = settings_meta(settings, args.api)
    keep_other_model_results(args.checkpoint, CHECKPOINT, f'"provider": "{meta["primary"]}"', "--checkpoint")
    keep_other_model_results(args.out, REPORT, f"Model chính: `{meta['primary']}`", "--out")
    exit_code = 0
    if args.check_fallback:
        res = check_fallback(settings)
        _write_json(FALLBACK_CHECK, res)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        exit_code = 0 if res["ok"] else 1
    elif args.baseline_no_rewrite:
        _run_baseline(selected, settings)
    elif not args.report_only:
        ckpt = Path(args.checkpoint)
        if args.fresh and ckpt.exists():
            ckpt.unlink()
        if ckpt.exists() and ckpt.stat().st_size and not args.resume:
            raise SystemExit(f"{ckpt} đã có kết quả: dùng --resume để chạy tiếp hoặc --fresh để làm lại.")
        if not args.api_log:
            print("Cảnh báo: không có --api-log nên cột 'Bước rewrite do' sẽ ghi 'không rõ'.")
        summary = _run_api(args, selected, ckpt, meta)
        print(f"Xong {summary['turns']} lượt; dừng sớm: {summary['stopped'] or 'không'}")
        exit_code = EXIT_STOPPED if summary["stopped"] else 0
    report = render_report(chains, load_records(args.checkpoint), meta, _read_json(BASELINE), _read_json(FALLBACK_CHECK))
    Path(args.out).write_text(report, encoding="utf-8")
    print(f"Đã ghi {args.out}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

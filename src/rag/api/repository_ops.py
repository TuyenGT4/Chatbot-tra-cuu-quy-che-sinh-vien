"""Truy vấn chỉ đọc cho trang quản trị: tổng quan, nhật ký có bộ lọc và chi tiết (trace) từng lượt hỏi.

Một "lượt" là một dòng assistant trong `chat_messages`, ghép với câu hỏi user liền trước trong cùng phiên.
Mọi giá trị đều truyền qua tham số (%s); phần ghép chuỗi chỉ là các mệnh đề cố định trong file này.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Protocol

from psycopg.rows import dict_row

from .repository import ASSISTANT_ERROR
from .repository_admin import LogEntry

STATUSES = ("answered", "refused_threshold", "refused_llm", "unverified", ASSISTANT_ERROR)
SCORE_EDGES = (0.40, 0.50, 0.55, 0.65)
LATENCY_KEYS = ("rewrite", "retrieve", "ttft", "wall")
TOP_DOCUMENTS = 10
HISTORY_FETCH_FACTOR = 4  # lấy dư tin nhắn để bù các lượt lỗi bị bỏ khi ghép lượt
LOCAL_TZ = "Asia/Ho_Chi_Minh"  # ngày trong bộ lọc hiểu theo giờ Việt Nam

WARN_OCR = "ocr_noisy_table"
WARN_UNVERIFIED = "unverified"
WARN_OTHER = "other"

_NOISY = """COALESCE(a.sources @> '[{"ocr_noisy_table": true}]', FALSE)"""
_HAS_WARNINGS = "(jsonb_typeof(a.warnings) = 'array' AND a.warnings <> '[]'::jsonb)"
# Provider chính lưu trong trace; lượt cũ chưa có trace thì so với provider chính hiện tại.
_IS_FALLBACK = "(a.provider IS NOT NULL AND a.provider <> COALESCE(a.retrieval_trace->>'primary_provider', %s))"
_QUESTION_JOIN = """
LEFT JOIN LATERAL (
    SELECT u.id, u.content, u.standalone_question FROM chat_messages u
    WHERE u.session_id = a.session_id AND u.role = 'user' AND u.id < a.id ORDER BY u.id DESC LIMIT 1
) q ON TRUE
"""


@dataclass(frozen=True)
class LogFilter:
    limit: int = 50
    offset: int = 0
    statuses: tuple[str, ...] = ()
    provider: str | None = None
    has_warning: str | None = None  # ocr_noisy_table | unverified | any
    min_score: float | None = None
    max_score: float | None = None
    search: str | None = None
    date_from: date | None = None
    date_to: date | None = None


@dataclass(frozen=True)
class LogPage:
    rows: Sequence[LogEntry]
    total: int


@dataclass(frozen=True)
class Overview:
    totals: Mapping[str, int]
    status_counts: Mapping[str, int]
    warnings: Mapping[str, int]
    providers: Sequence[Mapping[str, Any]]
    score_counts: Sequence[int]  # một phần tử cho mỗi khoảng do SCORE_EDGES chia ra
    no_score: int
    latency: Mapping[str, Mapping[str, Any]]
    top_documents: Sequence[Mapping[str, Any]]
    system: Mapping[str, int]


@dataclass(frozen=True)
class TraceDetail:
    message: Mapping[str, Any]
    history: Sequence[Mapping[str, Any]] = ()
    chunks: Sequence[Mapping[str, Any]] = field(default_factory=tuple)


class OpsRepository(Protocol):
    def overview(self, since: datetime | None, primary_provider: str | None) -> Overview: ...

    def search_logs(self, flt: LogFilter, primary_provider: str | None) -> LogPage: ...

    def trace(self, message_id: int, primary_provider: str | None, history_turns: int) -> TraceDetail | None: ...


def escape_like(text: str) -> str:
    """Tìm đúng ký tự người dùng gõ: %, _ và \\ không còn là ký tự đại diện của ILIKE."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def build_log_where(flt: LogFilter) -> tuple[str, list[Any]]:
    clauses, params = ["a.role = 'assistant'"], []

    def add(sql: str, *values: Any) -> None:
        clauses.append(sql)
        params.extend(values)

    if flt.statuses:
        add("a.status = ANY(%s)", list(flt.statuses))
    if flt.provider:
        add("a.provider = %s", flt.provider)
    if flt.has_warning == WARN_OCR:
        add(_NOISY)
    elif flt.has_warning == WARN_UNVERIFIED:
        add("a.status = 'unverified'")
    elif flt.has_warning == "any":
        add(f"({_NOISY} OR a.status = 'unverified' OR {_HAS_WARNINGS})")
    # top_score là REAL: ép tham số về cùng kiểu để 0.55 khớp đúng giá trị 0.55 đã lưu
    if flt.min_score is not None:
        add("a.top_score >= %s::real", flt.min_score)
    if flt.max_score is not None:
        add("a.top_score <= %s::real", flt.max_score)
    search = unicodedata.normalize("NFC", (flt.search or "").replace("\x00", "")).strip()
    if search:
        pattern = f"%{escape_like(search)}%"
        add("(q.content ILIKE %s OR q.standalone_question ILIKE %s)", pattern, pattern)
    if flt.date_from:
        add(f"a.created_at >= (%s::date)::timestamp AT TIME ZONE '{LOCAL_TZ}'", flt.date_from)
    if flt.date_to:
        add(f"a.created_at < (%s::date + 1)::timestamp AT TIME ZONE '{LOCAL_TZ}'", flt.date_to)
    return " AND ".join(clauses), params


def pair_history(messages: Sequence[Mapping[str, Any]], max_turns: int) -> list[dict[str, Any]]:
    """Các lượt trước đó mà bước viết lại câu hỏi nhìn thấy (bỏ lượt lỗi, như `repository.pair_turns`)."""
    turns: list[dict[str, Any]] = []
    question = None
    for m in messages:
        if m["role"] == "user":
            question = m["content"]
        elif question is not None:
            if m["status"] != ASSISTANT_ERROR:
                turns.append({"question": question, "answer": m["content"], "status": m["status"],
                              "created_at": m["created_at"]})
            question = None
    return turns[-max_turns:]


def merge_chunks(message: Mapping[str, Any], details: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Top-K từ trace; lượt cũ không có trace thì chỉ còn các nguồn đã trích dẫn (không có điểm)."""
    sources = {s["chunk_id"]: s for s in message["sources"] or []}
    trace = message["retrieval_trace"]
    scored = trace["chunks"] if trace else [{"chunk_id": cid} for cid in sources]
    out = []
    for i, c in enumerate(scored, start=1):
        cid = c["chunk_id"]
        now, src = details.get(cid, {}), sources.get(cid, {})
        out.append({
            "rank": i, "chunk_id": cid, "doc_id": now.get("doc_id") or cid.split("#")[0],
            "citation": now.get("citation") or src.get("citation"),
            "dense_score": c.get("dense_score"), "dense_rank": c.get("dense_rank"),
            "dense_backfilled": c.get("dense_backfilled"), "bm25_score": c.get("bm25_score"),
            "bm25_rank": c.get("bm25_rank"), "rrf_score": c.get("rrf_score"),
            "ocr_noisy_table": bool(now.get("ocr_noisy_table", src.get("ocr_noisy_table", False))),
            "cited": cid in sources, "text": now.get("content"),
        })
    return out


def _warning_codes(noisy: bool, unverified: bool, has_warnings: bool) -> tuple[str, ...]:
    codes = tuple(code for code, on in ((WARN_OCR, noisy), (WARN_UNVERIFIED, unverified)) if on)
    return codes or ((WARN_OTHER,) if has_warnings else ())


class PgOpsRepository:
    def __init__(self, pool) -> None:
        self.pool = pool

    # ---------- nhật ký ----------

    def search_logs(self, flt: LogFilter, primary_provider: str | None) -> LogPage:
        where, params = build_log_where(flt)
        source = f"FROM chat_messages a {_QUESTION_JOIN} WHERE {where}"
        rows_sql = f"""
            SELECT a.id, a.created_at, q.content, a.status, a.top_score, a.provider, a.session_id::text,
                   q.standalone_question IS NOT NULL, COALESCE({_IS_FALLBACK}, FALSE),
                   (a.timings_ms->>'wall')::float8, {_NOISY}, COALESCE(a.status = 'unverified', FALSE),
                   COALESCE({_HAS_WARNINGS}, FALSE)
            {source} ORDER BY a.id DESC LIMIT %s OFFSET %s"""
        with self.pool.connection() as conn:
            total = conn.execute(f"SELECT count(*) {source}", params).fetchone()[0]
            rows = conn.execute(rows_sql, [primary_provider, *params, flt.limit, flt.offset]).fetchall()
        return LogPage([LogEntry(*r[:10], warning_codes=_warning_codes(*r[10:])) for r in rows], total)

    # ---------- chi tiết ----------

    def trace(self, message_id: int, primary_provider: str | None, history_turns: int) -> TraceDetail | None:
        sql = f"""
            SELECT a.id, a.session_id::text AS session_id, a.created_at, a.status, a.provider, a.content AS answer,
                   a.sources, a.warnings, a.top_score, a.timings_ms, a.retrieval_trace,
                   COALESCE({_IS_FALLBACK}, FALSE) AS is_fallback,
                   q.id AS question_id, q.content AS question, q.standalone_question
            FROM chat_messages a {_QUESTION_JOIN} WHERE a.role = 'assistant' AND a.id = %s"""
        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            message = cur.execute(sql, [primary_provider, message_id]).fetchone()
            if message is None:
                return None
            before = message["question_id"] or message["id"]
            earlier = cur.execute(
                "SELECT role, content, status, created_at FROM chat_messages WHERE session_id = %s AND id < %s "
                "ORDER BY id DESC LIMIT %s",
                [message["session_id"], before, history_turns * HISTORY_FETCH_FACTOR]).fetchall()
            trace = message["retrieval_trace"]
            ids = [c["chunk_id"] for c in (trace["chunks"] if trace else message["sources"] or [])]
            details = cur.execute(
                "SELECT chunk_id, doc_id, citation, content, ocr_noisy_table FROM chunks WHERE chunk_id = ANY(%s)",
                [ids]).fetchall()
        return TraceDetail(message, pair_history(earlier[::-1], history_turns),
                           merge_chunks(message, {d["chunk_id"]: d for d in details}))

    # ---------- tổng quan ----------

    def overview(self, since: datetime | None, primary_provider: str | None) -> Overview:
        window = "a.role = 'assistant'" + (" AND a.created_at >= %s" if since else "")
        args = [since] if since else []
        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            counts = cur.execute(self._counts_sql(window), args).fetchone()
            statuses = cur.execute(
                f"SELECT a.status, count(*) AS n FROM chat_messages a WHERE {window} GROUP BY 1", args).fetchall()
            providers = cur.execute(
                f"SELECT a.provider, COALESCE({_IS_FALLBACK}, FALSE) AS is_fallback, count(*) AS count "
                f"FROM chat_messages a WHERE {window} AND a.provider IS NOT NULL GROUP BY 1, 2 ORDER BY 3 DESC, 1",
                [primary_provider, *args]).fetchall()
            latency = {key: self._latency(cur, key, window, args) for key in LATENCY_KEYS}
            documents = cur.execute(self._top_documents_sql(window), [*args, TOP_DOCUMENTS]).fetchall()
            unanswered = cur.execute(self._unanswered_sql(since), args).fetchone()["n"]
            system = cur.execute(_SYSTEM_SQL).fetchone()
        n_buckets = len(SCORE_EDGES) + 1
        return Overview(
            totals={"turns": counts["turns"], "sessions": counts["sessions"], "unanswered_questions": unanswered},
            status_counts={r["status"]: r["n"] for r in statuses},
            warnings={WARN_OCR: counts["noisy"], WARN_UNVERIFIED: counts["unverified"]},
            providers=providers, score_counts=[counts[f"bucket_{i}"] for i in range(n_buckets)],
            no_score=counts["no_score"], latency=latency, top_documents=documents, system=system,
        )

    @staticmethod
    def _counts_sql(window: str) -> str:
        edges = [None, *SCORE_EDGES, None]
        buckets = []
        for i, (low, high) in enumerate(zip(edges, edges[1:])):
            conds = [f"a.top_score >= {low}::real"] if low is not None else []
            conds += [f"a.top_score < {high}::real"] if high is not None else []
            buckets.append(f"count(*) FILTER (WHERE {' AND '.join(conds)}) AS bucket_{i}")
        return f"""
            SELECT count(*) AS turns, count(DISTINCT a.session_id) AS sessions,
                   count(*) FILTER (WHERE {_NOISY}) AS noisy,
                   count(*) FILTER (WHERE a.status = 'unverified') AS unverified,
                   count(*) FILTER (WHERE a.top_score IS NULL) AS no_score, {', '.join(buckets)}
            FROM chat_messages a WHERE {window}"""

    @staticmethod
    def _latency(cur, key: str, window: str, args: list[Any]) -> dict[str, Any]:
        """rewrite chỉ tính lượt có gọi viết lại (lượt đầu phiên luôn 0); ttft/wall bỏ lượt lỗi."""
        extra = {"rewrite": "AND a.v > 0", "retrieve": ""}.get(key, "AND a.status <> 'error'")
        return cur.execute(
            f"""SELECT count(*) AS n, percentile_cont(0.5) WITHIN GROUP (ORDER BY a.v) AS p50,
                       percentile_cont(0.95) WITHIN GROUP (ORDER BY a.v) AS p95
                FROM (SELECT a.status, (a.timings_ms->>%s)::float8 AS v FROM chat_messages a WHERE {window}) a
                WHERE a.v IS NOT NULL {extra}""", [key, *args]).fetchone()

    @staticmethod
    def _top_documents_sql(window: str) -> str:
        return f"""
            SELECT t.doc_id, d.so_hieu, d.doc_title, t.turns FROM (
                SELECT split_part(s->>'chunk_id', '#', 1) AS doc_id, count(DISTINCT a.id) AS turns
                FROM chat_messages a CROSS JOIN LATERAL jsonb_array_elements(
                    CASE WHEN jsonb_typeof(a.sources) = 'array' THEN a.sources ELSE '[]'::jsonb END) s
                WHERE {window} GROUP BY 1
            ) t LEFT JOIN documents d USING (doc_id) ORDER BY t.turns DESC, t.doc_id LIMIT %s"""

    @staticmethod
    def _unanswered_sql(since: datetime | None) -> str:
        """Câu hỏi mà tin nhắn kế tiếp trong phiên không phải câu trả lời (máy chủ dừng giữa chừng...)."""
        return f"""
            SELECT count(*) AS n FROM chat_messages u
            WHERE u.role = 'user' {'AND u.created_at >= %s' if since else ''}
              AND (SELECT m.role FROM chat_messages m WHERE m.session_id = u.session_id AND m.id > u.id
                   ORDER BY m.id LIMIT 1) IS DISTINCT FROM 'assistant'"""


_SYSTEM_SQL = """
SELECT (SELECT count(*) FROM documents WHERE is_active) AS active_documents_count,
       (SELECT count(*) FROM documents) AS total_documents_count,
       (SELECT count(*) FROM chunks WHERE tim_kiem_mac_dinh) AS active_chunks_count,
       (SELECT count(*) FROM chunks) AS total_chunks_count
"""


def window_start(days: str, now: datetime) -> datetime | None:
    return None if days == "all" else now - timedelta(days=int(days))

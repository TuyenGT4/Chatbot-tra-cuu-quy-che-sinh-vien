"""Unit test pipeline.py và rag/cli.py với retriever/LLM giả. Chỉ dùng dữ liệu [MOCK] (RULES.md §1)."""
import io
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))

from generation_fakes import MOCK_SO_HIEU, FakeProvider, FakeRetriever, mock_chunk  # noqa: E402

from rag import cli  # noqa: E402
from rag.generation.llm_client import FallbackLLMClient, RetryableLLMError  # noqa: E402
from rag.generation.pipeline import AnswerStatus, RAGPipeline, sources_as_dicts  # noqa: E402
from rag.generation.prompt import REFUSAL_MESSAGE  # noqa: E402

GOOD = f"[MOCK] Ý trả lời [{MOCK_SO_HIEU} - Điều 1]."


def make(chunks, provider, threshold=0.5):
    retriever = FakeRetriever(chunks)
    return RAGPipeline(retriever, FallbackLLMClient([provider]), threshold=threshold, top_k=5), retriever


def test_layer1_refuses_without_calling_llm():
    llm = FakeProvider(text=GOOD)
    p, _ = make([mock_chunk(dense=0.42)], llm)
    r = p.answer("[MOCK] câu ngoài phạm vi")
    assert r.status is AnswerStatus.REFUSED_THRESHOLD and r.refused
    assert r.answer == REFUSAL_MESSAGE and r.sources == ()
    assert r.top_score == pytest.approx(0.42)
    assert llm.calls == 0


def test_layer1_refuses_when_nothing_retrieved():
    llm = FakeProvider(text=GOOD)
    r = make([], llm)[0].answer("[MOCK] q")
    assert r.status is AnswerStatus.REFUSED_THRESHOLD and r.top_score is None and llm.calls == 0


def test_answered_with_verified_sources_and_timings():
    p, retriever = make([mock_chunk(article="Điều 1", chunk_id="c1"), mock_chunk(article="Điều 2", chunk_id="c2")],
                        FakeProvider("fake:a", text=GOOD))
    r = p.answer("  [MOCK] câu hỏi  ")
    assert retriever.calls == [("[MOCK] câu hỏi", 5)]
    assert r.status is AnswerStatus.ANSWERED and not r.refused
    assert [s.chunk_id for s in r.sources] == ["c1"]
    assert r.warnings == ()
    assert r.provider == "fake:a"
    assert r.retrieved_ids == ("c1", "c2")
    assert set(r.timings_ms) == {"retrieve", "llm", "total"}


def test_layer2_llm_refusal_drops_sources():
    r = make([mock_chunk()], FakeProvider(text=REFUSAL_MESSAGE))[0].answer("[MOCK] q")
    assert r.status is AnswerStatus.REFUSED_LLM
    assert r.answer == REFUSAL_MESSAGE and r.sources == ()


def test_warnings_for_invalid_missing_citations_and_ocr():
    noisy = mock_chunk(article="Điều 1", noisy=True)
    text = f"[MOCK] A [{MOCK_SO_HIEU} - Điều 1]. B [{MOCK_SO_HIEU} - Điều 9]."
    r = make([noisy], FakeProvider(text=text))[0].answer("[MOCK] q")
    assert r.status is AnswerStatus.ANSWERED
    assert any("không có trong ngữ cảnh" in w and "Điều 9" in w for w in r.warnings)
    assert any("nhiễu OCR" in w for w in r.warnings)
    r2 = make([mock_chunk()], FakeProvider(text="[MOCK] không trích dẫn"))[0].answer("[MOCK] q")
    assert any("không kèm trích dẫn" in w for w in r2.warnings)


def test_llm_error_returns_error_status():
    r = make([mock_chunk()], FakeProvider(error=RetryableLLMError("[MOCK] 503", 503)))[0].answer("[MOCK] q")
    assert r.status is AnswerStatus.ERROR
    assert "[MOCK] 503" in r.warnings[0]


def test_empty_question_rejected():
    with pytest.raises(ValueError):
        make([mock_chunk()], FakeProvider(text=GOOD))[0].answer("   ")


def test_stream_events_meta_deltas_done():
    p, _ = make([mock_chunk()], FakeProvider("fake:s", pieces=["[MOCK] Ý ", f"[{MOCK_SO_HIEU} - Điều 1]"]))
    events = list(p.stream("[MOCK] q"))
    assert [e.kind for e in events] == ["meta", "delta", "delta", "done"]
    assert events[0].prepared.decision.passed
    res = events[-1].result
    assert res.status is AnswerStatus.ANSWERED and res.provider == "fake:s"
    assert {"ttft", "llm", "total"} <= set(res.timings_ms)


def test_stream_threshold_refusal_and_error():
    events = list(make([mock_chunk(dense=0.1)], FakeProvider(text=GOOD))[0].stream("[MOCK] q"))
    assert [e.kind for e in events] == ["meta", "done"]
    assert events[-1].result.status is AnswerStatus.REFUSED_THRESHOLD
    err = list(make([mock_chunk()], FakeProvider(error=RetryableLLMError("x", 429)))[0].stream("[MOCK] q"))
    assert err[-1].result.status is AnswerStatus.ERROR


def test_sources_as_dicts_optional_text():
    r = make([mock_chunk(chunk_id="c1")], FakeProvider(text=GOOD))[0].answer("[MOCK] q")
    d = sources_as_dicts(r.sources)[0]
    assert d["chunk_id"] == "c1" and "text" not in d
    assert "text" in sources_as_dicts(r.sources, with_text=True)[0]


# ---------------- CLI ----------------


@pytest.mark.parametrize("stream", [True, False])
def test_cli_ask_shows_answer_sources_and_status(stream):
    p, _ = make([mock_chunk(chunk_id="c1", noisy=True)], FakeProvider("fake:a", pieces=[GOOD], text=GOOD))
    out = io.StringIO()
    r = cli.ask(p, "[MOCK] q", stream=stream, as_json=False, out=out)
    text = out.getvalue()
    assert r.status is AnswerStatus.ANSWERED
    assert "[MOCK] Ý trả lời" in text
    assert "Nguồn trích dẫn" in text and "bảng nhiễu OCR" in text
    assert cli.STATUS_LABELS[AnswerStatus.ANSWERED] in text
    assert "model: fake:a" in text


@pytest.mark.parametrize(
    "dense,text,status",
    [(0.1, GOOD, AnswerStatus.REFUSED_THRESHOLD), (0.8, REFUSAL_MESSAGE, AnswerStatus.REFUSED_LLM)],
)
def test_cli_shows_which_layer_refused(dense, text, status):
    p, _ = make([mock_chunk(dense=dense)], FakeProvider(pieces=[text], text=text))
    out = io.StringIO()
    cli.ask(p, "[MOCK] q", stream=True, as_json=False, out=out)
    assert cli.STATUS_LABELS[status] in out.getvalue()
    assert REFUSAL_MESSAGE in out.getvalue()


@pytest.fixture
def fake_cli(monkeypatch):
    import rag.db

    p, retriever = make([mock_chunk()], FakeProvider(pieces=[GOOD], text=GOOD))
    closed = []
    monkeypatch.setattr(cli, "build_pipeline", lambda threshold=None, top_k=None: p)
    monkeypatch.setattr(rag.db, "close_pool", lambda: closed.append(True))
    return retriever, closed


def test_cli_main_single_question(fake_cli, capsys):
    retriever, closed = fake_cli
    assert cli.main(["[MOCK] một câu", "--no-stream"]) == 0
    assert retriever.calls == [("[MOCK] một câu", 5)] and closed == [True]
    assert "Đã trả lời" in capsys.readouterr().out


def test_cli_main_interactive_loop(fake_cli, monkeypatch, capsys):
    retriever, closed = fake_cli
    answers = iter(["", "[MOCK] câu 1", "exit"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    assert cli.main([]) == 0
    assert retriever.calls == [("[MOCK] câu 1", 5)] and closed == [True]


def test_cli_main_interactive_eof(fake_cli, monkeypatch):
    def raise_eof(prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", raise_eof)
    assert cli.main([]) == 0


def test_cli_json_output():
    p, _ = make([mock_chunk(chunk_id="c1")], FakeProvider(text=GOOD))
    out = io.StringIO()
    cli.ask(p, "[MOCK] q", stream=True, as_json=True, out=out)
    data = json.loads(out.getvalue())
    assert data["status"] == "answered"
    assert data["sources"][0]["chunk_id"] == "c1"
    assert data["citations"][0]["valid"] is True


def test_answer_without_valid_citation_is_unverified():
    for text in ("[MOCK] trả lời không trích dẫn", f"[MOCK] trích sai [{MOCK_SO_HIEU} - Điều 99]"):
        r = make([mock_chunk(article="Điều 1")], FakeProvider(text=text))[0].answer("[MOCK] q")
        assert r.status is AnswerStatus.UNVERIFIED and r.sources == ()
        assert r.warnings


def test_non_retryable_llm_error_hides_details_from_user():
    from rag.generation.llm_client import LLMError

    r = make([mock_chunk()], FakeProvider(error=LLMError("[MOCK] 400 body bí mật")))[0].answer("[MOCK] q")
    assert r.status is AnswerStatus.ERROR
    assert "bí mật" not in " ".join(r.warnings)


def test_parenthesized_citation_is_answered_and_wrong_one_is_unverified():
    chunk = mock_chunk(article="Phụ lục II", chunk_id="p2")
    ok = make([chunk], FakeProvider(text=f"[MOCK] hồ sơ (nếu có)\n*({MOCK_SO_HIEU} - Phụ lục II)*"))[0].answer("[MOCK] q")
    assert ok.status is AnswerStatus.ANSWERED and ok.warnings == () and [s.chunk_id for s in ok.sources] == ["p2"]
    bad = make([chunk], FakeProvider(text=f"[MOCK] hồ sơ ({MOCK_SO_HIEU} - Phụ lục 9)"))[0].answer("[MOCK] q")
    assert bad.status is AnswerStatus.UNVERIFIED and bad.sources == () and "Phụ lục 9" in bad.warnings[0]

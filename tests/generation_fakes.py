"""Dữ liệu và đối tượng giả lập dùng chung cho test GĐ3. Chỉ dùng văn bản [MOCK] (RULES.md §1)."""
import os
import sys
from types import MappingProxyType

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from rag.retrieval.types import RetrievedChunk  # noqa: E402

MOCK_SO_HIEU = "901/QĐ-MOCK"
MOCK_SO_HIEU_2 = "902/QĐ-MOCK"


def mock_meta(article="Điều 1", khoan=None, so_hieu=MOCK_SO_HIEU, chunk_id=None, noisy=False, ap_dung="[MOCK] từ năm học A"):
    citation = f"[{so_hieu} - {article}{', ' + khoan if khoan else ''}]"
    return {
        "chunk_id": chunk_id or f"mock#{so_hieu}-{article}-{khoan}",
        "doc_id": "mock_doc_01",
        "so_hieu": so_hieu,
        "doc_title": "[MOCK_DOC_01] Văn bản giả lập",
        "hieu_luc": "con_hieu_luc",
        "ap_dung": ap_dung,
        "article": article,
        "khoan": khoan,
        "page": "3-4",
        "citation": citation,
        "content": f"[{so_hieu} - [MOCK_DOC_01]] | {article}\n[MOCK_DOC_01] {article}: Nội dung giả lập số một.",
        "ocr_noisy_table": noisy,
        "tim_kiem_mac_dinh": True,
    }


def mock_chunk(dense=0.7, **kw):
    meta = mock_meta(**kw)
    return RetrievedChunk(
        chunk_id=meta["chunk_id"], rrf_score=0.03, dense_score=dense, bm25_score=None,
        dense_rank=1, bm25_rank=None, dense_backfilled=False, metadata=MappingProxyType(meta),
    )


class FakeRetriever:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.calls = []

    def retrieve(self, query, top_k=None):
        self.calls.append((query, top_k))
        return list(self.chunks)


class FakeProvider:
    """Provider giả: trả text cố định, hoặc ném lỗi cho generate/stream (có thể sau mẩu đầu)."""

    def __init__(self, name="fake:a", text="", pieces=None, error=None, error_after_first=False):
        self.name = name
        self.text = text
        self.pieces = pieces if pieces is not None else ([text] if text else [])
        self.error = error
        self.error_after_first = error_after_first
        self.calls = 0

    def generate(self, system, user):
        self.calls += 1
        if self.error:
            raise self.error
        return self.text

    def stream(self, system, user):
        self.calls += 1
        if self.error and not self.error_after_first:
            raise self.error
        for i, p in enumerate(self.pieces):
            yield p
            if self.error and self.error_after_first and i == 0:
                raise self.error

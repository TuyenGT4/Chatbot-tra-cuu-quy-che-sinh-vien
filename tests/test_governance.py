"""Test Phase 2 không cần DB: luật sửa chunk, nhúng lại có hạn chờ, xuất golden set, báo cáo eval, kiểm tra request.

Dữ liệu chỉ là [MOCK], không chứa nội dung quy chế thật (RULES.md §1).
"""
import json
import os
import sys
import threading
import time
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

sys.path.insert(0, os.path.dirname(__file__))

from test_admin import auth_headers, env  # noqa: E402,F401  (fixture dùng chung)

from rag.api import admin_service  # noqa: E402
from rag.api.chunk_service import ChunkChange, ChunkError, normalize_text, plan_fields, search_choice  # noqa: E402
from rag.api.eval_reports import REPORTS, read_reports  # noqa: E402
from rag.api.golden_export import build_golden_item, export_warnings  # noqa: E402
from rag.api.reembed import ReembedBusy, Reembedder, ReembedTimeout  # noqa: E402
from rag.api.repository_chunks import ChunkFilter, build_chunk_where  # noqa: E402
from rag.api.repository_governance import CleanupMismatch, CleanupReport  # noqa: E402
from rag.api.schemas_governance import ChunkPatchIn, CleanupIn, ExportGoldenIn  # noqa: E402
from rag.config import get_settings  # noqa: E402

T0 = datetime(2026, 1, 1, tzinfo=UTC)


class StubEmbedder:
    """Đếm token theo khoảng trắng; `gate` cho phép test giữ luồng nhúng lại."""

    dim = 3

    def __init__(self, vector=(1.0, 0.0, 0.0)):
        self.vector, self.gate, self.encoded = list(vector), None, []

    def count_tokens(self, text):
        if self.gate:
            self.gate.wait(5)
        return len(text.split())

    def encode(self, texts):
        self.encoded.append(list(texts))
        return [self.vector for _ in texts]


# ---------------- nhúng lại ----------------

def test_reembed_returns_tokens_and_vector():
    result = Reembedder(StubEmbedder()).embed("[MOCK] a b")
    assert result.n_tokens == 3 and result.vector == [1.0, 0.0, 0.0]


def test_reembed_over_limit_skips_encoding_unless_allowed():
    emb = StubEmbedder()
    reembedder = Reembedder(emb, max_tokens=2)
    assert reembedder.embed("a b c").vector is None and emb.encoded == []
    assert reembedder.embed("a b c", allow_over_limit=True).vector is not None


def test_reembed_timeout_keeps_slot_until_thread_ends_and_drops_the_job():
    emb = StubEmbedder()
    emb.gate = threading.Event()
    reembedder = Reembedder(emb, timeout_s=0.05)
    with pytest.raises(ReembedTimeout):
        reembedder.embed("a")
    with pytest.raises(ReembedBusy):  # luồng cũ chưa xong thì không chạy chồng thêm
        reembedder.embed("b")
    emb.gate.set()
    deadline = time.monotonic() + 5
    while reembedder._slot.locked() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert emb.encoded == []  # việc đã hết hạn không chiếm bge-m3 nữa
    assert reembedder.embed("c").n_tokens == 1


@pytest.mark.parametrize("vector", [[1.0, 2.0], [1.0, float("nan"), 0.0]])
def test_reembed_rejects_invalid_vector_and_frees_the_slot(vector):
    reembedder = Reembedder(StubEmbedder(vector))
    for _ in range(2):
        with pytest.raises(ValueError):
            reembedder.embed("a")


# ---------------- luật sửa chunk ----------------

def row(**over):
    return {"chunk_id": "c1", "content": "[MOCK] tiêu đề\n[MOCK] thân", "hieu_luc": "con_hieu_luc", "ap_dung": None,
            "bi_sua_doi_boi": None, "ocr_noisy_table": False, "loai_noi_dung": "noi_dung", "tim_kiem_mac_dinh": True,
            "manual_search_flag": None, "document_active": True, "updated_at": T0, **over}


def plan(current, choice=True, **values):
    return plan_fields(current, ChunkChange(T0, values), choice)


def test_unchanged_values_produce_no_write():
    current = row()
    assert plan(current, text=current["content"], tim_kiem_mac_dinh=True, ocr_noisy_table=False) == {}


def test_any_change_also_pins_the_search_choice():
    assert plan(row(), ocr_noisy_table=True) == {"ocr_noisy_table": True, "manual_search_flag": True}
    assert plan(row(), tim_kiem_mac_dinh=False) == {"manual_search_flag": False}


@pytest.mark.parametrize("current,values,code", [
    (row(), {"hieu_luc": "bi_sua_doi", "tim_kiem_mac_dinh": False}, "amended_by_required"),
    (row(), {"hieu_luc": "bi_sua_doi", "bi_sua_doi_boi": "[MOCK]"}, "amended_not_searchable"),
    (row(), {"bi_sua_doi_boi": "[MOCK]"}, "amended_by_unexpected"),
    (row(loai_noi_dung="mau_bieu"), {"tim_kiem_mac_dinh": True}, "template_not_searchable"),
    (row(), {"text": "[MOCK] tiêu đề khác\n[MOCK] thân"}, "header_changed"),
    (row(), {"text": "[MOCK] tiêu đề\n \n"}, "empty_text"),
])
def test_rules_reject_unsafe_edits(current, values, code):
    with pytest.raises(ChunkError) as err:
        plan(current, **values)
    assert (err.value.status, err.value.code) == (422, code)


def test_back_in_force_clears_the_amending_document():
    current = row(hieu_luc="bi_sua_doi", bi_sua_doi_boi="[MOCK]")
    assert plan(current, choice=False, hieu_luc="con_hieu_luc") == {
        "hieu_luc": "con_hieu_luc", "bi_sua_doi_boi": None, "manual_search_flag": False}


def test_unknown_choice_must_be_made_explicitly():
    with pytest.raises(ChunkError) as err:
        plan(row(), choice=None, ocr_noisy_table=True)
    assert err.value.code == "search_flag_required"


def test_normalize_text_only_touches_line_endings_and_outer_blank():
    assert normalize_text("[MOCK] h\r\n  a  b\r\n\r\nc \r\n", "[MOCK] h\ncũ") == "[MOCK] h\na  b\n\nc"


def test_search_choice_uses_file_flag_when_document_is_inactive(tmp_path):
    path = tmp_path / "chunks.jsonl"
    path.write_text(json.dumps({"chunk_id": "c1", "doc_id": "d1", "tim_kiem_mac_dinh": True}), encoding="utf-8")
    hidden = row(document_active=False, tim_kiem_mac_dinh=False)
    assert search_choice(hidden, path) is True  # FALSE trong DB chỉ do văn bản đang tắt
    assert search_choice({**hidden, "manual_search_flag": False}, path) is False
    assert search_choice({**hidden, "chunk_id": "không có"}, path) is None
    assert search_choice(row(tim_kiem_mac_dinh=False), path) is False


def test_desired_flags_and_eligible_counts_respect_manual_choice(tmp_path):
    chunks = [{"chunk_id": "c1", "doc_id": "d1", "tim_kiem_mac_dinh": True},
              {"chunk_id": "c2", "doc_id": "d1", "tim_kiem_mac_dinh": True}]
    manual = {"c1": ("d1", False), "cũ": ("d2", True)}
    assert admin_service.desired_flags(chunks, {"d2"}, manual) == {"c1": False, "c2": True, "cũ": False}
    path = tmp_path / "chunks.jsonl"
    path.write_text("\n".join(map(json.dumps, chunks)), encoding="utf-8")
    assert admin_service.eligible_counts(path, manual) == {"d1": 1, "d2": 1}


def test_chunk_where_escapes_search_and_keeps_counts_scope_separate():
    scope, scope_params, where, params = build_chunk_where(
        ChunkFilter(doc_id="d1", search="50%\x00", ocr_noisy_table=True))
    assert scope_params == ["d1", "%50\\%%", "%50\\%%", "%50\\%%"] and "ocr_noisy_table" not in scope
    assert where.startswith(scope) and params == [*scope_params, True]


# ---------------- request ----------------

@pytest.mark.parametrize("body", [
    {"tim_kiem_mac_dinh": None}, {"text": "a\x00b"}, {"so_hieu": "[MOCK]"}, {"hieu_luc": "khac"}, {"text": "a" * 20_001}])
def test_patch_rejects_invalid_body(body):
    with pytest.raises(ValidationError):
        ChunkPatchIn.model_validate({"updated_at": T0.isoformat(), **body})


def test_patch_only_reports_fields_that_were_sent():
    body = ChunkPatchIn.model_validate({"updated_at": T0.isoformat(), "ap_dung": "  ", "ocr_noisy_table": True})
    assert body.values() == {"ap_dung": None, "ocr_noisy_table": True}


@pytest.mark.parametrize("body", [
    {"category": "tinh_huong", "expected_chunk_ids": ["c1"]},
    {"message_id": 1, "message_ids": [2], "category": "tinh_huong", "expected_chunk_ids": ["c1"]},
    {"message_id": 1, "category": "tinh_huong"},
    {"message_id": 1, "category": "ngoai_pham_vi", "expected_chunk_ids": ["c1"]},
    {"message_ids": [0], "category": "ngoai_pham_vi"},
])
def test_export_rejects_inconsistent_body(body):
    with pytest.raises(ValidationError):
        ExportGoldenIn.model_validate(body)


def test_cleanup_defaults_to_dry_run_and_needs_expected_count_to_delete():
    assert CleanupIn().dry_run is True and CleanupIn().older_than_days == 90
    for body in ({"dry_run": False}, {"older_than_days": 6}):
        with pytest.raises(ValidationError):
            CleanupIn.model_validate(body)


# ---------------- golden set ----------------

REFS = {"d1#a": {"doc_id": "d1", "citation": "[MOCK A]", "tim_kiem_mac_dinh": True},
        "d2#b": {"doc_id": "d2", "citation": "[MOCK A]", "tim_kiem_mac_dinh": False}}


def test_golden_item_has_the_same_keys_and_order_as_the_v2_file():
    path = os.path.join(os.path.dirname(__file__), "..", "eval", "golden_set_v2.json")
    with open(path, encoding="utf-8") as f:
        reference = next(i for i in json.load(f)["items"] if not {"trap_chunk_ids", "ghi_chu", "known_gap"} & set(i))
    item = build_golden_item("msg-7", "[MOCK] hỏi?", "tinh_huong", ["d1#a", "d2#b", "d1#a"], REFS)
    assert list(item) == list(reference)
    assert item["expected_chunk_ids"] == ["d1#a", "d2#b"] and item["expected_citations"] == ["[MOCK A]"]
    assert item["doc_id"] == "d1" and item["in_scope"] is True and item["verified"] is False


def test_golden_item_out_of_scope_and_notes():
    item = build_golden_item("msg-8", "[MOCK] hỏi?", "ngoai_pham_vi", [], {}, " [MOCK] ghi chú ")
    assert (item["doc_id"], item["in_scope"], item["expected_citations"]) == (None, False, [])
    assert item["ghi_chu"] == "[MOCK] ghi chú"


def test_export_warns_about_hidden_chunks():
    assert "d2#b" in export_warnings(REFS)[0] and export_warnings({"d1#a": REFS["d1#a"]}) == []


# ---------------- báo cáo eval ----------------

def test_reports_missing_directory_gives_warning(tmp_path):
    reports, warning = read_reports(tmp_path / "không-có")
    assert reports == [] and "docs/eval" in warning


def test_reports_only_reads_allowlisted_files_inside_the_directory(tmp_path):
    root = tmp_path / "eval"
    root.mkdir()
    (root / "eval_e2e_v2.md").write_text("# [MOCK]", encoding="utf-8")
    (root / "ghi_chu_rieng.md").write_text("[MOCK] không được đọc", encoding="utf-8")
    (tmp_path / "ngoai.md").write_text("[MOCK] ngoài", encoding="utf-8")
    (root / "eval_retrieval.md").symlink_to(tmp_path / "ngoai.md")
    reports, warning = read_reports(root)
    assert [r.id for r in reports] == ["eval_e2e_v2"] and reports[0].markdown == "# [MOCK]"
    assert "eval_retrieval.md" in warning


def test_allowlisted_reports_exist_in_the_repo():
    root = os.path.join(os.path.dirname(__file__), "..", "docs", "eval")
    assert all(os.path.isfile(os.path.join(root, f"{r}.md")) for r in REPORTS)


def test_eval_reports_endpoint_does_not_fail_without_directory(env, monkeypatch, tmp_path):  # noqa: F811
    client = env[0]
    monkeypatch.setenv("EVAL_REPORTS_DIR", str(tmp_path / "không-có"))
    get_settings.cache_clear()
    resp = client.get("/api/admin/eval-reports", headers=auth_headers(client))
    assert resp.status_code == 200
    assert resp.json()["available"] is False and resp.json()["reports"] == [] and resp.json()["warning"]


# ---------------- dọn phiên và audit của Phase 1 qua HTTP ----------------

class StubGovernance:
    def __init__(self):
        self.deleted = []

    def preview_cleanup(self, days):
        return CleanupReport(3, 12)

    def cleanup(self, days, expected, actor):
        if expected != 3:
            raise CleanupMismatch(3)
        self.deleted.append((days, actor.username))
        return CleanupReport(3, 12)


def test_cleanup_dry_run_never_deletes_and_mismatch_is_409(env):  # noqa: F811
    client, _, _, svc, _ = env
    svc.governance = StubGovernance()
    headers = auth_headers(client)

    def post(**body):
        return client.post("/api/admin/sessions/cleanup", headers=headers, json=body)
    assert post().json() == {"dry_run": True, "older_than_days": 90, "sessions": 3, "messages": 12}
    assert post(dry_run=False, expected_sessions=2).status_code == 409
    assert svc.governance.deleted == []
    assert post(dry_run=False, expected_sessions=3).json()["dry_run"] is False
    assert svc.governance.deleted == [(90, "admin")]


def test_document_toggle_and_reindex_write_audit(env):  # noqa: F811
    client, repo, *_ = env
    headers = auth_headers(client)
    client.patch("/api/admin/documents/d1", headers=headers, json={"is_active": False})
    client.post("/api/admin/reindex", headers=headers)
    (actor, toggle), (_, reindex) = repo.audits
    assert actor.username == "admin" and actor.ip
    assert (toggle.action, toggle.target_id) == ("document.set_active", "d1")
    assert toggle.before == {"is_active": True, "tim_kiem_mac_dinh": {"c1": True, "c2": True}}
    assert toggle.after == {"is_active": False, "tim_kiem_mac_dinh": {"c1": False, "c2": False}}
    assert reindex.action == "index.reindex" and reindex.after["tim_kiem_mac_dinh"] == {}


def test_new_endpoints_report_503_when_not_configured(env):  # noqa: F811
    client = env[0]
    headers = auth_headers(client)
    for path in ("chunks", "chunks/d%231", "audit-logs", "sessions/stats"):
        assert client.get(f"/api/admin/{path}", headers=headers).status_code == 503

"""Unit test cho rag.migrate, rag.db_check và phần kiểm tra dữ liệu của rag.ingest (không cần DB hay model)."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from rag.db_check import CheckReport  # noqa: E402
from rag.ingest import (  # noqa: E402
    COLUMNS,
    ChunkDataError,
    build_records,
    chunk_to_row,
    validate_chunks,
)
from rag.migrate import (  # noqa: E402
    MIGRATIONS_DIR,
    MigrationError,
    load_migrations,
    pending_migrations,
)

MOCK = {"chunk_id": "mock#1", "doc_id": "mock", "citation": "[MOCK]", "text": "[MOCK] nội dung"}


def write(directory, **files):
    for name, sql in files.items():
        (directory / f"{name}.sql").write_bytes(sql.encode())
    return directory


def test_repo_migrations_load_in_order():
    versions = [m.version for m in load_migrations(MIGRATIONS_DIR)]
    assert versions == [f"{i:04d}" for i in range(1, len(versions) + 1)]


def test_checksum_ignores_line_endings_but_not_content(tmp_path):
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir(); (tmp_path / "c").mkdir()
    lf = load_migrations(write(tmp_path / "a", **{"0001_x": "SELECT 1;\n"}))[0]
    crlf = load_migrations(write(tmp_path / "b", **{"0001_x": "SELECT 1;\r\n"}))[0]
    other = load_migrations(write(tmp_path / "c", **{"0001_x": "SELECT 2;\n"}))[0]
    assert lf.checksum == crlf.checksum != other.checksum


@pytest.mark.parametrize("files", [{"1_x": ""}, {"0001_a": "", "0001_b": ""}, {}])
def test_invalid_migration_directory_is_rejected(tmp_path, files):
    with pytest.raises(MigrationError):
        load_migrations(write(tmp_path, **files))


def test_pending_returns_only_unapplied(tmp_path):
    ms = load_migrations(write(tmp_path, **{"0001_a": "A", "0002_b": "B"}))
    assert pending_migrations(ms, {}) == ms
    assert pending_migrations(ms, {"0001": ms[0].checksum}) == ms[1:]


@pytest.mark.parametrize("applied, message", [
    ({"0001": "khác"}, "bị sửa nội dung"),
    ({"0009": "x"}, "không có trong mã nguồn"),
])
def test_pending_rejects_inconsistent_history(tmp_path, applied, message):
    ms = load_migrations(write(tmp_path, **{"0001_a": "A", "0002_b": "B"}))
    with pytest.raises(MigrationError, match=message):
        pending_migrations(ms, applied)


def test_pending_rejects_migration_inserted_before_applied_one(tmp_path):
    ms = load_migrations(write(tmp_path, **{"0001_a": "A", "0002_b": "B"}))
    with pytest.raises(MigrationError, match="nhỏ hơn"):
        pending_migrations(ms, {"0002": ms[1].checksum})


@pytest.mark.parametrize("key", ["chunk_id", "doc_id", "citation", "text"])
@pytest.mark.parametrize("how", ["absent", "empty"])
def test_missing_required_key_names_chunk_and_key(key, how):
    bad = {k: v for k, v in MOCK.items() if k != key} if how == "absent" else {**MOCK, key: ""}
    with pytest.raises(ChunkDataError, match=key):
        chunk_to_row(bad, [0.0])


def test_build_records_validates_before_embedding():
    class MustNotRun:
        dim = 1

        def encode(self, texts):
            raise AssertionError("không được nhúng khi dữ liệu lỗi")

    with pytest.raises(ChunkDataError):
        build_records([MOCK, {"chunk_id": "mock#2"}], MustNotRun())


def test_validate_chunks_rejects_empty_and_duplicate():
    validate_chunks([MOCK])
    with pytest.raises(ChunkDataError, match="không có dòng nào"):
        validate_chunks([])
    with pytest.raises(ChunkDataError, match="Trùng chunk_id: mock#1"):
        validate_chunks([MOCK, MOCK])


def test_every_field_in_chunks_jsonl_is_ingested(chunks_path):
    """Thêm trường mới vào chunks.jsonl mà quên COLUMNS thì test này đỏ, thay vì mất trường âm thầm."""
    with open(chunks_path, encoding="utf-8") as fh:
        fields = set().union(*(json.loads(line) for line in fh if line.strip()))
    assert fields - {"text"} == set(COLUMNS) - {"content", "embedding"}


def test_check_report_separates_errors_from_warnings():
    ok = CheckReport(chunks=2, searchable=1, null_embeddings=0, documents=1)
    assert ok.errors == [] and ok.warnings == []
    warn = CheckReport(2, 1, 0, 1, empty_doc_ids=("d",), stale_chunk_ids=("d#1",))
    assert warn.errors == [] and len(warn.warnings) == 2
    bad = CheckReport(0, 0, 1, 0, orphan_doc_ids=("d",), exposed_chunks=1, missing_chunk_ids=("d#1",))
    assert len(bad.errors) == 5

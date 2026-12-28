"""Prompt có phiên bản: bản đang bật nằm trong PostgreSQL, bản sao trong RAM để mỗi câu hỏi không phải đọc DB.

File trong `prompts/` là nội dung khởi tạo (v1) và là bản dự phòng khi chưa đọc được DB; CLI và bộ đánh giá luôn dùng file.
"""
from __future__ import annotations

import logging
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from psycopg.rows import class_row

from ..generation.prompt import DEFAULT_PROMPT_PATH
from ..generation.prompt_rules import PROMPT_KEYS, PromptKey, render
from ..generation.query_rewrite import DEFAULT_REWRITE_PROMPT_PATH
from .audit import Actor, AuditEntry, insert_audit, write_transaction

logger = logging.getLogger(__name__)

PROMPT_FILES = {"system_prompt": DEFAULT_PROMPT_PATH, "query_rewrite": DEFAULT_REWRITE_PROMPT_PATH}
SEED_NOTE = "Khởi tạo từ file trong thư mục prompts/"
_COLUMNS = "id, prompt_key, version, content, change_note, is_active, created_by, created_at"


@dataclass(frozen=True)
class PromptVersion:
    id: int
    prompt_key: PromptKey
    version: int
    content: str
    change_note: str
    is_active: bool
    created_by: str
    created_at: datetime


class PromptConflict(Exception):
    """Phiên bản đang bật khác với bản admin đã thấy."""

    def __init__(self, active_version: int | None) -> None:
        super().__init__(active_version)
        self.active_version = active_version


def file_content(key: PromptKey) -> str:
    return PROMPT_FILES[key].read_text(encoding="utf-8").strip()


class PgPromptRepository:
    def __init__(self, pool) -> None:
        self.pool = pool

    def list(self) -> Sequence[PromptVersion]:
        with self.pool.connection() as conn, conn.cursor(row_factory=class_row(PromptVersion)) as cur:
            return cur.execute(f"SELECT {_COLUMNS} FROM prompt_versions ORDER BY prompt_key, version DESC").fetchall()

    def active(self) -> dict[str, PromptVersion]:
        with self.pool.connection() as conn, conn.cursor(row_factory=class_row(PromptVersion)) as cur:
            return {p.prompt_key: p for p in cur.execute(
                f"SELECT {_COLUMNS} FROM prompt_versions WHERE is_active").fetchall()}

    def seed(self, contents: Mapping[str, str]) -> list[str]:
        """Tạo v1 cho prompt chưa có phiên bản nào. An toàn khi nhiều tiến trình cùng khởi động."""
        created = []
        with write_transaction(self.pool) as conn:
            for key, content in contents.items():
                row = conn.execute(
                    "INSERT INTO prompt_versions (prompt_key, version, content, change_note, is_active, created_by) "
                    "SELECT %s, 1, %s, %s, TRUE, 'system' WHERE NOT EXISTS "
                    "(SELECT 1 FROM prompt_versions WHERE prompt_key = %s) "
                    "ON CONFLICT DO NOTHING RETURNING version", [key, content, SEED_NOTE, key]).fetchone()
                if row:
                    created.append(key)
                    insert_audit(conn, Actor("system"), AuditEntry("prompt.seed", "prompt", key, None, {"version": 1}))
        return created

    def _switch(self, conn, key: PromptKey, expected_active: int) -> int | None:
        """Khóa các phiên bản của prompt rồi tắt bản đang bật. Trả số phiên bản lớn nhất."""
        rows = conn.execute("SELECT version, is_active FROM prompt_versions WHERE prompt_key = %s ORDER BY version "
                            "FOR UPDATE", [key]).fetchall()
        active = next((v for v, on in rows if on), None)
        if active != expected_active:
            raise PromptConflict(active)
        conn.execute("UPDATE prompt_versions SET is_active = FALSE WHERE prompt_key = %s AND is_active", [key])
        return max(v for v, _ in rows)

    def save(self, key: PromptKey, content: str, note: str, expected_active: int, actor: Actor) -> int:
        with write_transaction(self.pool) as conn:
            version = self._switch(conn, key, expected_active) + 1
            conn.execute("INSERT INTO prompt_versions (prompt_key, version, content, change_note, is_active, "
                         "created_by) VALUES (%s, %s, %s, %s, TRUE, %s)", [key, version, content, note, actor.username])
            insert_audit(conn, actor, AuditEntry("prompt.activate", "prompt", key, {"active_version": expected_active},
                                                 {"active_version": version, "change_note": note}))
        return version

    def rollback(self, key: PromptKey, version: int, expected_active: int, actor: Actor) -> bool:
        """Bật lại một phiên bản cũ. Trả False nếu không có phiên bản đó."""
        with write_transaction(self.pool) as conn:
            if conn.execute("SELECT 1 FROM prompt_versions WHERE prompt_key = %s AND version = %s",
                            [key, version]).fetchone() is None:
                return False
            self._switch(conn, key, expected_active)
            conn.execute("UPDATE prompt_versions SET is_active = TRUE WHERE prompt_key = %s AND version = %s",
                         [key, version])
            insert_audit(conn, actor, AuditEntry("prompt.rollback", "prompt", key, {"active_version": expected_active},
                                                 {"active_version": version}))
        return True


class PromptStore:
    def __init__(self, repo: PgPromptRepository) -> None:
        self.repo = repo
        self._lock = threading.Lock()
        self._active: Mapping[str, PromptVersion] = {}

    def start(self) -> None:
        self.repo.seed({key: file_content(key) for key in PROMPT_KEYS})
        self.refresh()

    def refresh(self) -> None:
        with self._lock:  # hai lượt đọc chồng nhau không được cài bản cũ đè lên bản mới
            self._active = self.repo.active()

    def text(self, key: PromptKey) -> str:
        active = self._active.get(key)
        if active is None:
            logger.warning("Chưa có phiên bản %s trong DB, dùng file", key)
            return render(key, file_content(key))
        return render(key, active.content)

    def versions(self) -> dict[str, Any]:
        return {key: p.version for key, p in self._active.items()}

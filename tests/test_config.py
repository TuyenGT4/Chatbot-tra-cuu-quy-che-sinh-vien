"""Test giá trị mặc định / kiểm tra hợp lệ của src/rag/config.py (không đọc .env thật)."""
import os
import sys

import pytest
from pydantic import ValidationError

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from rag.config import Settings  # noqa: E402


@pytest.fixture
def clean_env(monkeypatch):
    for key in ("GEMINI_MODEL", "GEMINI_THINKING_LEVEL"):
        monkeypatch.delenv(key, raising=False)


def test_default_gemini_model_and_thinking_level(clean_env):
    s = Settings(_env_file=None)
    assert s.gemini_model == "gemini-3.5-flash"
    assert s.gemini_thinking_level == "minimal"


def test_thinking_level_read_from_env(clean_env, monkeypatch):
    monkeypatch.setenv("GEMINI_THINKING_LEVEL", "low")
    assert Settings(_env_file=None).gemini_thinking_level == "low"


def test_invalid_thinking_level_rejected(clean_env, monkeypatch):
    monkeypatch.setenv("GEMINI_THINKING_LEVEL", "turbo")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)

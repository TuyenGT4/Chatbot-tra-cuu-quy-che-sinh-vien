"""Bộ sinh vector embedding bằng bge-m3 (đa ngôn ngữ, tốt cho tiếng Việt).

Tách sau một Protocol để lớp nạp/truy xuất dễ mock trong test, không phải tải model.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable


@runtime_checkable
class Embedder(Protocol):
    dim: int

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        """Trả về list vector đã chuẩn hóa (cosine) tương ứng từng văn bản."""
        ...


class BgeM3Embedder:
    """Bọc SentenceTransformer bge-m3; tải model một lần (lazy)."""

    def __init__(self, model_name: str = "BAAI/bge-m3", dim: int = 1024, batch_size: int = 16) -> None:
        self.model_name = model_name
        self.dim = dim
        self.batch_size = batch_size
        self._model = None

    def _ensure(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer  # import trễ: test không cần torch

            self._model = SentenceTransformer(self.model_name)
        return self._model

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._ensure()
        vecs = model.encode(
            list(texts),
            batch_size=self.batch_size,
            normalize_embeddings=True,   # cosine
            show_progress_bar=False,
        )
        return [v.tolist() for v in vecs]

    def count_tokens(self, text: str) -> int:
        """Số token gồm cả token đặc biệt, cùng cách đếm với scripts/chunk.py."""
        return len(self._ensure().tokenizer(text, add_special_tokens=True)["input_ids"])

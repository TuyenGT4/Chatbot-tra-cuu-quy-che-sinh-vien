"""Cấu hình tập trung, đọc từ biến môi trường / .env (pydantic-settings).

Không hardcode bí mật trong mã nguồn (security.md); mọi khóa lấy từ .env.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # PostgreSQL + pgvector
    postgres_user: str = Field("postgres", alias="POSTGRES_USER")
    postgres_password: str = Field("", alias="POSTGRES_PASSWORD")
    postgres_db: str = Field("rag_chatbot", alias="POSTGRES_DB")
    postgres_host: str = Field("localhost", alias="POSTGRES_HOST")
    postgres_port: int = Field(5432, alias="POSTGRES_PORT")

    # LLM sinh câu trả lời
    gemini_api_key: str = Field("", alias="GEMINI_API_KEY")
    # Chốt 2026-12-10 theo spike (docs/spike_gemini_results.md): gemini-2.5-flash đã trả 404.
    gemini_model: str = Field("gemini-3.5-flash", alias="GEMINI_MODEL")
    # Mức thinking của Gemini 3+; "minimal" cho TTFT ~0,9 s, mặc định của model ~7,5 s.
    gemini_thinking_level: Literal["minimal", "low", "medium", "high"] = Field(
        "minimal", alias="GEMINI_THINKING_LEVEL"
    )

    # Embedding
    embedding_model: str = Field("BAAI/bge-m3", alias="EMBEDDING_MODEL")
    embedding_dim: int = Field(1024, alias="EMBEDDING_DIM")
    embedding_batch_size: int = Field(16, alias="EMBEDDING_BATCH_SIZE")

    # Ngưỡng truy xuất (fallback khi không đủ liên quan -> không gọi LLM) — RULES.md §4
    retrieval_top_k: int = Field(5, alias="RETRIEVAL_TOP_K")
    similarity_threshold: float = Field(0.45, alias="SIMILARITY_THRESHOLD")

    @property
    def dsn(self) -> str:
        """Chuỗi kết nối psycopg (không lộ trong log)."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()

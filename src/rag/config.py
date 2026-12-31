"""Cấu hình tập trung, đọc từ biến môi trường / .env (pydantic-settings).

Không hardcode bí mật trong mã nguồn (security.md); mọi khóa lấy từ .env.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LLM_PROVIDER_KINDS = ("gemini", "openai_compat")


def parse_provider_chain(value: str) -> tuple[tuple[str, str], ...]:
    """'openai_compat:hãng/model, gemini:model' → ((loại, model), ...); chỉ tách ở dấu ':' đầu vì model có thể chứa ':'."""
    if not value.strip():
        return ()
    chain = []
    for item in value.split(","):
        kind, _, model = item.strip().partition(":")
        if kind not in LLM_PROVIDER_KINDS or not model.strip():
            raise ValueError(f"tầng {item.strip()!r} phải có dạng <loại>:<model>, loại là {' | '.join(LLM_PROVIDER_KINDS)}")
        chain.append((kind, model.strip()))
    if len(set(chain)) != len(chain):
        raise ValueError("chuỗi provider có tầng bị lặp")
    return tuple(chain)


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
    # Chốt 2026-12-10 theo spike (docs/eval/spike_gemini_results.md): gemini-2.5-flash đã trả 404.
    gemini_model: str = Field("gemini-3.5-flash", alias="GEMINI_MODEL")
    # Mức thinking của Gemini 3+; "minimal" cho TTFT ~0,9 s, mặc định của model ~7,5 s.
    gemini_thinking_level: Literal["minimal", "low", "medium", "high"] = Field(
        "minimal", alias="GEMINI_THINKING_LEVEL"
    )

    # Gọi LLM (GĐ3): timeout mỗi request và model/provider dự phòng khi 429/503/timeout
    llm_timeout_s: float = Field(20.0, gt=0, alias="LLM_TIMEOUT_S")
    # Hạn tổng chờ mẩu text đầu tiên khi stream qua endpoint chuẩn OpenAI (dòng giữ kết nối không gia hạn)
    llm_first_token_timeout_s: float = Field(30.0, gt=0, alias="LLM_FIRST_TOKEN_TIMEOUT_S")
    # Thứ tự gọi LLM tự khai báo, ví dụ "openai_compat:hãng/model,gemini:model". Có giá trị thì thay cho GEMINI_MODEL,
    # LLM_FALLBACK_PROVIDER, GEMINI_FALLBACK_MODEL và FALLBACK_MODEL; trống = Gemini chính + dự phòng như dưới đây.
    llm_provider_chain: str = Field("", alias="LLM_PROVIDER_CHAIN")
    llm_fallback_provider: Literal["gemini", "openai_compat", "none"] = Field(
        "gemini", alias="LLM_FALLBACK_PROVIDER"
    )
    gemini_fallback_model: str = Field("gemini-3.6-flash", alias="GEMINI_FALLBACK_MODEL")
    # Endpoint chuẩn OpenAI (OpenRouter); dùng khi LLM_FALLBACK_PROVIDER=openai_compat hoặc chuỗi trên có openai_compat
    fallback_api_key: str = Field("", alias="FALLBACK_API_KEY")
    fallback_base_url: str = Field("https://openrouter.ai/api/v1", alias="FALLBACK_BASE_URL")
    fallback_model: str = Field("openrouter/free", alias="FALLBACK_MODEL")

    # Embedding
    embedding_model: str = Field("BAAI/bge-m3", alias="EMBEDDING_MODEL")
    embedding_dim: int = Field(1024, alias="EMBEDDING_DIM")
    embedding_batch_size: int = Field(16, alias="EMBEDDING_BATCH_SIZE")

    # Ngưỡng truy xuất (fallback khi không đủ liên quan -> không gọi LLM) — RULES.md §4
    retrieval_top_k: int = Field(5, alias="RETRIEVAL_TOP_K")
    # Lớp chặn 1 (GĐ3): 0,50 < min 0,535 của câu trong phạm vi (docs/eval/eval_retrieval.md); tinh chỉnh ở GĐ6.
    similarity_threshold: float = Field(0.50, ge=0, le=1, alias="SIMILARITY_THRESHOLD")

    # API (GĐ4)
    chat_max_chars: int = Field(1000, ge=1, alias="CHAT_MAX_CHARS")
    # Số lượt hỏi-đáp gần nhất đưa vào bước viết lại câu hỏi nhiều lượt
    rewrite_history_turns: int = Field(3, ge=1, le=5, alias="REWRITE_HISTORY_TURNS")
    # slowapi: "số/đơn vị", ví dụ "10/minute"; theo địa chỉ IP của client
    rate_limit_chat: str = Field("10/minute", alias="RATE_LIMIT_CHAT")
    rate_limit_default: str = Field("60/minute", alias="RATE_LIMIT_DEFAULT")
    # Origin được gọi API từ trình duyệt, cách nhau bằng dấu phẩy. Chỉ cần origin phục vụ chat widget (iframe),
    # không cần khai báo từng website nhúng.
    cors_origins: str = Field(
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080,"
        "http://localhost:5174,http://127.0.0.1:5174",
        alias="CORS_ORIGINS",
    )

    # Quản trị (GĐ5): JWT_ALGORITHM trong .env bị bỏ qua, thuật toán cố định HS256 để tránh tấn công đổi thuật toán
    jwt_secret: str = Field("", alias="JWT_SECRET")
    jwt_expire_minutes: int = Field(60, ge=1, le=1440, alias="JWT_EXPIRE_MINUTES")
    rate_limit_login: str = Field("5/minute", alias="RATE_LIMIT_LOGIN")
    chunks_path: str = Field("dataset_processed/chunks.jsonl", alias="CHUNKS_PATH")
    # Hạn chờ khi nhúng lại một chunk admin vừa sửa; quá hạn trả 504 và giữ dữ liệu cũ
    reembed_timeout_s: float = Field(30.0, gt=0, le=80, alias="REEMBED_TIMEOUT_S")
    # Vận hành: hạn chờ bge-m3 của câu hỏi (tính cả xếp hàng), số lượt gọi LLM đồng thời, bộ đếm giới hạn tần suất dùng
    # chung (trống = RAM của tiến trình), số chunk mỗi lô khi nạp văn bản nền
    embed_timeout_s: float = Field(30.0, gt=0, le=80, alias="EMBED_TIMEOUT_S")
    max_concurrent_chats: int = Field(8, ge=1, le=32, alias="MAX_CONCURRENT_CHATS")
    redis_url: str = Field("", alias="REDIS_URL")
    ingest_batch_size: int = Field(4, ge=1, le=32, alias="INGEST_BATCH_SIZE")
    eval_reports_dir: str = Field("docs/eval", alias="EVAL_REPORTS_DIR")

    @field_validator("llm_provider_chain")
    @classmethod
    def _check_provider_chain(cls, value: str) -> str:
        parse_provider_chain(value)  # sai định dạng thì báo ngay lúc khởi động
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        """Danh sách origin đã bỏ khoảng trắng và dấu `/` cuối (trình duyệt gửi Origin không có `/`)."""
        return [o for o in (part.strip().rstrip("/") for part in self.cors_origins.split(",")) if o]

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

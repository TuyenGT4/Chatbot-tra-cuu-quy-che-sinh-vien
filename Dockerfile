# syntax=docker/dockerfile:1
# Image của backend, dùng chung cho API (uvicorn), migration và ingest; đổi lệnh chạy ở docker-compose.yml.
# Hai giao diện React có Dockerfile riêng trong frontend/ và admin-frontend/.
# Model bge-m3 KHÔNG đóng gói trong image: tải lần đầu vào volume HF_HOME (/hf-cache) rồi dùng lại.

# ---------- Stage 1: cài dependency bằng uv (layer chỉ đổi khi pyproject.toml / uv.lock đổi) ----------
FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# ---------- Stage 2: runtime gọn, chạy bằng user không phải root ----------
FROM python:3.12-slim AS runtime

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/hf-cache

RUN groupadd --gid 1000 app \
    && useradd --uid 1000 --gid app --create-home --shell /usr/sbin/nologin app \
    # Tạo sẵn và chown thư mục cache TRƯỚC khi chuyển sang USER app: named volume mới mount vào /hf-cache
    # sẽ thừa hưởng quyền này, tránh PermissionError khi tải model.
    && mkdir -p /hf-cache \
    && chown -R 1000:1000 /hf-cache

WORKDIR /app
COPY --from=builder --chown=app:app /app/.venv /app/.venv
COPY --chown=app:app src ./src
COPY --chown=app:app prompts ./prompts
# Chỉ chép thư mục migration (rag.migrate đọc từ /app/db/migrations).
COPY --chown=app:app db/migrations ./db/migrations

USER app
EXPOSE 8000

# Mặc định chạy API; migrate và ingest đổi `command` (xem docker-compose.yml).
CMD ["uvicorn", "rag.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

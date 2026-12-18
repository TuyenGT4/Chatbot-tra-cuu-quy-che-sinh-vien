# syntax=docker/dockerfile:1
# Một image dùng chung cho API (uvicorn) và giao diện (streamlit); đổi lệnh chạy ở docker-compose.yml.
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
    HF_HOME=/hf-cache \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

RUN groupadd --gid 1000 app \
    && useradd --uid 1000 --gid app --create-home --shell /usr/sbin/nologin app \
    # Tạo sẵn và chown thư mục cache TRƯỚC khi chuyển sang USER app: named volume mới mount vào /hf-cache
    # sẽ thừa hưởng quyền này, tránh PermissionError khi tải model.
    && mkdir -p /hf-cache \
    && chown -R 1000:1000 /hf-cache

WORKDIR /app
COPY --from=builder --chown=app:app /app/.venv /app/.venv
COPY --chown=app:app src ./src
COPY --chown=app:app ui ./ui
COPY --chown=app:app prompts ./prompts
# Chỉ chép đúng file schema (không chép cả thư mục db/, tránh kéo theo thư mục rỗng db/init.sql/).
COPY --chown=app:app db/schema.sql ./db/schema.sql

USER app
EXPOSE 8000 8501 8502

# Mặc định chạy API; giao diện đổi `command` (xem docker-compose.yml).
CMD ["uvicorn", "rag.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

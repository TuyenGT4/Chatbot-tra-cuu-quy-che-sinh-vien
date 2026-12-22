#!/usr/bin/env bash
# Dừng API, widget và hai giao diện Streamlit. PostgreSQL vẫn chạy (dữ liệu được giữ).
# Muốn tắt luôn PostgreSQL: docker compose stop db
cd "$(dirname "$0")/.."
for port in 8000 5173 8501 8502; do
  pids=$(ss -ltnp 2>/dev/null | grep ":$port " | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u || true)
  if [ -n "$pids" ]; then
    kill $pids 2>/dev/null || true
    echo "Đã dừng cổng $port"
  fi
done

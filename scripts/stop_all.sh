#!/usr/bin/env bash
# Dừng API, chat widget và RAG Ops Console chạy từ thư mục repo này. PostgreSQL vẫn chạy (dữ liệu được giữ).
# API không ở cổng 8000 thì thêm cổng: API_PORT=8010 bash scripts/stop_all.sh
# Muốn tắt luôn PostgreSQL: docker compose stop db
cd "$(dirname "$0")/.."
ROOT=$(pwd -P)

for port in "${API_PORT:-8000}" 5173 5174; do
  pids=$(ss -ltnpH "sport = :$port" 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u || true)
  for pid in $pids; do
    case "$(readlink "/proc/$pid/cwd")/" in
      "$ROOT"/*) kill "$pid" 2>/dev/null && echo "Đã dừng cổng $port (tiến trình $pid)" ;;
      *) echo "Bỏ qua cổng $port: tiến trình $pid không thuộc dự án này" ;;
    esac
  done
done

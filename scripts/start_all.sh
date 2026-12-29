#!/usr/bin/env bash
# Bật toàn bộ hệ thống chatbot quy chế EPU chỉ bằng một lệnh: bash scripts/start_all.sh
# PostgreSQL (Docker) -> API :8000 -> chat widget :5173 -> RAG Ops Console :5174
# Cổng 8000 đã có dự án khác dùng thì đổi cổng API: API_PORT=8010 bash scripts/start_all.sh
# Log ghi vào logs/. Dừng bằng: bash scripts/stop_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."

export API_PORT=${API_PORT:-8000}
WIDGET_PORT=5173
CONSOLE_PORT=5174
LOG_DIR=logs
API_URL="http://127.0.0.1:$API_PORT"
export PYTHONPATH=src
# Biến môi trường được Vite ưu tiên hơn file .env của từng giao diện, nên cả hai luôn trỏ đúng API vừa bật
export VITE_API_BASE_URL="$API_URL" ADMIN_API_TARGET="$API_URL"

command -v docker >/dev/null || { echo "Thiếu Docker, cài Docker trước rồi chạy lại."; exit 1; }
command -v uv >/dev/null || { echo "Thiếu uv (https://docs.astral.sh/uv)."; exit 1; }
command -v npm >/dev/null || { echo "Thiếu Node.js/npm."; exit 1; }

port_busy() { [ -n "$(ss -ltnH "sport = :$1")" ]; }

wait_url() { # wait_url <địa chỉ> <số lần thử, mỗi lần cách 2 giây>
  for _ in $(seq "$2"); do
    curl -sf -m 3 -o /dev/null "$1" && return 0
    sleep 2
  done
  return 1
}

# Dừng tiến trình cũ của chính dự án này; cổng do dự án khác giữ thì báo lỗi, không tự dừng
bash scripts/stop_all.sh
for port in "$API_PORT" "$WIDGET_PORT" "$CONSOLE_PORT"; do
  for _ in $(seq 20); do port_busy "$port" || break; sleep 1; done
  if port_busy "$port"; then
    echo "Cổng $port đang được chương trình khác dùng. Hãy dừng chương trình đó rồi chạy lại."
    [ "$port" = "$API_PORT" ] && echo "Hoặc chọn cổng khác cho API: API_PORT=8010 bash scripts/start_all.sh"
    exit 1
  fi
done

echo "1/4 Bật PostgreSQL..."
docker compose up -d db
for _ in $(seq 60); do
  status=$(docker inspect -f '{{.State.Health.Status}}' rag_postgres 2>/dev/null || echo none)
  [ "$status" = healthy ] && break
  sleep 2
done
[ "$status" = healthy ] || { echo "PostgreSQL chưa healthy, xem: docker compose logs db"; exit 1; }

mkdir -p "$LOG_DIR"
echo "2/4 Khởi động API (khoảng 30 giây để nạp bge-m3)..."
setsid nohup uv run --no-sync uvicorn rag.api.main:app --port "$API_PORT" > "$LOG_DIR/api.log" 2>&1 < /dev/null &
wait_url "$API_URL/health" 90 || { echo "API chưa sẵn sàng, xem $LOG_DIR/api.log"; exit 1; }

echo "3/4 Khởi động chat widget và RAG Ops Console..."
[ -d frontend/node_modules ] || npm --prefix frontend ci
[ -d admin-frontend/node_modules ] || npm --prefix admin-frontend ci
setsid nohup npm --prefix frontend run dev -- --port "$WIDGET_PORT" --strictPort > "$LOG_DIR/widget.log" 2>&1 < /dev/null &
setsid nohup npm --prefix admin-frontend run dev -- --port "$CONSOLE_PORT" --strictPort > "$LOG_DIR/console.log" 2>&1 < /dev/null &
wait_url "http://127.0.0.1:$WIDGET_PORT/" 15 || { echo "Chat widget chưa chạy, xem $LOG_DIR/widget.log"; exit 1; }
wait_url "http://127.0.0.1:$CONSOLE_PORT/" 15 || { echo "RAG Ops Console chưa chạy, xem $LOG_DIR/console.log"; exit 1; }

echo "4/4 Hệ thống đã chạy. Mở các link sau trên máy này:"
echo "  Trang demo có widget:   http://localhost:$WIDGET_PORT/demo.html"
echo "  Widget toàn màn hình:   http://localhost:$WIDGET_PORT/"
echo "  RAG Ops Console:        http://localhost:$CONSOLE_PORT"
echo "  Tài liệu API:           $API_URL/docs"
if [ "$API_PORT" = 8000 ]; then
  echo "Dừng hệ thống: bash scripts/stop_all.sh"
else
  echo "Dừng hệ thống: API_PORT=$API_PORT bash scripts/stop_all.sh"
fi

#!/usr/bin/env bash
# Bật toàn bộ hệ thống chatbot quy chế EPU chỉ bằng một lệnh: bash scripts/start_all.sh
# PostgreSQL (Docker) -> API :8000 -> widget :5173 -> giao diện chat :8501 -> trang quản trị :8502
# Log ghi vào logs/. Dừng bằng: bash scripts/stop_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."

API_PORT=8000
WIDGET_PORT=5173
CHAT_PORT=8501
ADMIN_PORT=8502
LOG_DIR=logs
export PYTHONPATH=src

command -v docker >/dev/null || { echo "Thiếu Docker, cài Docker trước rồi chạy lại."; exit 1; }
command -v uv >/dev/null || { echo "Thiếu uv (https://docs.astral.sh/uv)."; exit 1; }
command -v npm >/dev/null || { echo "Thiếu Node.js/npm."; exit 1; }

# Giải phóng cổng nếu còn tiến trình cũ, để không gặp lỗi "address already in use"
for port in "$API_PORT" "$WIDGET_PORT" "$CHAT_PORT" "$ADMIN_PORT"; do
  pids=$(ss -ltnp 2>/dev/null | grep ":$port " | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u || true)
  if [ -n "$pids" ]; then
    echo "Cổng $port đang bị chiếm, dừng tiến trình cũ ($pids)."
    kill $pids 2>/dev/null || true
    sleep 2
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
for _ in $(seq 90); do
  curl -sf -m 3 "http://127.0.0.1:$API_PORT/health" >/dev/null 2>&1 && break
  sleep 2
done
curl -sf -m 3 "http://127.0.0.1:$API_PORT/health" >/dev/null || { echo "API chưa sẵn sàng, xem $LOG_DIR/api.log"; exit 1; }

echo "3/4 Khởi động widget và giao diện Streamlit..."
[ -d frontend/node_modules ] || (cd frontend && npm install)
setsid nohup npm --prefix frontend run dev -- --port "$WIDGET_PORT" --strictPort > "$LOG_DIR/widget.log" 2>&1 < /dev/null &
setsid nohup uv run --no-sync streamlit run ui/chat_app.py --server.address 127.0.0.1 --server.port "$CHAT_PORT" --server.headless true > "$LOG_DIR/chat.log" 2>&1 < /dev/null &
setsid nohup uv run --no-sync streamlit run ui/admin_app.py --server.address 127.0.0.1 --server.port "$ADMIN_PORT" --server.headless true > "$LOG_DIR/admin.log" 2>&1 < /dev/null &
sleep 6

echo "4/4 Hệ thống đã chạy. Mở các link sau trên máy này:"
echo "  Trang demo có widget:   http://localhost:$WIDGET_PORT/demo.html"
echo "  Widget toàn màn hình:   http://localhost:$WIDGET_PORT/?api=http://127.0.0.1:$API_PORT"
echo "  Giao diện chat:         http://localhost:$CHAT_PORT"
echo "  Trang quản trị:         http://localhost:$ADMIN_PORT"
echo "  Tài liệu API:           http://127.0.0.1:$API_PORT/docs"
echo "Dừng hệ thống: bash scripts/stop_all.sh"

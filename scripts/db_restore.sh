#!/usr/bin/env bash
# Khôi phục một bản sao lưu vào DB MỚI. Không bao giờ ghi đè: dừng nếu DB đích đã tồn tại.
# Chạy: bash scripts/db_restore.sh backups/<file>.dump <tên_db_mới>
set -euo pipefail

[ $# -eq 2 ] || { echo "Cách dùng: $0 <file.dump> <tên_db_mới>"; exit 2; }
FILE=$1
TARGET=$2
CONTAINER=${RAG_DB_CONTAINER:-rag_postgres}
[ -f "$FILE" ] || { echo "Không có file $FILE"; exit 1; }
[[ "$TARGET" =~ ^[a-z_][a-z0-9_]*$ ]] || { echo "Tên DB chỉ gồm chữ thường, số và dấu _"; exit 1; }

# createdb tự báo lỗi và dừng nếu DB đã tồn tại
docker exec "$CONTAINER" sh -c 'exec createdb -U "$POSTGRES_USER" "$1"' sh "$TARGET"
docker exec -i "$CONTAINER" sh -c 'exec pg_restore -U "$POSTGRES_USER" -d "$1" --no-owner --single-transaction' \
  sh "$TARGET" < "$FILE"
echo "Đã khôi phục vào '$TARGET'. Kiểm tra: POSTGRES_DB=$TARGET PYTHONPATH=src uv run python -m rag.db_check"

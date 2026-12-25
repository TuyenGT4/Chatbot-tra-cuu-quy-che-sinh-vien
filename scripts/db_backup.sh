#!/usr/bin/env bash
# Sao lưu toàn bộ DB (chunks + vector, documents, phiên chat, admin) ra backups/. Chỉ đọc DB.
# Chạy: bash scripts/db_backup.sh [tên_db]     (mặc định POSTGRES_DB của container)
# Dùng pg_dump TRONG container để phiên bản luôn khớp server. File chứa nội dung chat và băm mật khẩu: không chia sẻ.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077

CONTAINER=${RAG_DB_CONTAINER:-rag_postgres}
DB=${1:-$(docker exec "$CONTAINER" printenv POSTGRES_DB)}
OUT="backups/${DB}_$(date +%Y%m%d_%H%M%S).dump"
mkdir -p backups
trap 'rm -f "$OUT.part"' EXIT

docker exec "$CONTAINER" sh -c 'exec pg_dump -U "$POSTGRES_USER" -Fc "$1"' sh "$DB" > "$OUT.part"
docker exec -i "$CONTAINER" pg_restore --list < "$OUT.part" > /dev/null  # file đọc được mới giữ lại
mv "$OUT.part" "$OUT"
echo "Đã lưu $OUT ($(du -h "$OUT" | cut -f1))"

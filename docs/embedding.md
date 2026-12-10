# Bước embedding: nạp chunks vào PostgreSQL + pgvector

Pipeline: `dataset_processed/chunks.jsonl` → sinh vector `bge-m3` (1024 chiều, cosine) → upsert vào bảng `chunks` theo `chunk_id`.

## 1. Chuẩn bị `.env`
Điền giá trị thật vào `.env` (đã có sẵn khóa mẫu): `POSTGRES_*`, `GEMINI_API_KEY`. Không commit `.env`.

## 2. Chạy PostgreSQL có pgvector (Docker Compose)
```bash
docker compose up -d
```
`docker-compose.yml` dùng image `pgvector/pgvector:pg17`, container `rag_postgres`, đọc `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT` từ `.env`, dữ liệu lưu ở volume `pgdata`. Kiểm tra: `docker compose ps` phải báo `healthy`.

## 3. Tạo schema
```bash
psql "postgresql://$POSTGRES_USER:$POSTGRES_PASSWORD@localhost:5432/$POSTGRES_DB" -f db/schema.sql
```
(Hoặc thêm cờ `--apply-schema` ở bước 4 để tự chạy `db/schema.sql`.)

## 4. Nạp dữ liệu
Lần đầu sẽ tự tải model `bge-m3` từ HuggingFace (~2 GB). Cần `PYTHONPATH=src`:
```bash
PYTHONPATH=src uv run python -m rag.ingest --chunks dataset_processed/chunks.jsonl --apply-schema
```
Lệnh idempotent: chạy lại sẽ upsert theo `chunk_id` (không nhân bản). In ra số chunk đã nạp (hiện tại 531, trong đó 336 chunk `tim_kiem_mac_dinh = true`).

## 5. Tạo index vector
`db/schema.sql` đã tạo HNSW cosine. Nếu muốn build lại sau khi nạp đủ dữ liệu cho nhanh, chạy lại phần `CREATE INDEX ... hnsw`.

## Ghi chú thiết kế
- Giữ nguyên tên trường metadata theo `chunks.jsonl` (RULES.md §2); trường `text` của chunk lưu ở cột `content` (vì `text` là từ khóa SQL).
- Truy vấn mặc định phải lọc `tim_kiem_mac_dinh = TRUE` để bỏ mẫu biểu / văn bản không dành cho SV / điều khoản đã bị sửa đổi; đã có index hỗ trợ.
- Ngưỡng liên quan (`SIMILARITY_THRESHOLD`, mặc định 0.50 từ GĐ3) dùng ở bước truy xuất: nếu không chunk nào đạt ngưỡng thì không gọi LLM (RULES.md §4).
- Chunk gắn `ocr_noisy_table = TRUE` vẫn được nạp nhưng bước sinh câu trả lời phải cảnh báo đối chiếu bản PDF gốc (RULES.md §3).

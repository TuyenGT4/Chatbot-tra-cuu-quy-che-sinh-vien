@RULES.md

## Trạng thái dự án (cập nhật 2026-12-10)
Mục tiêu: đồ án tốt nghiệp, chatbot RAG tra cứu quy chế sinh viên EPU bằng tiếng Việt, backend FastAPI.

Đã xong:
- GĐ0 dataset: `dataset_processed/chunks.jsonl` 531 chunk (có trường `ap_dung`); `verify_dataset.py` 6/6 PASS; pytest 85/85 PASS.
- PostgreSQL + pgvector chạy bằng `docker-compose.yml` (container `rag_postgres`); `db/schema.sql` đã nạp; 531 chunk đã nạp kèm vector bge-m3 1024 chiều. Chi tiết: @docs/embedding.md
- Skill pdf/docx/xlsx/pptx ở `.claude/skills/`.
- Pool kết nối `src/rag/db.py` (get_pool/close_pool/healthcheck, register_vector) — dùng cho FastAPI lifespan.
- Spike Gemini xong (`docs/spike_gemini_results.md`): gemini-2.5-flash trả 404; đề xuất gemini-3.5-flash + thinking_level=minimal (TTFT ~0,9 s), chờ chốt.
- Tiến độ chi tiết: `docs/tien-do-du-an.md`.

Chưa làm (theo thứ tự): chốt model Gemini + cập nhật config; GĐ2 truy xuất hybrid (vector + BM25 + RRF, lọc hiệu lực); GĐ3 sinh câu trả lời + trích dẫn; GĐ4 API FastAPI SSE; GĐ5 admin + UI; GĐ6 đánh giá + đóng gói.

Lệnh chính:
- `docker compose up -d` (đọc `POSTGRES_*` từ `.env`)
- `PYTHONPATH=src uv run python -m rag.ingest --chunks dataset_processed/chunks.jsonl --apply-schema` (nạp schema + embedding, idempotent)
- `uv run python scripts/verify_dataset.py dataset_processed`
- `uv run pytest -q`

Cập nhật mục này sau mỗi mốc hoàn thành.

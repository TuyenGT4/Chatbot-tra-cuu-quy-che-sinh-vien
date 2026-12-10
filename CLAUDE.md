@RULES.md

## Trạng thái dự án (cập nhật 2026-12-10)
Mục tiêu: đồ án tốt nghiệp, chatbot RAG tra cứu quy chế sinh viên EPU bằng tiếng Việt, backend FastAPI.

Đã xong:
- GĐ0 dataset: `dataset_processed/chunks.jsonl` 531 chunk (có trường `ap_dung`); `verify_dataset.py` 6/6 PASS; pytest 147/147 PASS; pytest nằm trong nhóm dependency `dev`.
- PostgreSQL + pgvector chạy bằng `docker-compose.yml` (container `rag_postgres`); `db/schema.sql` đã nạp; 531 chunk đã nạp kèm vector bge-m3 1024 chiều. Chi tiết: @docs/embedding.md
- Skill pdf/docx/xlsx/pptx ở `.claude/skills/`.
- Pool kết nối `src/rag/db.py` (get_pool/close_pool/healthcheck, register_vector) — dùng cho FastAPI lifespan.
- GĐ1 xong. Model LLM ĐÃ CHỐT: `gemini-3.5-flash` + `GEMINI_THINKING_LEVEL=minimal` (TTFT trung vị 0,87 s, tổng 3,34 s; `docs/spike_gemini_results.md`). gemini-2.5-flash đã 404.
- GĐ3 ghi chú: `generation/llm_client.py` chọn provider qua `.env` (`LLM_PROVIDER=gemini|openai_compat`, `LLM_BASE_URL`, `LLM_MODEL`); agentrouter.org (chuẩn OpenAI, chỉ có gpt-6.2-sol/astra) làm dự phòng khi Gemini 429/503.
- GĐ2 code xong: `src/rag/retrieval/` (validity_filter, vector_search, tokenizer, bm25_search, rrf, retriever, cli) + `eval/` (metrics, run_eval, build_review_sheet). Golden set CHÍNH THỨC `eval/golden_set.json` (v1, 58 câu, đã duyệt 58/58) → `docs/eval_retrieval.md`: hybrid Recall@5 0,944, Hit@5 1,000 (dense 0,878, BM25 0,817). `eval/golden_set_v2.json` (50 câu theo đặc tả) chờ duyệt riêng, không tính vào số đo chính thức.
- Tiến độ chi tiết: `docs/tien-do-du-an.md`.

Chưa làm (theo thứ tự): (tùy chọn) duyệt golden_set_v2; GĐ3 (chốt SIMILARITY_THRESHOLD ở đây); sinh câu trả lời + trích dẫn; GĐ4 API FastAPI SSE; GĐ5 admin + UI; GĐ6 đánh giá + đóng gói.

Lệnh chính:
- `docker compose up -d` (đọc `POSTGRES_*` từ `.env`)
- `PYTHONPATH=src uv run python -m rag.ingest --chunks dataset_processed/chunks.jsonl --apply-schema` (nạp schema + embedding, idempotent)
- `uv run python scripts/verify_dataset.py dataset_processed`
- `uv run pytest -q` (độ phủ: `--cov=rag.retrieval --cov=eval`)
- `PYTHONPATH=src uv run python -m rag.retrieval.cli "câu hỏi"` (thử truy xuất)
- `PYTHONPATH=src:. uv run python -m eval.run_eval` (đánh giá → docs/eval_retrieval.md)

Cập nhật mục này sau mỗi mốc hoàn thành.

# Tiến độ dự án — Chatbot RAG tra cứu quy chế sinh viên EPU

Cập nhật: 2026-12-10. (Bản trong repo; bản gốc trong thư mục knowledge của project không truy cập được từ máy dev nên được dựng lại ở đây — cần đối chiếu/đồng bộ với bản knowledge.)

## GĐ0 — Dataset
- [x] OCR + làm sạch + chunk theo cấu trúc pháp lý → `dataset_processed/chunks.jsonl` **531 chunk** (trước đây 485), có trường `ap_dung`
- [x] `scripts/verify_dataset.py` 6/6 PASS
- [x] Bảng/công thức chép tay P2 tích hợp (`manual_tables/`)

## GĐ1 — Hạ tầng DB ✅ (xong 2026-12-10)
- [x] `docker-compose.yml` (pgvector/pgvector:pg17, container `rag_postgres`; đã bỏ mount `db/init.sql` không tồn tại)
- [x] `db/schema.sql` (bảng `chunks`, HNSW cosine, index `tim_kiem_mac_dinh`)
- [x] `src/rag/config.py` (pydantic-settings, đọc `.env`)
- [x] Nạp 531 chunk kèm vector bge-m3 1024 chiều (DB: 531 dòng, 336 dòng `tim_kiem_mac_dinh = true`)
- [x] Pool kết nối `src/rag/db.py` (psycopg_pool + register_vector, `get_pool`/`close_pool`/`healthcheck`, dùng cho FastAPI lifespan) + `tests/test_db.py`
- [x] `scripts/spike_gemini.py` (đo TTFT/tổng thời gian streaming) + `tests/test_spike_gemini.py`
- [x] Chạy spike Gemini (`docs/spike_gemini_results.md`) và **chốt model: `gemini-3.5-flash` + `thinking_level=minimal`** (TTFT trung vị 0,87 s, tổng 3,34 s); `GEMINI_MODEL`/`GEMINI_THINKING_LEVEL` trong `config.py`, `.env.example`

## GĐ2 — Truy xuất hybrid ✅ (xong 2026-12-10, số đo chính thức trên golden set đã duyệt)
- [x] `src/rag/embedder.py` (bge-m3)
- [x] `src/rag/ingest.py` (upsert theo `chunk_id`, idempotent)
- [x] `src/rag/retrieval/validity_filter.py` — pre-filter `tim_kiem_mac_dinh = TRUE`; doc_id/chu_de/ap_dung tùy chọn (mặc định không lọc)
- [x] `vector_search.py` — cosine, quét chính xác trên tập đã lọc (CTE MATERIALIZED), luôn đủ top-20
- [x] `tokenizer.py` + `bm25_search.py` — underthesea, giữ B+/C+/D+ và số hiệu QĐ; chỉ mục trong bộ nhớ, dựng lại được
- [x] `rrf.py` + `retriever.py` — RRF k=60, giữ dense_score gốc, tính bù cosine thật cho chunk chỉ lên từ BM25; metadata luôn có ap_dung; CLI `python -m rag.retrieval.cli`
- [x] `eval/golden_set.json` (v1) — 58 câu (48 trong phạm vi / 12 văn bản + 10 ngoài phạm vi, dev/test), **người dùng đã duyệt 58/58**, chỉnh nhãn 12 câu; phiếu `docs/golden_set_review.md`
- [ ] `eval/golden_set_v2.json` — 50 câu theo đặc tả Bước 2 (4 nhóm, `expected_citations`, bẫy 331–543), `verified=false`, **chờ duyệt riêng**; phiếu `docs/golden_set_v2_review.md`
- [x] Người dùng đối chiếu văn bản gốc, duyệt golden set v1 58/58 (2026-12-10)
- [ ] (Tùy chọn) Bổ sung câu hỏi thật của SV EPU và câu ngoài phạm vi gần chủ đề để chốt ngưỡng chắc hơn
- [x] `eval/metrics.py` + `eval/run_eval.py` → `docs/eval_retrieval.md` (**CHÍNH THỨC** trên v1: Recall@5 hybrid 0,944 > dense 0,878 > BM25 0,817; Hit@5 hybrid 1,000; MRR@5 0,922; nDCG@5 0,898)

## GĐ3 — Sinh câu trả lời + trích dẫn
- [ ] `prompts/system_prompt.md` (ràng buộc RULES.md §3)
- [ ] `threshold.py` — fallback không gọi LLM khi không chunk nào đạt ngưỡng (RULES.md §4); dùng `dense_score` (luôn có, đã tính bù). Ngưỡng sơ bộ 0,55–0,60 (0,45 hiện tại quá thấp), giữ lớp từ chối thứ hai trong prompt
- [ ] Sinh câu trả lời Gemini + `sources`; cảnh báo chunk `ocr_noisy_table`
- [ ] `generation/llm_client.py` — chọn provider qua `.env` (`LLM_PROVIDER=gemini|openai_compat`, `LLM_BASE_URL`, `LLM_MODEL`); dự phòng agentrouter.org (chuẩn OpenAI; nhóm default của tài khoản chỉ có `gpt-6.2-sol`, `gpt-6.2-astra`) khi Gemini bị 429/503

## GĐ4 — API FastAPI
- [ ] Endpoint chat SSE, lifespan dùng `rag.db.get_pool/close_pool`, `/health` dùng `healthcheck()`

## GĐ5 — Admin + UI
- [ ] Quản trị văn bản, giao diện chat

## GĐ6 — Đánh giá + đóng gói
- [ ] Chạy eval trên golden set, báo cáo, đóng gói

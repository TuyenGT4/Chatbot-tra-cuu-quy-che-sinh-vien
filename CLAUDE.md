@RULES.md

## Trạng thái dự án (cập nhật 2026-12-11)
Mục tiêu: đồ án tốt nghiệp, chatbot RAG tra cứu quy chế sinh viên EPU bằng tiếng Việt, backend FastAPI.

Đã xong:
- GĐ0 dataset: `dataset_processed/chunks.jsonl` 531 chunk (có trường `ap_dung`); `verify_dataset.py` 6/6 PASS; pytest 276/276 PASS (sau GĐ3); pytest nằm trong nhóm dependency `dev`.
- PostgreSQL + pgvector chạy bằng `docker-compose.yml` (container `rag_postgres`); schema quản lý bằng migration `db/migrations/` (`rag.migrate`, xem `docs/db_operations.md`); 531 chunk đã nạp kèm vector bge-m3 1024 chiều. Chi tiết: @docs/embedding.md
- Skill pdf/docx/xlsx/pptx ở `.claude/skills/`.
- Pool kết nối `src/rag/db.py` (get_pool/close_pool/healthcheck, register_vector) — dùng cho FastAPI lifespan.
- GĐ1 xong. Model LLM ĐÃ CHỐT: `gemini-3.5-flash` + `GEMINI_THINKING_LEVEL=minimal` (TTFT trung vị 0,87 s, tổng 3,34 s; `docs/eval/spike_gemini_results.md`). gemini-2.5-flash đã 404.
- GĐ3 ghi chú: provider chính luôn là Gemini; dự phòng chọn qua `.env` `LLM_FALLBACK_PROVIDER=gemini|openai_compat|none`; OpenRouter (chuẩn OpenAI, model mặc định openrouter/free) dùng `FALLBACK_API_KEY/BASE_URL/MODEL` (chưa có khóa trong .env).
- GĐ2 code xong: `src/rag/retrieval/` (validity_filter, vector_search, tokenizer, bm25_search, rrf, retriever, cli) + `eval/` (metrics, run_eval, build_review_sheet). Golden set đối chứng độ phủ `eval/golden_set.json` (v1, 58 câu, đã duyệt 58/58) → `docs/eval/eval_retrieval.md`: hybrid Recall@5 0,944, Hit@5 1,000 (dense 0,878, BM25 0,817). Golden set CHÍNH THỨC `eval/golden_set_v2.json` (v2, 50 câu, đã duyệt 50/50, có bẫy QĐ 331/543 và bảng/công thức) → `docs/eval/eval_retrieval_v2.md`: hybrid Recall@5 0,917, Hit@5 1,000.
- GĐ3 code xong: `prompts/system_prompt.md` + `src/rag/generation/` (prompt, threshold, llm_client, citation, pipeline) + CLI `rag.cli`. Từ chối 2 lớp: Lớp 1 `SIMILARITY_THRESHOLD=0.50` trên dense_score cao nhất (không gọi LLM), Lớp 2 câu từ chối trong prompt (`REFUSAL_MESSAGE` ở `prompt.py`). Fallback LLM khi 429/5xx/timeout: `GEMINI_FALLBACK_MODEL` (mặc định gemini-3.6-flash) hoặc `LLM_FALLBACK_PROVIDER=openai_compat` + `FALLBACK_*`. Chạy thử 15 câu: `docs/eval/gd3_trial_results.md` (ngoài phạm vi từ chối 10/10, trong phạm vi 5/5 trích dẫn hợp lệ). Hạn mức Gemini miễn phí: 20 request/ngày/model.
- Tiến độ chi tiết: `docs/tien-do-du-an.md`.

- GĐ4 code xong: schema thêm `documents`/`chat_sessions`/`chat_messages`/`admin_users`; `src/rag/generation/query_rewrite.py` (chỉ từ lượt thứ 2 của phiên); `src/rag/api/` (main/lifespan, chat SSE `meta→delta→sources→done|error`, session, documents, health, rate_limit slowapi). pytest 330/330 PASS. Chạy thật: health/documents/Lớp 1 OK; nhánh trả lời và fallback `openai_compat` CHƯA kiểm trên API thật (Gemini hết hạn mức, `.env` chưa có FALLBACK_*).

- GĐ5 phần 1 xong (nhánh `feat/ui-gd5`): giao diện chat `ui/chat_app.py` + `src/rag/ui/`; GĐ5 phần 2 xong: auth JWT + `/api/admin/*` + `ui/admin_app.py` + CLI `rag.create_admin`; pytest 412/412 PASS (441/441 sau công cụ GĐ6). Admin chưa có tài khoản nào trong DB: tạo bằng `rag.create_admin`.

- GĐ6 XONG (nhánh `feat/gd6-eval`, chưa merge `main`/tag): golden_set_v2 đã duyệt 50/50, Retrieval v2 hybrid R@5 0,917; ngưỡng Lớp 1 chốt 0,50; công cụ `eval/run_e2e_eval.py` (checkpoint, `--resume`, `--strict-primary`); ĐÃ chạy đủ 50/50 bằng gemini-3.5-flash thuần → `docs/eval/eval_e2e_v2.md` (CHÍNH THỨC: trong phạm vi 38/40 trả lời, từ chối nhầm q002 và q010 ở Lớp 2; ngoài phạm vi 9/9 từ chối đúng; trích dẫn hợp lệ 60/60; bẫy 331 lọt 0/9; TTFT p50 1,79 s, p95 14,49 s do nghẽn API/mạng ở 5 câu). Đã có giới hạn 200 tin nhắn/phiên (API 409) và `README.md` (mục 3.3 số liệu đầy đủ); pytest 445/445 PASS.

- RAG Ops Console Phase 1 code xong (2026-12-27, CHƯA commit): `admin-frontend/` (React + Vite, cổng 5174, thay dần `ui/admin_app.py`, bản Streamlit vẫn giữ) + `/api/admin/overview`, `/logs` (bộ lọc, `X-Total-Count`), `/logs/{id}`, `/playground/retrieve` (chỉ truy xuất, không gọi LLM). Migration `0005` đã áp lên DB thật; `chat_messages.retrieval_trace` chỉ có ở lượt hỏi sau khi API chạy code mới.

Chưa làm (theo thứ tự): merge `feat/gd6-eval` vào `main` và gắn tag `v1.0-demo` (người dùng làm); (tùy chọn) xử lý q002/q010 bị Lớp 2 từ chối nhầm (cần đổi prompt, hiện KHÔNG sửa); chạy lại thử GĐ3 qua `/api/chat` khi hạn mức Gemini reset.

Lệnh chính:
- `docker compose up -d` (đọc `POSTGRES_*` từ `.env`)
- `PYTHONPATH=src uv run python -m rag.ingest --chunks dataset_processed/chunks.jsonl --apply-schema` (áp migration + nạp embedding, idempotent)
- `PYTHONPATH=src uv run python -m rag.migrate up|status` (schema) và `PYTHONPATH=src uv run python -m rag.db_check` (smoke sau ingest/restore, chỉ đọc)
- `uv run python scripts/verify_dataset.py dataset_processed`
- `uv run pytest -q` (độ phủ: `--cov=rag.retrieval --cov=eval`)
- `PYTHONPATH=src uv run python -m rag.retrieval.cli "câu hỏi"` (thử truy xuất)
- `PYTHONPATH=src:. uv run python -m eval.run_eval` (đánh giá → docs/eval/eval_retrieval.md)
- `PYTHONPATH=src uv run uvicorn rag.api.main:app --port 8000` (API GĐ4: `/health`, `/api/sessions`, `/api/documents`, `POST /api/chat` SSE; khởi động ~30 s để nạp bge-m3)
- `PYTHONPATH=src uv run streamlit run ui/chat_app.py` (giao diện chat GĐ5, cổng 8501; cần API đang chạy, `API_BASE_URL` mặc định http://127.0.0.1:8000)
- `PYTHONPATH=src uv run python -m rag.create_admin --username admin` (tạo admin, hỏi mật khẩu; `--reset` đặt lại) rồi `PYTHONPATH=src uv run streamlit run ui/admin_app.py --server.port 8502`
- `npm --prefix admin-frontend run dev` (RAG Ops Console, cổng 5174; API không ở cổng 8000 thì đặt `ADMIN_API_TARGET` trong `admin-frontend/.env.local`); `npm --prefix admin-frontend test`, `npm --prefix admin-frontend run build`
- `PYTHONPATH=src uv run python -m rag.cli ["câu hỏi"]` (hỏi đáp GĐ3; bỏ câu hỏi = tương tác; `--json`, `--no-stream`)
- `PYTHONPATH=src:. uv run python -m eval.run_generation_trial [--ids ...] [--merge] [--pause 25]` (chạy thử GĐ3 → docs/eval/gd3_trial_results.md; tốn 1 request Gemini/câu qua Lớp 1)

Cập nhật mục này sau mỗi mốc hoàn thành.

@RULES.md

## Trạng thái dự án (cập nhật 2026-12-28)
Mục tiêu: đồ án tốt nghiệp, chatbot RAG tra cứu quy chế sinh viên EPU bằng tiếng Việt, backend FastAPI.

Đã xong:
- GĐ0 dataset: `dataset_processed/chunks.jsonl` 531 chunk (có trường `ap_dung`); `verify_dataset.py` 6/6 PASS; pytest 276/276 PASS (sau GĐ3); pytest nằm trong nhóm dependency `dev`.
- PostgreSQL + pgvector chạy bằng `docker-compose.yml` (container `rag_postgres`); schema quản lý bằng migration `db/migrations/` (`rag.migrate`, xem `docs/db_operations.md`); 531 chunk đã nạp kèm vector bge-m3 1024 chiều. Chi tiết: @docs/embedding.md
- Skill pdf/docx/xlsx/pptx ở `.claude/skills/`.
- Pool kết nối `src/rag/db.py` (get_pool/close_pool/healthcheck, register_vector) — dùng cho FastAPI lifespan.
- GĐ1 xong. Model LLM ĐÃ CHỐT: `gemini-3.5-flash` + `GEMINI_THINKING_LEVEL=minimal` (TTFT trung vị 0,87 s, tổng 3,34 s; `docs/eval/spike_gemini_results.md`). gemini-2.5-flash đã 404.
- GĐ3 ghi chú: thứ tự gọi LLM khai báo bằng `.env` `LLM_PROVIDER_CHAIN=<loại>:<model>,...` (loại `gemini|openai_compat`); để trống thì Gemini là chính, dự phòng chọn qua `LLM_FALLBACK_PROVIDER=gemini|openai_compat|none`; OpenRouter (chuẩn OpenAI, model mặc định openrouter/free) dùng `FALLBACK_API_KEY/BASE_URL/MODEL` (khóa đặt trong `.env`).
- GĐ2 code xong: `src/rag/retrieval/` (validity_filter, vector_search, tokenizer, bm25_search, rrf, retriever, cli) + `eval/` (metrics, run_eval, build_review_sheet). Golden set đối chứng độ phủ `eval/golden_set.json` (v1, 58 câu, đã duyệt 58/58) → `docs/eval/eval_retrieval.md`: hybrid Recall@5 0,944, Hit@5 1,000 (dense 0,878, BM25 0,817). Golden set CHÍNH THỨC `eval/golden_set_v2.json` (v2, 50 câu, đã duyệt 50/50, có bẫy QĐ 331/543 và bảng/công thức) → `docs/eval/eval_retrieval_v2.md`: hybrid Recall@5 0,917, Hit@5 1,000.
- GĐ3 code xong: `prompts/system_prompt.md` + `src/rag/generation/` (prompt, threshold, llm_client, citation, pipeline) + CLI `rag.cli`. Từ chối 2 lớp: Lớp 1 `SIMILARITY_THRESHOLD=0.50` trên dense_score cao nhất (không gọi LLM), Lớp 2 câu từ chối trong prompt (`REFUSAL_MESSAGE` ở `prompt.py`). Fallback LLM khi 429/5xx/timeout: `GEMINI_FALLBACK_MODEL` (mặc định gemini-3.6-flash) hoặc `LLM_FALLBACK_PROVIDER=openai_compat` + `FALLBACK_*`. Chạy thử 15 câu: `docs/eval/gd3_trial_results.md` (ngoài phạm vi từ chối 10/10, trong phạm vi 5/5 trích dẫn hợp lệ). Hạn mức Gemini miễn phí: 20 request/ngày/model.
- Tiến độ chi tiết: `docs/tien-do-du-an.md`.

- GĐ4 code xong: schema thêm `documents`/`chat_sessions`/`chat_messages`/`admin_users`; `src/rag/generation/query_rewrite.py` (chỉ từ lượt thứ 2 của phiên); `src/rag/api/` (main/lifespan, chat SSE `meta→delta→sources→done|error`, session, documents, health, rate_limit slowapi). pytest 330/330 PASS. Chạy thật: health/documents/Lớp 1 OK; nhánh trả lời và fallback `openai_compat` đã kiểm trên API thật qua OpenRouter; nhánh Gemini kiểm sau đó ở GĐ5 và GĐ6.

- GĐ5 phần 1 xong (nhánh `feat/ui-gd5`): giao diện chat `ui/chat_app.py` + `src/rag/ui/`; GĐ5 phần 2 xong: auth JWT + `/api/admin/*` + `ui/admin_app.py` + CLI `rag.create_admin`; pytest 412/412 PASS (441/441 sau công cụ GĐ6). Admin chưa có tài khoản nào trong DB: tạo bằng `rag.create_admin`.

- GĐ6 XONG (đã merge `main`, tag `v1.0-demo`, 2026-12-15): golden_set_v2 đã duyệt 50/50, Retrieval v2 hybrid R@5 0,917; ngưỡng Lớp 1 chốt 0,50; công cụ `eval/run_e2e_eval.py` (checkpoint, `--resume`, `--strict-primary`); ĐÃ chạy đủ 50/50 bằng gemini-3.5-flash thuần → `docs/eval/eval_e2e_v2.md` (CHÍNH THỨC: trong phạm vi 38/40 trả lời; Lớp 2 từ chối q002 (đúng, thiếu văn bản nguồn) và q010 (nhầm), xem `docs/eval/audit_special_cases_v2.md`; ngoài phạm vi 9/9 từ chối đúng; trích dẫn hợp lệ 60/60; bẫy 331 lọt 0/9; TTFT p50 1,79 s, p95 14,49 s do nghẽn API/mạng ở 5 câu). Đã có giới hạn 200 tin nhắn/phiên (API 409) và `README.md` (số liệu ở mục "Kết quả"); pytest 445/445 PASS.

- RAG Ops Console Phase 1 xong (2026-12-28, đã merge `main` và push `origin/main`): `admin-frontend/` (React + Vite, cổng 5174, thay `ui/admin_app.py`) + `/api/admin/overview`, `/logs` (bộ lọc, `X-Total-Count`), `/logs/{id}`, `/playground/retrieve` (chỉ truy xuất, không gọi LLM). Migration `0005` đã áp lên DB thật; `chat_messages.retrieval_trace` chỉ có ở lượt hỏi sau khi API chạy code mới.

- RAG Ops Console Phase 2 xong (2026-12-28), console đủ 6 màn hình: Tổng quan, Nhật ký & Trace (xuất mẫu golden set cho bộ v3 sau này), Kho văn bản, Chunk Inspector, Retrieval Playground, Vận hành & Kiểm toán. Migration `0006_chunk_governance_and_audit.sql` đã áp lên DB thật. Mã mới trong `src/rag/api/`: `admin_chunks.py` + `chunk_service.py` + `reembed.py` + `repository_chunks.py` (sửa chunk), `admin_governance.py` + `repository_governance.py` (audit, dọn phiên), `audit.py`, `golden_export.py`, `eval_reports.py`. Ràng buộc khi sửa mã:
  - Mọi thao tác ghi qua API quản trị phải ghi `admin_audit_logs` trong cùng giao dịch (`audit.write_transaction`); bảng này chỉ cho thêm dòng.
  - `rag.ingest` bỏ qua chunk có `manual_override` (trừ khi thêm `--force-override`); lựa chọn tìm kiếm của admin nằm ở `manual_search_flag`, không suy ra từ `tim_kiem_mac_dinh` hiện tại vì cờ đó là FALSE khi văn bản đang tắt.
  - Nhúng lại chunk chạy ngoài `ADMIN_LOCK` và ngoài giao dịch DB. Không cho bật tìm kiếm với `mau_bieu` và `bi_sua_doi` (RULES.md §2).

Số test hiện tại xem bảng "Số liệu hiện tại" trong `docs/tien-do-du-an.md`; các con số pytest ở trên là mốc lịch sử.

- RAG Ops Console Phase 3 xong (2026-12-28), console đủ 8 màn hình (thêm Nạp văn bản và Prompt Ops; Vận hành & Kiểm toán thêm Runtime và Tài khoản & Phân quyền). Migration `0007_ingestion_prompts_rbac.sql` đã áp lên DB thật. Mã mới: `src/rag/ingestion/` (parser, làm sạch, đọc file, xem trước; `scripts/chunk.py` và `scripts/text_cleanup.py` gọi lại phần này) và trong `src/rag/api/`: `admin_ingestion.py` + `ingestion_service.py` + `background.py` (job nền), `model_worker.py` (hàng đợi bge-m3), `admin_prompts.py` + `prompt_store.py`, `admin_system.py` (tài khoản, runtime, thử sinh câu trả lời), `chat_gate.py`, `upload_limit.py`. Ràng buộc khi sửa mã:
  - Mỗi tiến trình API chỉ có một bge-m3, mọi lần nhúng đi qua `ModelWorker`; không nhúng đồng bộ trong request nạp văn bản.
  - Sửa parser xong thì `chunks.jsonl` sinh lại phải khớp SHA-256 cũ, trừ khi chủ đích đổi cách cắt (RULES.md §5).
  - Endpoint ghi phải khai báo vai trò tối thiểu; giao diện chỉ khóa nút bằng `GuardedButton`/`useCan`.
  - Chat dùng prompt đang bật trong bảng `prompt_versions`; `rag.cli` và `eval/` đọc file `prompts/*.md`.
  - Thao tác làm đổi dữ liệu tìm kiếm phải tăng `bm25_index_version` trong cùng giao dịch.
  - Không nạp đè 13 văn bản gốc qua console: đường này không ghép `manual_tables/`. Không nạp văn bản `[MOCK]` vào DB thật.

- Dọn dẹp giao diện (2026-12-29): đã gỡ hẳn Streamlit (`ui/`, `src/rag/ui/`; các dòng GĐ5 ở trên là lịch sử). Giao diện chính thức chỉ còn `frontend/` (sinh viên) và `admin-frontend/` (quản trị). Ràng buộc khi sửa mã:
  - `/api/chat` và `GET /api/sessions/{id}` là API công khai: không trả điểm, ngưỡng, câu viết lại, model, độ trễ, chunk Top-K. `refused_threshold`/`refused_llm` gộp thành `refused` qua `schemas.public_status`; DB và `/api/admin/*` giữ giá trị gốc. Danh sách khóa được phép nằm ở `PUBLIC_KEYS` trong `tests/test_api.py`.
  - Lượt bị dừng lưu `status = error` kèm `STOPPED_MESSAGE`, API công khai trả `stopped`.
  - `eval.run_multiturn_eval` đọc số đo từ `chat_messages`, nên `.env` phải trỏ đúng DB mà API đang dùng.

Còn mở: báo cáo, slide, demo bảo vệ và hướng mở rộng dài hạn, xem mục "Còn mở / Lộ trình tiếp theo" trong `docs/tien-do-du-an.md`. q010 bị Lớp 2 từ chối nhầm: hiện KHÔNG sửa prompt.

Lệnh chính:
- `docker compose up -d` (đọc `POSTGRES_*` từ `.env`)
- `PYTHONPATH=src uv run python -m rag.ingest --chunks dataset_processed/chunks.jsonl --apply-schema` (áp migration + nạp embedding, idempotent)
- `PYTHONPATH=src uv run python -m rag.migrate up|status` (schema) và `PYTHONPATH=src uv run python -m rag.db_check` (smoke sau ingest/restore, chỉ đọc)
- `uv run python scripts/verify_dataset.py dataset_processed`
- `uv run pytest -q` (độ phủ: `--cov=rag.retrieval --cov=eval`)
- `PYTHONPATH=src uv run python -m rag.retrieval.cli "câu hỏi"` (thử truy xuất)
- `PYTHONPATH=src:. uv run python -m eval.run_eval` (đánh giá → docs/eval/eval_retrieval.md)
- `PYTHONPATH=src uv run uvicorn rag.api.main:app --port 8000` (API GĐ4: `/health`, `/api/sessions`, `/api/documents`, `POST /api/chat` SSE; khởi động ~30 s để nạp bge-m3)
- `npm --prefix frontend run dev` (chat widget cho sinh viên, trang demo http://localhost:5173/demo.html; API không ở cổng 8000 thì đặt `VITE_API_BASE_URL` trong `frontend/.env`); `npm --prefix frontend test`, `npm --prefix frontend run build`
- `API_PORT=8010 bash scripts/start_all.sh` (bật DB, API, widget và console; bỏ `API_PORT` thì API ở cổng 8000), dừng bằng `API_PORT=8010 bash scripts/stop_all.sh`
- `PYTHONPATH=src uv run python -m rag.create_admin --username admin` (tạo admin, hỏi mật khẩu; mặc định `super_admin`, đổi bằng `--role`; `--reset` đặt lại)
- `npm --prefix admin-frontend run dev` (RAG Ops Console, cổng 5174; API không ở cổng 8000 thì đặt `ADMIN_API_TARGET` trong `admin-frontend/.env.local`); `npm --prefix admin-frontend test`, `npm --prefix admin-frontend run build`
- `PYTHONPATH=src uv run python -m rag.cli ["câu hỏi"]` (hỏi đáp GĐ3; bỏ câu hỏi = tương tác; `--json`, `--no-stream`)
- `PYTHONPATH=src:. uv run python -m eval.run_generation_trial [--ids ...] [--merge] [--pause 25]` (chạy thử GĐ3 → docs/eval/gd3_trial_results.md; tốn 1 request Gemini/câu qua Lớp 1)

Cập nhật mục này theo quy ước bên dưới.

## Quy ước cập nhật tài liệu (Single Source of Truth)
Áp dụng từ Phase 2. Mỗi thông tin chỉ có một file gốc; file khác dẫn link tới đó, không chép lại số liệu.

| File | Vai trò | Khi nào cập nhật |
|---|---|---|
| `README.md` | Mặt tiền repo | Xong mốc tính năng lớn, đổi lệnh chạy chính, đổi kiến trúc hoặc CI |
| `CLAUDE.md` | Ngữ cảnh kỹ thuật cho dev/agent | Thêm module hoặc thư mục lớn, đổi quy ước test/lint |
| `RULES.md` | Quy tắc bắt buộc về dữ liệu, trích dẫn, chống bịa | Chỉ khi người dùng đổi quy tắc |
| `docs/tien-do-du-an.md` | Mốc hoàn thành, tổng số test, lộ trình | Chỉ khi chốt xong cả một Phase lớn |
| `docs/development.md` | Chạy dev local: cổng, proxy, biến môi trường, lệnh test, chi tiết CI | Đổi bất kỳ mục nào trong số đó |
| `docs/db_operations.md` | Migration, bảng/index, sao lưu và khôi phục | **Bắt buộc** khi thêm `db/migrations/000x_*.sql`, đổi bảng/index hoặc quy trình backup/restore |
| `docs/README.md` | Mục lục của `docs/` | Thêm, xóa, đổi tên hoặc đổi vai trò một file trong `docs/` |
| `docs/eval/*.md` | Số đo, phân tích và phiếu chấm chính thức | Chạy lại đánh giá bằng công cụ trong `eval/` hoặc chấm lại; không sửa tay số do công cụ sinh |
| `dataset_processed/README.md` | Danh sách văn bản, metadata, quy tắc cắt chunk | Đổi văn bản, trường metadata hoặc cách cắt chunk |
| `docs/PROJECT_CONTEXT.md` | Ảnh chụp bối cảnh để gửi ra ngoài, không đưa vào Git | Chỉ khi người dùng yêu cầu; không dùng làm nguồn số liệu |

Tra cứu nhanh:
- Thêm migration → `docs/db_operations.md`. Đổi cổng, proxy, env, lệnh test hoặc số test DB khóa trong CI → `docs/development.md`.
- Sửa lỗi hoặc thêm tính năng nhỏ giữa Phase → không sửa `README.md` và `docs/tien-do-du-an.md`; lịch sử chi tiết đã có trong `git log`.
- Chốt xong một Phase → cập nhật `docs/tien-do-du-an.md` trước (chạy lại test để lấy số), rồi `README.md` và `CLAUDE.md` nếu có thay đổi thuộc vai trò của chúng.
- Số liệu ở hai file lệch nhau → tin file gốc trong bảng, đối chiếu với mã, DB hoặc kết quả test, rồi sửa file chép sai.

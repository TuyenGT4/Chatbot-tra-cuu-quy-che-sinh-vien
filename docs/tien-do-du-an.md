# Tiến độ dự án — Chatbot RAG tra cứu quy chế sinh viên EPU

Cập nhật: 2026-12-28. (Bản trong repo; bản gốc trong thư mục knowledge của project không truy cập được từ máy dev nên được dựng lại ở đây — cần đối chiếu/đồng bộ với bản knowledge.)

## GĐ0 — Dataset
- [x] OCR + làm sạch + chunk theo cấu trúc pháp lý → `dataset_processed/chunks.jsonl` **531 chunk** (trước đây 485), có trường `ap_dung`
- [x] `scripts/verify_dataset.py` 6/6 PASS
- [x] Bảng/công thức chép tay P2 tích hợp (`manual_tables/`)

## GĐ1 — Hạ tầng DB ✅ (xong 2026-12-10)
- [x] `docker-compose.yml` (pgvector/pgvector:pg17, container `rag_postgres`; đã bỏ mount `db/init.sql` không tồn tại)
- [x] Schema ban đầu (bảng `chunks`, HNSW cosine, index `tim_kiem_mac_dinh`), nay nằm ở `db/migrations/0001_baseline.sql`
- [x] `src/rag/config.py` (pydantic-settings, đọc `.env`)
- [x] Nạp 531 chunk kèm vector bge-m3 1024 chiều (DB: 531 dòng, 336 dòng `tim_kiem_mac_dinh = true`)
- [x] Pool kết nối `src/rag/db.py` (psycopg_pool + register_vector, `get_pool`/`close_pool`/`healthcheck`, dùng cho FastAPI lifespan) + `tests/test_db.py`
- [x] `scripts/spike_gemini.py` (đo TTFT/tổng thời gian streaming) + `tests/test_spike_gemini.py`
- [x] Chạy spike Gemini (`docs/eval/spike_gemini_results.md`) và **chốt model: `gemini-3.5-flash` + `thinking_level=minimal`** (TTFT trung vị 0,87 s, tổng 3,34 s); `GEMINI_MODEL`/`GEMINI_THINKING_LEVEL` trong `config.py`, `.env.example`

## GĐ2 — Truy xuất hybrid ✅ (xong 2026-12-10, số đo trên golden set v1 đã duyệt, nay là bộ đối chứng độ phủ)
- [x] `src/rag/embedder.py` (bge-m3)
- [x] `src/rag/ingest.py` (upsert theo `chunk_id`, idempotent)
- [x] `src/rag/retrieval/validity_filter.py` — pre-filter `tim_kiem_mac_dinh = TRUE`; doc_id/chu_de/ap_dung tùy chọn (mặc định không lọc)
- [x] `vector_search.py` — cosine, quét chính xác trên tập đã lọc (CTE MATERIALIZED), luôn đủ top-20
- [x] `tokenizer.py` + `bm25_search.py` — underthesea, giữ B+/C+/D+ và số hiệu QĐ; chỉ mục trong bộ nhớ, dựng lại được
- [x] `rrf.py` + `retriever.py` — RRF k=60, giữ dense_score gốc, tính bù cosine thật cho chunk chỉ lên từ BM25; metadata luôn có ap_dung; CLI `python -m rag.retrieval.cli`
- [x] `eval/golden_set.json` (v1, **đối chứng độ phủ**) — 58 câu (48 trong phạm vi / 12 văn bản + 10 ngoài phạm vi, dev/test), **người dùng đã duyệt 58/58**, chỉnh nhãn 12 câu; phiếu `docs/eval/golden_set_review.md`
- [x] `eval/golden_set_v2.json` (v2, **bộ chính thức**) — 50 câu theo đặc tả Bước 2 (4 nhóm, `expected_citations`, bẫy 331–543), `verified=true`, **người dùng đã duyệt 50/50** (2026-12-11); phiếu `docs/eval/golden_set_v2_review.md`
- [x] Người dùng đối chiếu văn bản gốc, duyệt golden set v1 58/58 (2026-12-10)
- [ ] (Tùy chọn) Bổ sung câu hỏi thật của SV EPU và câu ngoài phạm vi gần chủ đề để chốt ngưỡng chắc hơn
- [x] `eval/metrics.py` + `eval/run_eval.py` → `docs/eval/eval_retrieval.md` (đối chứng trên v1: Recall@5 hybrid 0,944 > dense 0,878 > BM25 0,817; Hit@5 hybrid 1,000; MRR@5 0,922; nDCG@5 0,898)

## GĐ3 — Sinh câu trả lời + trích dẫn ✅ (code xong 2026-12-10; còn chạy lại trọn bằng gemini-3.5-flash khi hạn mức reset)
- [x] `prompts/system_prompt.md` (ràng buộc RULES.md §3; placeholder `{{REFUSAL_MESSAGE}}`) + `src/rag/generation/prompt.py` (đóng gói top-k kèm citation, doc_title, so_hieu, ap_dung, hiệu lực, trang, cờ nhiễu OCR)
- [x] `generation/threshold.py` — Lớp chặn 1: `dense_score` cao nhất < `SIMILARITY_THRESHOLD` (mặc định **0,50**, < min 0,535 của câu trong phạm vi) thì không gọi LLM (RULES.md §4); Lớp 2 là câu từ chối thống nhất trong system prompt
- [x] `generation/llm_client.py` — Gemini `gemini-3.5-flash` + thinking `minimal`, streaming và non-streaming, timeout `LLM_TIMEOUT_S=20`, SDK không tự retry; fallback khi 429/500/502/503/504/timeout sang `GEMINI_FALLBACK_MODEL` (mặc định `gemini-3.6-flash`) hoặc endpoint chuẩn OpenAI (`LLM_FALLBACK_PROVIDER=openai_compat`, `FALLBACK_API_KEY/BASE_URL/MODEL`; lúc xong GĐ3 mới test bằng mock, đã kiểm thật qua OpenRouter ở GĐ4)
- [x] `generation/citation.py` — tách `[..]`, khớp số hiệu + Điều/mục + giao Khoản với chunk trong ngữ cảnh; trả `sources` (chunk_id, citation, page, ap_dung, trích đoạn, toàn văn) và cờ trích dẫn ngoài ngữ cảnh; `is_refusal` nhận diện Lớp 2
- [x] `generation/pipeline.py` (`RAGPipeline.answer` / `.stream` sự kiện meta→delta→done cho SSE GĐ4) + cảnh báo `ocr_noisy_table`
- [x] CLI `PYTHONPATH=src uv run python -m rag.cli` (tương tác hoặc 1 câu; `--json`, `--no-stream`, `--threshold`)
- [x] Unit test `tests/test_generation_*.py` (129 test; GĐ3 phủ ~97%; câu trả lời không có trích dẫn hợp lệ trả trạng thái `unverified`); toàn bộ 276/276 PASS
- [x] Chạy thử thật `eval/run_generation_trial.py` → `docs/eval/gd3_trial_results.md`: ngoài phạm vi từ chối **10/10** (Lớp 1: 4, Lớp 2: 6), trong phạm vi **5/5** trả lời có trích dẫn hợp lệ (6/6) và đúng chunk kỳ vọng, số liệu khớp nguồn
- [ ] Chạy lại 15 câu chỉ bằng `gemini-3.5-flash` khi hạn mức miễn phí reset (20 request/ngày/model; lần này 8 câu phải chạy bằng `gemini-3.5-flash-lite`)

## GĐ4 — API FastAPI
- [x] Schema (nay ở `db/migrations/`) thêm `documents` (nạp lại từ `chunks`, 13 văn bản, 12 còn áp dụng), `chat_sessions`, `chat_messages` (nguồn, cảnh báo, điểm, provider, độ trễ dạng JSONB), `admin_users`; toàn bộ `CREATE TABLE IF NOT EXISTS`, đã áp dụng 2 lần, `chunks` vẫn 531
- [x] `generation/query_rewrite.py` + `prompts/query_rewrite.md`: chỉ chạy khi phiên đã có ≥ 1 lượt hỏi đáp (lượt đầu bỏ qua hoàn toàn, không tốn LLM); dùng tối đa `REWRITE_HISTORY_TURNS` (mặc định 3) lượt gần nhất; lỗi LLM hoặc đầu ra bất thường thì giữ nguyên câu gốc. Câu đã viết lại dùng cho `retrieve()` và Lớp 1; lịch sử lưu câu gốc của người dùng
- [x] `src/rag/api/`: `main.py` (`create_app`, lifespan nạp pool + bge-m3 + chỉ mục BM25 một lần, đóng pool khi tắt), `chat.py` (`POST /api/chat`, SSE `meta → delta → sources → done`, hoặc `error`), `session.py` (`POST /api/sessions`, `GET /api/sessions/{id}`), `documents.py` (`GET /api/documents`), `health.py` (`GET /health`, 503 khi DB lỗi), `rate_limit.py` (slowapi: `RATE_LIMIT_CHAT` mặc định 10/phút, `RATE_LIMIT_DEFAULT` 60/phút, `/health` miễn), `services.py`, `repository.py`, `schemas.py`
- [x] Endpoint và generator đồng bộ nên chạy trên threadpool (psycopg_pool đồng bộ không chặn event loop); nhúng bge-m3 tuần tự hóa bằng khóa
- [x] Test: `tests/test_query_rewrite.py`, `tests/test_api.py` (TestClient + dịch vụ giả: health, sessions, documents, SSE trả lời có nguồn, Lớp 1, Lớp 2, lỗi LLM, lỗi nội bộ, viết lại câu hỏi, 404/422/429), `tests/test_api_db.py` (6 test trên PostgreSQL thật, marker `db`); toàn bộ 330/330 PASS, `rag.api` + `rag.generation` phủ 97%; đã review và sửa: không lưu/trả chi tiết lỗi nhà cung cấp LLM, lưu vết khi client ngắt kết nối, từ chối NUL ở đầu vào, lưu câu trả lời trước khi phát `sources`, câu viết lại không được thêm số mới
- [x] Chạy thật `uvicorn rag.api.main:app`: khởi động ~27 s (nạp bge-m3 + BM25 336 chunk), `/health` ok, `/api/documents` 12 văn bản, câu ngoài phạm vi qua Lớp 1 trong ~0,35 s không gọi LLM và đã lưu vào DB
- [x] Kiểm thật qua OpenRouter (fallback `openai_compat`, `FALLBACK_*`; Gemini vẫn 429 hết hạn mức nên mọi câu đi qua dự phòng): `rag.cli` câu B+ → 3,5 `[1835/QĐ-ĐHĐL - Điều 20, Khoản 2-5]`, khớp bảng gốc. `POST /api/chat` 2 lượt cùng phiên: lượt 1 `meta → delta×12 → sources → done` (7,6 s), lượt 2 "Thế còn điểm C+ thì sao?" trả C+ = 2,5 kèm 2 trích dẫn hợp lệ; `chat_messages` có đủ 4 bản ghi (user/assistant, status answered, nguồn 2 và 3)
- Lưu ý `openrouter/free`: không ổn định, bước viết lại 4/5 lần ra câu độc lập đúng ("Điểm chữ C+ quy đổi sang thang điểm 4 là bao nhiêu?"), độ trễ 3–45 s, có lần trả nguyên câu gốc (hệ thống vẫn an toàn vì giữ câu gốc). Chưa kiểm nhánh trả lời bằng chính Gemini (chờ reset hạn mức)
- [x] Tồn đọng từ review, đã xử lý sau: giới hạn 200 tin nhắn mỗi phiên (GĐ6), dọn phiên cũ bằng tay (Console Phase 2), timeout khi nhúng câu hỏi và giới hạn số chat đồng thời (Console Phase 3). Còn lại: limiter theo IP cần `--proxy-headers` khi chạy sau reverse proxy
- Lưu ý vận hành: bộ đếm rate limit nằm trong RAM của một tiến trình; nhiều worker cần Redis (đã hỗ trợ `REDIS_URL` từ Console Phase 3). Chạy: `PYTHONPATH=src uv run uvicorn rag.api.main:app --host 0.0.0.0 --port 8000`

## GĐ5 — Admin + UI
> Hai giao diện Streamlit trong mục này đã được gỡ khỏi repo ngày 2026-12-29, thay bằng `frontend/` và `admin-frontend/`. Nội dung dưới đây giữ lại làm lịch sử.

- [x] Giao diện chat sinh viên `ui/chat_app.py` (Streamlit, gọi `POST /api/chat` SSE): stream từng mẩu, hộp nguồn trích dẫn, cảnh báo OCR/chưa xác minh, thông báo từ chối Lớp 1/Lớp 2, giữ phiên qua `?s=<uuid>`, danh sách văn bản ở thanh bên. Lõi tách ở `src/rag/ui/` (api_client, turn). Test: `tests/test_ui_client.py` (19), `tests/test_ui_app.py` (8, AppTest). Đã chạy thật với API + Gemini: câu trong phạm vi có trích dẫn, câu ngoài phạm vi bị từ chối.
- [x] Giao diện chat bổ sung: `API_BASE_URL`, danh sách phiên gần đây (theo tab trình duyệt, vì API không liệt kê phiên của người khác), 4 câu gợi ý mẫu, hiện `ap_dung` trong nguồn.
- [x] Quản trị: `api/auth.py` (đăng nhập argon2 → JWT HS256 có exp/iss/aud, giới hạn 5 lần/phút), `api/admin.py` (`/api/admin/documents`, `PATCH /documents/{doc_id}`, `/reindex`, `/logs`), `ui/admin_app.py`, CLI `python -m rag.create_admin` (không hardcode mật khẩu). Cờ `tim_kiem_mac_dinh` = cờ gốc trong chunks.jsonl VÀ văn bản đang bật, nên bật lại không làm lộ chunk vốn bị loại. Re-index không tính lại embedding. Đã thử trên DB thật: tắt 1 văn bản BM25 336→307, bật lại 336. Test: `tests/test_admin.py` (33), `tests/test_admin_ui.py` (12).

## GĐ6 — Đánh giá + đóng gói ✅ (2026-12-15; đã merge `main`, tag `v1.0-demo`)
- [x] Chạy eval toàn trình trên golden set v2 đủ 50/50, báo cáo `docs/eval/eval_e2e_v2.md`, đóng gói `README.md`
- [x] Merge `feat/gd6-eval` vào `main`, tag `v1.0-demo` (2026-12-15)

## Review GĐ5 (trước khi merge)
Sửa kèm test: (1) HIGH — `finalize` luôn bỏ chunk có `tim_kiem_mac_dinh = FALSE` trong DB, vì BM25 trong RAM có thể còn cũ sau khi admin tắt văn bản hoặc khi dựng lại lỗi; (2) chỉ mục BM25 rỗng hợp lệ (tắt hết văn bản không còn lỗi `ValueError`); (3) bật/tắt văn bản chỉ truy vấn `existing_chunk_ids` một lần và hoàn lại `is_active` nếu đồng bộ lỗi; (4) trang admin dùng nút thay `st.toggle` (tránh gọi lại PATCH ở mỗi rerun sau lỗi); (5) CLI báo gọn khi tạo trùng tài khoản. Giới hạn đã biết: khóa `ADMIN_LOCK` và bộ đếm rate limit chỉ trong một tiến trình (cần Redis/khóa DB nếu chạy nhiều worker, để GĐ6).

## GĐ6 — chuẩn bị: golden set v2 chính thức
- `eval/golden_set_v2.json` đã duyệt 50/50 (`verified=true`, 2026-12-11); nhãn sửa theo phiếu duyệt (q010, q012, q018, q019, q031). q027 giữ nhãn `pl-phulucii-p3` vì mục "II. Giảm 70%" và dòng 6 (DTTS không phải rất ít người) nằm trọn trong p3, p4 bắt đầu từ mục III.
- q040 đặt `known_gap=true`: đáp án nằm ngoài tìm kiếm mặc định (`tim_kiem_mac_dinh=false`), tách khỏi số đo Retrieval, vẫn dùng cho đánh giá toàn trình.
- Số đo Retrieval v2 (40 câu trong phạm vi, không tính q040): hybrid Recall@5 0,917, Hit@5 1,000, MRR@5 0,896; dense 0,824/0,900; BM25 0,720/0,900. Chi tiết `docs/eval/eval_retrieval_v2.md`. Đây là số đo CHÍNH THỨC; v1 (`docs/eval/eval_retrieval.md`) giữ làm đối chứng độ phủ.

## GĐ6 — đánh giá toàn trình (XONG 50/50, 2026-12-15)
- Ngưỡng Lớp 1 chốt `SIMILARITY_THRESHOLD = 0.50` (người dùng duyệt 2026-12-11).
- `eval/run_e2e_eval.py` + `eval/e2e_metrics.py`: chạy golden v2 qua `RAGPipeline` (warm-up bge-m3/BM25, đo TTFT bằng streaming); checkpoint JSONL `eval/results_e2e_v2.jsonl` ghi và fsync sau MỖI câu; `--resume` chạy tiếp, `--fresh` làm lại, `--split test|dev|all`, `--limit N`, `--report-only`; `--strict-primary` chỉ gọi `gemini-3.5-flash`, gặp 429 thì dừng gọn (thoát mã 3), không ghi câu đang chạy, không trộn `openrouter/free`. Báo cáo `docs/eval/eval_e2e_v2.md` đủ 6 nhóm: (1) trả lời/từ chối nhầm theo nhóm, (2) từ chối đúng ngoài phạm vi tách Lớp 1/Lớp 2, (3) trích dẫn hợp lệ + khớp chunk/chuỗi kỳ vọng + đối chiếu số liệu, (4) rò rỉ bẫy QĐ 331 và q040 riêng, (5) độ trễ p50/p95 chỉ model chính, (6) độ nhạy ngưỡng 0,50/0,55/0,57 ngoại tuyến. Test: `tests/test_e2e_eval.py` (26).
- Lô 1 (`--split test --strict-primary`, 2026-12-11): lần thử đầu 14:57 +07 bị Gemini 429 ngay câu đầu (dừng gọn, 0 bản ghi); lần chạy lại sau đó hạn mức đã mở và xong 15/15 câu bằng `gemini-3.5-flash` thuần. Kết quả SƠ BỘ (`docs/eval/eval_e2e_v2.md`): trong phạm vi 10/11 trả lời với trích dẫn hợp lệ (q002 bị Lớp 2 từ chối dù chunk kỳ vọng ở hạng 1; rà lại sau đó là từ chối đúng); ngoài phạm vi 3/3 từ chối đúng (Lớp 1: 1, Lớp 2: 2); 16/16 trích dẫn hợp lệ, 10/10 câu trúng chunk kỳ vọng; bẫy QĐ 331 lọt 0/3; TTFT p50 1,65 s, p95 6,00 s; tổng p50 3,45 s, p95 7,41 s. q040 trả "HK2 năm học 2025-2026" nhờ `ap_dung` (cần người đọc xác nhận). Heuristic số liệu ban đầu báo thừa 7/10 câu vì số năm nằm ở dòng `Áp dụng:` mà prompt đưa cho LLM; đã sửa để đối chiếu cả metadata (0/10 sau sửa). Tập dev 35 câu đã chạy tiếp bằng `--resume`.
- Sửa kèm: `tests/test_api.py::test_llm_error_details_not_exposed_via_session_history` từng hỏng ngẫu nhiên vì UUID phiên có thể chứa "429"; nay kiểm "HTTP 429".
- Giới hạn đã chốt cho quy mô đồ án: thêm giới hạn 200 tin nhắn mỗi phiên (`count_messages`, `/api/chat` trả 409 khi đầy; test fake + PostgreSQL thật). Không làm (ghi ở README mục 6): timeout cho khóa nhúng bge-m3, giới hạn số chat đồng thời, TTL dọn phiên, Redis cho rate limit/khóa admin khi nhiều worker.
- `README.md` đã viết (bài toán, kiến trúc, số liệu thực nghiệm, cài đặt, demo 4 bước, giới hạn). Mục 3.3 đã cập nhật số chính thức 50/50.

## GĐ6 — kết quả đánh giá toàn trình ĐẦY ĐỦ (2026-12-15)
- Đã chạy đủ 50/50 (`eval/results_e2e_v2.jsonl`, `docs/eval/eval_e2e_v2.md`) bằng `gemini-3.5-flash` thuần, ngưỡng Lớp 1 = 0,50. Không tính q040 (known_gap): trong phạm vi 38/40 trả lời (Lớp 2 từ chối q002 và q010, trong đó chỉ q010 là từ chối nhầm; 0 câu bị Lớp 1), ngoài phạm vi 9/9 từ chối đúng (Lớp 1: 2, Lớp 2: 7), trích dẫn hợp lệ 60/60, trúng chunk kỳ vọng 38/38 câu (khớp đúng chuỗi 37/38, lệch ở q013), bẫy QĐ 331 lọt 0/9. Độ trễ: truy xuất p50 0,38 s; TTFT p50 1,79 s / p95 14,49 s; tổng p50 3,81 s / p95 15,56 s.
- Kiểm tra chi tiết (chỉ đọc kết quả, không gọi lại LLM): q039 cờ số `1.2` là báo thừa (nguồn viết liền `1.2,1.5`, bộ tách số coi là một số; câu trả lời đúng nguồn nhưng thiếu mục 5.4.2 vì chunk `pl-phuluc1-p7`, `pl-phuluc2-p10` không vào top-5); q010 chunk `71…#vb-cIIm1` không vào top-5 và LLM vẫn từ chối dù chunk thay thế `1314…#vb-d34-p1` ở hạng 1; q013 là câu lệch chuỗi trích dẫn (LLM trích "Khoản 3, 1, 4, 7, 2" thay vì nhãn "Khoản 1-3", "Khoản 4-7"); q040 trả đúng "HK2 2025-2026" nhờ `ap_dung`.
- Đuôi p95 độ trễ: 5 câu TTFT 11-20 s (q048; q036, q041, q042, q044) trong khi truy xuất vẫn 0,3-0,4 s, nên nghẽn ở phía gọi API/mạng.
- Rà lại 2026-12-18 (`docs/eval/audit_special_cases_v2.md`): q002 là từ chối **đúng** (kho chỉ có câu dẫn chiếu, thiếu văn bản nguồn); chỉ q010 là từ chối nhầm, chưa xử lý (cần cải thiện truy xuất hoặc đổi prompt). Số chính thức 38/40 giữ nguyên.

## Sau GĐ6 — Hoàn thiện và RAG Ops Console Phase 1, 2, 3 ✅ (2026-12-28)
- [x] **Đóng gói (2026-12-17 → 12-18):** dọn artifact sinh tự động khỏi Git, test tự dựng `chunks.jsonl` khi thiếu, Ruff, Docker nhiều giai đoạn, GitHub Actions CI
- [x] **Thực nghiệm và rà soát (commit 2026-12-22):**
  - Cắt chunk (`docs/eval/exp_chunking.md`): giữ cấu hình hiện tại (C2), không lọt điều khoản 331 cũ (0/9, so với 6/9 khi cắt theo cửa sổ token)
  - Ca đặc biệt (`docs/eval/audit_special_cases_v2.md`) và chấm tay Faithfulness đủ 38/38 câu (`docs/eval/faithfulness_review_v2.md`): 34 đúng hoàn toàn, 3 thiếu ý, 1 sai lệch nhẹ
  - Đa lượt qua API (`docs/eval/eval_multiturn_api.md`): có công cụ và kết quả **sơ bộ 3/10 lượt**, phần còn lại chờ hạn mức Gemini
- [x] **React Chat Widget (2026-12-22):** `frontend/`, nhúng bằng `embed.js`, là giao diện chính cho sinh viên
- [x] **Gia cố PostgreSQL (2026-12-25):** migration có phiên bản `db/migrations/` (`0001`–`0004`; `0005` thêm cùng Console), ràng buộc toàn vẹn, sao lưu và khôi phục (`docs/db_operations.md`)
- [x] **Tài liệu (2026-12-26):** gom báo cáo vào `docs/eval/`, viết lại `README.md`, tách `docs/development.md`
- [x] **RAG Ops Console Phase 1 (2026-12-28):** `admin-frontend/` (tổng quan KPI, nhật ký và trace, kho văn bản kèm đồng bộ BM25, playground chỉ truy xuất), API ops `/api/admin/*`, cột `chat_messages.retrieval_trace` (migration `0005`), job CI riêng. Đã merge `main` và push `origin/main`; chưa kiểm kết quả CI của lần push này
- [x] **RAG Ops Console Phase 2 (2026-12-28):** quản trị chunk, kiểm toán và Data Flywheel; console có đủ 6 màn hình
  - **Chunk Inspector:** duyệt và lọc 531 chunk; sửa nội dung, bảng Markdown và metadata, có xem trước và Diff; phải xác nhận đã đối chiếu bản gốc mới lưu được nội dung. Sửa nội dung chỉ nhúng lại đúng chunk đó bằng bge-m3 (có hạn chờ, quá hạn trả 504 và giữ dữ liệu cũ) rồi đồng bộ BM25
  - **Chống ghi đè:** `rag.ingest` bỏ qua chunk có `manual_override`; lựa chọn tìm kiếm của admin nằm ở `manual_search_flag` nên không mất khi bật, tắt văn bản hay Reindex. API chặn bật tìm kiếm cho `mau_bieu` và chunk `bi_sua_doi`
  - **Nhật ký & Trace:** xuất mẫu câu hỏi theo schema golden set, `verified = false`, để người dùng duyệt rồi tự thêm vào bộ v3 sau này (chưa có bộ v3)
  - **Vận hành & Kiểm toán:** Audit Log chỉ cho thêm dòng (trigger chặn sửa, xóa), ghi cùng giao dịch với thay đổi; dọn phiên chat cũ bằng tay, bắt buộc chạy thử trước; xem 5 báo cáo Eval
  - Migration `0006_chunk_governance_and_audit.sql` đã áp lên DB thật sau khi sao lưu; 531 chunk và vector giữ nguyên
  - Kiểm thử trên Chrome thật với database tạm: các luồng trên đạt; phát hiện và sửa lỗi bảng Markdown rộng bẻ đôi số
- [x] **RAG Ops Console Phase 3 (2026-12-28):** nạp văn bản có kiểm soát, Prompt Ops, phân quyền và gia cố vận hành; console có đủ 8 màn hình
  - **Nạp văn bản:** bốn bước (thông tin và file → xem trước chunk → khác biệt → theo dõi job). Bản xem trước không ghi DB; job chạy nền, tải lại trang vẫn theo dõi tiếp được, lỗi hoặc hủy thì không chunk nào bị đổi. Văn bản mới ở trạng thái tắt. Chunk đã sửa tay được giữ, trừ khi quản trị viên chọn ghi đè
  - **Một bản bge-m3:** chat, sửa chunk và job nạp dùng chung một model qua hàng đợi ưu tiên. Đo bằng model thật trên DB tạm: nạp 40 chunk mất 82 s, hoặc 116 s khi có câu hỏi xen kẽ; truy xuất p50 là 1,0 s lúc rảnh và 2,4 s khi đang nạp
  - **Parser dùng chung:** `scripts/chunk.py` và `scripts/text_cleanup.py` chuyển phần lõi sang `src/rag/ingestion/`; `chunks.jsonl` sinh lại giống từng byte bản trước khi tách (SHA-256 `92493b72…89b9b2`)
  - **Prompt Ops:** phiên bản prompt trong DB, luật an toàn chặn bản thiếu câu từ chối hoặc hướng dẫn trích dẫn, so khác biệt theo dòng có thu gọn, quay lại bản cũ. `rag.cli` và `eval/` vẫn đọc file trong `prompts/`
  - **Phân quyền:** `viewer`, `editor`, `super_admin`, API kiểm tra ở từng thao tác; không khóa hay hạ quyền được Super Admin cuối cùng
  - **Gia cố vận hành:** `EMBED_TIMEOUT_S=30`, `MAX_CONCURRENT_CHATS=8`, `REDIS_URL` tùy chọn cho rate limit (mặc định `memory://`), đồng bộ BM25 qua `bm25_index_version`, service `admin-console` (nginx) trong Compose profile `admin`
  - Migration `0007_ingestion_prompts_rbac.sql` đã áp lên DB thật sau khi sao lưu; 13 văn bản, 531 chunk và vector giữ nguyên
  - Kiểm thử trên Chrome thật với database tạm, model và LLM giả: 67/67 kiểm tra đạt ở 1280 và 1440 px. Ba điểm hiển thị phát hiện trong lượt này đã được sửa và kiểm lại với API giả lập
- [x] **Chốt giao diện và làm sạch API công khai (2026-12-29):**
  - Gỡ hẳn Streamlit; chỉ còn chat widget (`frontend/`) và RAG Ops Console (`admin-frontend/`). Bớt 42 test của phần đã gỡ
  - `/api/chat` và lịch sử phiên không còn trả điểm, ngưỡng, câu viết lại, model, độ trễ; hai lớp từ chối gộp thành `refused`. DB vẫn lưu đủ cho trang quản trị; `eval.run_multiturn_eval` đọc số đo từ DB
  - Lượt bị bấm Dừng được lưu ngay, sau khi tải lại trang hiện thông báo trung tính thay vì hộp lỗi
  - Compose có service `widget`; `start_all.sh` chạy đủ hai giao diện, đổi được `API_PORT` và không dừng chương trình của dự án khác; CI chạy thêm test và build `frontend/`

### Số liệu hiện tại (chạy lại trên máy phát triển 2026-12-29)

| Hạng mục | Kết quả |
|---|---|
| Backend, test không cần DB | 640 passed |
| Backend, test cần DB | 91 passed (`ci.yml` khóa đúng con số này) |
| RAG Ops Console (`admin-frontend/`) | 106 passed |
| Chat widget (`frontend/`) | 16 passed |
| Văn bản | 13, trong đó 12 bật mặc định (trừ QĐ 1030) |
| Chunk | 531, trong đó 336 tìm được mặc định |

## Còn mở / Lộ trình tiếp theo

**Đồ án**
- [ ] Hoàn thiện báo cáo
- [ ] Slide
- [ ] Kịch bản demo bảo vệ

**Hướng mở rộng dài hạn**
- Đánh giá: chạy nốt 7/10 lượt đa lượt, xử lý q010, lập golden set v3 từ câu hỏi thật xuất trong Nhật ký & Trace
- Nạp dữ liệu: OCR cho PDF quét ảnh ngay trong console, ghép `manual_tables/` khi cập nhật 13 văn bản gốc
- Quy mô: tách bge-m3 thành dịch vụ riêng để chạy nhiều tiến trình API, tự động dọn phiên chat cũ

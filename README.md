# Chatbot RAG tra cứu quy chế sinh viên EPU

Đồ án tốt nghiệp: chatbot tiếng Việt trả lời câu hỏi về quy chế đào tạo, học vụ, rèn luyện, học bổng, học phí
và thủ tục của sinh viên Trường Đại học Điện lực (EPU). Hệ thống dùng RAG (Retrieval-Augmented Generation):
truy xuất đoạn quy chế liên quan rồi mới cho LLM sinh câu trả lời, **luôn kèm trích dẫn nguồn** và **từ chối
khi không có căn cứ** thay vì đoán.

## 1. Bài toán và dữ liệu

| | |
|---|---|
| Kho tài liệu | 13 văn bản quy chế EPU còn hiệu lực dành cho sinh viên (từ PDF gốc, OCR và làm sạch có kiểm soát) |
| Chunk | 531 chunk, cắt theo cấu trúc pháp lý Chương → Điều → Khoản → Điểm |
| Chunk tìm kiếm mặc định | 336 (`tim_kiem_mac_dinh = true`): loại mẫu biểu, văn bản không dành cho sinh viên, điều khoản đã bị sửa đổi |
| Embedding | `BAAI/bge-m3` (1024 chiều, cosine) lưu trong PostgreSQL + pgvector (HNSW) |
| LLM | `gemini-3.5-flash`, `thinking_level=minimal`; dự phòng `gemini-3.6-flash` hoặc OpenRouter (chuẩn OpenAI) |

Quy tắc dữ liệu và chống bịa đặt: [RULES.md](RULES.md). Nội dung quy chế chỉ đến từ kho dữ liệu, không nằm
trong mã nguồn hay test (test chỉ dùng dữ liệu đánh dấu `[MOCK]`).

## 2. Kiến trúc và luồng dữ liệu

```mermaid
flowchart LR
    SV[Sinh viên] --> UI["React Chat Widget (frontend/)<br/>dự phòng: Streamlit chat_app.py :8501"]
    AD[Quản trị viên] --> AUI[Streamlit admin_app.py :8502]
    UI -- "POST /api/chat (SSE)" --> API
    AUI -- "JWT /api/admin/*" --> API
    subgraph API[FastAPI :8000]
        RW[Viết lại câu hỏi<br/>từ lượt 2] --> RET[Truy xuất hybrid<br/>dense + BM25 + RRF]
        RET --> L1{Lớp 1: dense_score<br/>cao nhất ≥ 0,50?}
        L1 -- không --> REF1[Từ chối, KHÔNG gọi LLM]
        L1 -- có --> LLM[Gemini sinh câu trả lời<br/>theo prompts/system_prompt.md]
        LLM --> L2{Lớp 2: LLM tự từ chối?}
        L2 -- có --> REF2[Câu từ chối chuẩn]
        L2 -- không --> CIT[Hậu kiểm trích dẫn<br/>so với ngữ cảnh đã truy xuất]
    end
    RET <--> PG[(PostgreSQL + pgvector<br/>chunks, documents,<br/>chat_sessions, chat_messages,<br/>admin_users)]
    CIT --> OUT["answer + sources + warnings"]
```

Điểm chính của thiết kế:

- **Truy xuất hybrid**: vector bge-m3 (pgvector) và BM25 (tokenizer tiếng Việt) gộp bằng RRF (k = 60), luôn lọc
  `tim_kiem_mac_dinh = true`; top-k = 5.
- **Từ chối hai lớp**: Lớp 1 dùng ngưỡng `SIMILARITY_THRESHOLD = 0.50` trên dense_score cao nhất (không tốn
  request LLM); Lớp 2 là ràng buộc trong prompt, LLM trả đúng câu từ chối chuẩn khi ngữ cảnh không đủ.
- **Trích dẫn kiểm chứng được**: câu trả lời phải kèm `[Số QĐ - Điều/Khoản]`; hậu kiểm đối chiếu từng trích dẫn
  với các chunk đã truy xuất. Không hợp lệ thì trạng thái là `unverified` và UI cảnh báo.
- **Cảnh báo bảng OCR nhiễu**: chunk `ocr_noisy_table = true` luôn kèm lời nhắc đối chiếu PDF gốc.
- **Phiên hội thoại ẩn danh**: UUID phiên là mã truy cập; câu hỏi nối tiếp được viết lại thành câu độc lập
  trước khi truy xuất.
- **Quản trị**: đăng nhập JWT (Argon2), bật/tắt hiệu lực từng văn bản (đồng bộ BM25 trong RAM, không cần nạp
  lại embedding), xem nhật ký câu hỏi và từ chối. Không có chức năng tải lên hay OCR PDF trên giao diện.

Cấu trúc thư mục chính:

```
src/rag/retrieval/    truy xuất (vector, BM25, RRF, bộ lọc hiệu lực)
src/rag/generation/   prompt, ngưỡng, LLM client (fallback), hậu kiểm trích dẫn, pipeline
src/rag/api/          FastAPI: chat SSE, session, documents, health, auth + admin
src/rag/ui/           lõi giao diện (API client, xử lý lượt chat)
frontend/             React Chat Widget nhúng (giao diện chính cho sinh viên)
ui/                   Streamlit: chat_app.py (chat dự phòng), admin_app.py (trang quản trị)
prompts/              system_prompt.md, query_rewrite.md
db/migrations/        schema PostgreSQL + pgvector, SQL đánh số (áp bằng rag.migrate)
dataset_processed/    OCR, văn bản sạch, bảng chép tay, metadata (chunks.jsonl được sinh ra, không track)
eval/                 golden set, đo truy xuất, đánh giá toàn trình
docs/                 tài liệu kỹ thuật, vận hành, tiến độ (mục lục: docs/README.md)
docs/eval/            báo cáo đo đạc, kiểm định, thực nghiệm
```

**Hai giao diện, cùng gọi một API:**

| Thư mục | Vai trò |
|---|---|
| `frontend/` | React Chat Widget nhúng vào trang web qua `embed.js`: **giao diện chính cho sinh viên** |
| `ui/` | Streamlit: `ui/chat_app.py` là giao diện chat **dự phòng**, `ui/admin_app.py` là **trang quản trị** |

**Hai bộ câu hỏi đánh giá, không thay thế nhau:**

| File | Vai trò |
|---|---|
| `eval/golden_set_v2.json` | v2, 50 câu: **bộ chính thức**, có bẫy xung đột QĐ 331/543 và nhóm bảng/công thức; dùng cho cả truy xuất và toàn trình |
| `eval/golden_set.json` | v1, 58 câu: **đối chứng độ phủ** cho phần truy xuất (và lượt chạy thử GĐ3) |

## 3. Kết quả thực nghiệm

### 3.1 Chọn model LLM ([docs/eval/spike_gemini_results.md](docs/eval/spike_gemini_results.md))

Prompt 6 chunk thật (2016 token), mỗi cấu hình chạy 3 lần ở chế độ streaming, số liệu là trung vị.

| Model | thinking | TTFT | Tổng | Nhận xét |
|---|---|---|---|---|
| gemini-3.5-flash-lite | minimal | 1,22 s | 1,31 s | Từ chối sai dù ngữ cảnh đủ |
| gemini-3.5-flash | mặc định | 7,43–7,58 s | 9,35–9,73 s | Tốt nhưng chậm |
| **gemini-3.5-flash** | **minimal** | **0,87 s** | **3,34 s** | **Chọn làm model chính** |
| gemini-3.6-flash | minimal | 0,92 s | 2,68 s | Dự phòng (đã gặp 429) |

### 3.2 Truy xuất ([docs/eval/eval_retrieval.md](docs/eval/eval_retrieval.md), [docs/eval/eval_retrieval_v2.md](docs/eval/eval_retrieval_v2.md))

top-k = 5, chỉ tính câu trong phạm vi. Golden set v1: 58 câu (48 trong phạm vi). Golden set v2: 50 câu
(40 câu trong phạm vi được tính, `q040` là câu `known_gap` tách riêng), có nhóm bẫy xung đột QĐ 331/543 và
nhóm bảng/công thức.

| Golden set | Cấu hình | Recall@5 | Hit@5 | MRR@5 | Trễ p50 |
|---|---|---|---|---|---|
| v1 (n=48) | dense | 0,878 | 0,958 | 0,917 | 400 ms |
| v1 | BM25 | 0,817 | 0,938 | 0,739 | 419 ms |
| v1 | **hybrid** | **0,944** | **1,000** | 0,922 | 403 ms |
| v2 (n=40) | dense | 0,824 | 0,900 | 0,827 | 358 ms |
| v2 | BM25 | 0,720 | 0,900 | 0,776 | 350 ms |
| v2 | **hybrid** | **0,917** | **1,000** | 0,896 | 359 ms |

Hybrid tốt hơn từng nhánh riêng lẻ ở cả hai bộ; chunk bẫy QĐ 331 không lọt vào top-k (0/9 chunk bẫy).

### 3.3 Toàn trình ([docs/eval/eval_e2e_v2.md](docs/eval/eval_e2e_v2.md))

Chạy đủ 50/50 câu của golden set v2 bằng `gemini-3.5-flash` thuần (thinking `minimal`, không dùng model dự phòng),
ngưỡng Lớp 1 = 0,50, top-k = 5. `q040` (known_gap) tách riêng, không tính vào các số đo chính.

| Chỉ số | Kết quả |
|---|---|
| Câu trong phạm vi được trả lời, trích dẫn hợp lệ (40 câu, không tính q040) | 38/40 (95,0%); 2 câu bị Lớp 2 từ chối nhầm (q002, q010), 0 câu bị Lớp 1 từ chối nhầm |
| Câu ngoài phạm vi từ chối đúng | 9/9 (Lớp 1: 2, Lớp 2: 7); 0 câu trả lời sai |
| Trích dẫn nằm trong ngữ cảnh truy xuất | 60/60 |
| Trích dẫn trỏ tới chunk kỳ vọng | 38/38 câu; khớp đúng chuỗi trích dẫn kỳ vọng 37/38 (q013 trích khoản lẻ thay vì nhãn "Khoản 1-3") |
| Câu có số liệu không tìm thấy trong ngữ cảnh (heuristic) | 1/38 (q039, báo thừa do định dạng, xem dưới) |
| Chunk bẫy QĐ 331 lọt vào ngữ cảnh / vào nguồn trích dẫn | 0/9 / 0/9 câu |
| Truy xuất p50 / p95 | 0,38 s / 0,76 s |
| TTFT p50 / p95 | 1,79 s / 14,49 s |
| Tổng thời gian p50 / p95 | 3,81 s / 15,56 s |

Ghi chú các câu đáng chú ý:

- **q002** (phúc khảo điểm thi): chunk đáp án `1835…#vb-d21` đứng hạng 1 nhưng LLM vẫn từ chối ở Lớp 2, tức lỗi ở khâu sinh chứ không phải truy xuất.
- **q010** (chức năng Phòng CTSV): chunk `71…#vb-cIIm1` không vào top-5; chunk thay thế `1314…#vb-d34-p1` (cũng nằm trong nhãn) đứng hạng 1 nhưng chỉ mô tả vai trò và nhiệm vụ, LLM từ chối ở Lớp 2 (nguyên nhân từ chối là suy luận từ nội dung chunk).
- **q040** (QĐ 543 áp dụng từ học kỳ nào, known_gap): chunk đáp án bị loại khỏi tìm kiếm mặc định, nhưng câu trả lời vẫn đúng "HK2 năm học 2025-2026" nhờ trường `ap_dung` mà prompt đưa kèm các chunk phụ lục của QĐ 543.
- **q039** (cờ số `1.2`): báo thừa. Câu trả lời nêu "mục 1.2, 1.5 và 4.2" đúng như nguồn, nhưng nguồn viết liền `1.2,1.5` nên bộ tách số coi đó là một số. Lưu ý câu này mới trúng 2/4 chunk kỳ vọng và chỉ nêu mục 5.4.1 (1 điểm), chưa nêu 5.4.2.
- **Đuôi p95 của độ trễ**: TTFT 11-20 s ở 5 câu (q048 và q036, q041, q042, q044), trong khi thời gian truy xuất vẫn bình thường (0,3-0,4 s), nên độ trễ nằm ở phía gọi API/mạng chứ không ở truy xuất; p50 không bị ảnh hưởng.

Phương pháp, độ nhạy ngưỡng (0,50 / 0,55 / 0,57) và chi tiết từng câu nằm trong báo cáo. Đối chiếu số liệu
trong câu trả lời với ngữ cảnh chỉ là kiểm tra heuristic.

## 4. Cài đặt và chạy

Yêu cầu: Python ≥ 3.12, [uv](https://docs.astral.sh/uv/), Docker, khoảng 2 GB đĩa cho model bge-m3.

```bash
uv sync
cp .env.example .env   # điền GEMINI_API_KEY, POSTGRES_*, JWT_SECRET (chuỗi ngẫu nhiên dài)
```

Các lệnh dưới đây chạy ở thư mục gốc repo; mỗi lệnh dài (API, giao diện) chạy trong một terminal riêng.

1. Khởi động PostgreSQL + pgvector (container `rag_postgres`, kiểm tra `healthy`). Dev local chỉ cần DB, nên chạy riêng service `db`:

```bash
docker compose up -d db
```

2. Áp migration và nạp embedding 531 chunk (idempotent; lần đầu tải bge-m3 khoảng 2 GB). Cần có `dataset_processed/chunks.jsonl`: file này
   được sinh ra, không nằm trong Git, tạo bằng bước 1 của [mục 4.1](#41-reproducibility--pipeline-chạy-từ-đầu):

```bash
PYTHONPATH=src uv run python -m rag.ingest --chunks dataset_processed/chunks.jsonl --apply-schema
```

3. Tạo tài khoản quản trị (hỏi mật khẩu, không hardcode):

```bash
PYTHONPATH=src uv run python -m rag.create_admin --username admin
```

4. Chạy API (khởi động khoảng 30 s để nạp bge-m3; kiểm tra `GET http://127.0.0.1:8000/health`):

```bash
PYTHONPATH=src uv run uvicorn rag.api.main:app --port 8000
```

5. Chạy giao diện chat. Widget React cho sinh viên (cần Node.js; trang demo: `http://localhost:5173/demo.html`):

```bash
npm --prefix frontend install
npm --prefix frontend run dev
```

   Giao diện Streamlit dự phòng (cổng 8501, biến `API_BASE_URL` mặc định `http://127.0.0.1:8000`):

```bash
PYTHONPATH=src uv run streamlit run ui/chat_app.py
```

6. Chạy trang quản trị (cổng 8502):

```bash
PYTHONPATH=src uv run streamlit run ui/admin_app.py --server.port 8502
```

7. Chạy test và các công cụ đo:

```bash
uv run pytest -q
PYTHONPATH=src:. uv run python -m eval.run_eval
PYTHONPATH=src:. uv run python -m eval.run_e2e_eval --split test --strict-primary --fresh
```

Đánh giá toàn trình ghi checkpoint sau từng câu; chạy tiếp bằng `--resume --split dev --limit 15`. Thử nhanh một
câu trên dòng lệnh: `PYTHONPATH=src uv run python -m rag.cli "câu hỏi"`.

### 4.1 Reproducibility / Pipeline chạy từ đầu

Repo chỉ track mã nguồn, dữ liệu gốc đã xử lý/chép tay và báo cáo tổng kết. Các file sau **được sinh ra** và nằm trong
`.gitignore`: `dataset_processed/chunks.jsonl`, `chunks_stats.json`, `chunks_preview.md`, `chunks_warnings.txt`,
`ocr_cleanup_report.json`, `docs/eval/golden_set_review.md`, `docs/eval/golden_set_v2_review.md`, `eval/results_retrieval*.json`.
Tái tạo từ clone mới (các bước 1 và 2 không cần DB hay khóa API; bước 3 trở đi cần PostgreSQL đã nạp dữ liệu):

1. **Sinh `chunks.jsonl`** từ `ocr_text/` + `manual_tables/` + `metadata.json` (ghi lại cả `clean_text/`; khoảng 10 giây;
   lần đầu tải tokenizer `BAAI/bge-m3`, khoảng 22 MB, không tải trọng số model):

```bash
uv run python scripts/chunk.py dataset_processed
```

2. **Kiểm tra dữ liệu** (6 tiêu chí tiền-embedding) và chạy test. Nếu thiếu `chunks.jsonl`, `pytest` tự build vào thư mục tạm
   (không ghi vào working tree) hoặc skip kèm lý do khi offline không có tokenizer; test cần PostgreSQL tự skip nếu không có DB:

```bash
uv run python scripts/verify_dataset.py dataset_processed
uv run pytest -q
```

3. **Nạp DB** (`docker compose up -d db`, rồi lệnh ở bước 2 của mục 4): schema + embedding 531 chunk.
4. **Đo truy xuất** (cần DB). Ghi `docs/eval/eval_retrieval*.md` và `eval/results_retrieval*.json`:

```bash
PYTHONPATH=src:. uv run python -m eval.run_eval
PYTHONPATH=src:. uv run python -m eval.run_eval --golden eval/golden_set_v2.json --out docs/eval/eval_retrieval_v2.md --raw eval/results_retrieval_v2.json --notes none
```

5. **Sinh review sheet** để duyệt nhãn golden set (đọc `eval/results_retrieval*.json` từ bước 4):

```bash
PYTHONPATH=src:. uv run python -m eval.build_review_sheet
PYTHONPATH=src:. uv run python -m eval.build_review_sheet --golden eval/golden_set_v2.json --results eval/results_retrieval_v2.json --out docs/eval/golden_set_v2_review.md
```

6. **Đánh giá toàn trình** (cần DB và `GEMINI_API_KEY`; tốn hạn mức, xem lệnh ở mục 4 bước 7). Số liệu chính thức đã được chạy
   một lần và lưu ở `eval/results_e2e_v2.jsonl` (kèm `eval/results_generation_trial.json`), được giữ trong Git vì kết quả LLM
   không tái tạo y hệt được và gói miễn phí giới hạn 20 request/ngày/model. Báo cáo dựng lại từ checkpoint, không gọi LLM:
   `PYTHONPATH=src:. uv run python -m eval.run_e2e_eval --report-only`.

Đã kiểm chứng: bước 1 sinh lại **y hệt từng byte** `chunks.jsonl`, `chunks_stats.json`, `chunks_preview.md`, `chunks_warnings.txt`,
`ocr_cleanup_report.json` và `clean_text/`. Review sheet v1 cũng sinh lại y hệt; bản v2 chỉ khác dòng tiêu đề (sửa tay).

### 4.2 Data Versioning

Kho hiện tại gồm 13 văn bản, nên `dataset_processed/ocr_text/` (OCR thô) và `clean_text/` (văn bản sạch, gốc của `char_start`/`char_end`
trong chunk) được **tạm track trong Git**: nhỏ (khoảng 2,7 MB), diff đọc được, và ai clone về cũng tái tạo toàn bộ chunk mà không cần
chạy lại OCR. PDF gốc (`data/`) không track vì nặng và tải lại được từ epu.edu.vn. Các artifact sinh ra thì không track, vì đã chứng minh tái tạo được từ
đầu vào ở trên.

Khi mở rộng lên production (nhiều văn bản, cập nhật thường xuyên), nên chuyển dữ liệu sang Object Storage (S3/GCS) hoặc
[DVC](https://dvc.org/): Git chỉ giữ file con trỏ `.dvc`, mỗi phiên bản dữ liệu gắn với một commit; `chunks.jsonl` có thể được CI sinh lại và
đẩy lên bucket kèm hash của đầu vào (`ocr_text`, `manual_tables`, `scripts/chunk.py`) để truy vết bản dữ liệu nào đã tạo ra chỉ số đo nào.

### 4.3 Chạy full-stack bằng Docker Compose

Một `Dockerfile` multi-stage (uv, user không phải root) đóng gói cả API lẫn giao diện; model bge-m3 (~2,3 GB) **không** nằm trong image
mà được tải lần đầu vào volume `hf_cache`.

```bash
cp .env.example .env                              # điền POSTGRES_*, JWT_SECRET, GEMINI_API_KEY (không commit .env)
docker compose up -d --build                      # db + migrate (chạy một lần rồi thoát) + api + ui
docker compose --profile tools run --rm ingest    # chạy MỘT lần: nạp embedding bge-m3 thật (cần dataset_processed/chunks.jsonl)
docker compose --profile admin up -d admin-ui     # (tùy chọn) trang quản trị
```

- Giao diện chat: http://127.0.0.1:8501, trang quản trị: http://127.0.0.1:8502, API: http://127.0.0.1:8000/health.
- `api` chỉ được đánh dấu healthy sau khi nạp xong bge-m3 (lần đầu có thể mất vài phút, `start_period` 300 s); `ui` và `admin-ui` chờ `api` healthy.
- Trong mạng compose, `api` gọi DB qua tên `db` (ghi đè `POSTGRES_HOST` trong `.env`), giao diện gọi API qua `http://api:8000`.
- `docker compose up -d db` vẫn chỉ chạy PostgreSQL như trước, dùng cho dev local.
- Tạo admin trong container: `docker compose exec api python -m rag.create_admin --username admin`.

### 4.4 CI/CD (GitHub Actions)

Workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) chạy khi push vào `main` và khi mở pull request, gồm 2 job song song:

| Job | Nội dung |
|---|---|
| `lint-and-test` | Cài `uv` (có cache), `ruff check .`, sinh `chunks.jsonl`, nạp DB `pgvector/pgvector:pg17` (service container), smoke `rag.db_check`, `pytest -m "not db"`, rồi `pytest -m db` và **fail nếu số test DB khác 28 hoặc có test bị skip** |
| `docker-build` | `docker build` (không push) với cache `gha` để chắc chắn image luôn build được |

**Đánh đổi về embedding trong CI.** Các test DB cần bảng `chunks` đã có dữ liệu. Thay vì tải bge-m3 (~2,3 GB) và embed bằng CPU ở mỗi lần chạy,
CI nạp 531 chunk bằng **vector giả deterministic** (unit vector sinh từ hash của nội dung, đúng 1024 chiều) qua `scripts/ci_seed_db.py`.
Vì vậy CI kiểm tra schema, cơ chế SQL/pgvector (truy vấn cosine, HNSW, lọc hiệu lực), chỉ mục BM25 dựng từ DB và API; **không** kiểm tra chất lượng ngữ nghĩa.
Chất lượng truy xuất thật của bge-m3 được đo riêng bằng bộ eval (`eval/run_eval.py`, [docs/eval/eval_retrieval_v2.md](docs/eval/eval_retrieval_v2.md), [docs/eval/eval_e2e_v2.md](docs/eval/eval_e2e_v2.md)).
Không dùng `ci_seed_db.py` cho dữ liệu thật; dữ liệu thật nạp bằng `python -m rag.ingest`.

Chạy lint ở local: `uv run ruff check .` (cấu hình trong `pyproject.toml`).

## 5. Kịch bản demo 4 bước

1. **Hỏi trong phạm vi.** Mở chat, bấm một câu mẫu (ví dụ về học bổng KKHT). Câu trả lời hiện dần theo luồng,
   kèm trích dẫn `[Số QĐ - Điều/Khoản]`; mở hộp "Nguồn" xem đoạn gốc, trang và phạm vi áp dụng.
2. **Hỏi nối tiếp.** Hỏi tiếp một câu ngắn ("còn trường hợp ... thì sao?"): hệ thống viết lại thành câu độc lập
   và vẫn trích dẫn đúng nguồn; tải lại trang bằng `?s=<uuid>` để thấy lịch sử phiên.
3. **Hỏi ngoài phạm vi.** Hỏi một chủ đề không có trong quy chế: chatbot từ chối bằng câu chuẩn thay vì đoán
   (Lớp 1 từ chối ngay không gọi LLM; Lớp 2 do LLM từ chối).
4. **Quản trị.** Đăng nhập trang admin, tắt một văn bản rồi hỏi lại để thấy nguồn đó không còn được truy xuất,
   bật lại, và xem nhật ký câu hỏi/từ chối.

## 6. Giới hạn đã biết

- Số đo toàn trình là một lần chạy duy nhất trên 50 câu (gói Gemini miễn phí hạn mức 20 request/ngày/model), chưa lặp lại để đo độ dao động; độ trễ phụ thuộc mạng/API.
- Có câu trong phạm vi bị Lớp 2 từ chối nhầm dù đã truy xuất đúng chunk kỳ vọng (xem `q002` trong báo cáo toàn trình).
- Bộ đếm rate limit và khóa quản trị nằm trong RAM của một tiến trình: chạy nhiều worker cần Redis hoặc khóa DB.
- Giới hạn tin nhắn mỗi phiên là 200 (API trả 409, UI báo bắt đầu cuộc trò chuyện mới). Chưa có dọn phiên cũ (TTL).
- Khóa nhúng bge-m3 chạy trên CPU và chưa có timeout; chưa giới hạn số chat đồng thời. Quy mô đồ án (một người
  dùng demo) chưa cần, nhưng nên bổ sung trước khi triển khai thật.
- Chạy sau reverse proxy cần `uvicorn --proxy-headers` để rate limit theo IP đúng.
- Bảng điểm hoặc bảng biểu bị nhiễu OCR luôn kèm cảnh báo đối chiếu PDF gốc; hệ thống không tự khôi phục số liệu.
- Câu như `q040` (đáp án nằm ở chunk bị loại khỏi tìm kiếm mặc định) chỉ trả lời được nhờ siêu dữ liệu `ap_dung`
  của các chunk còn lại; không thể thay thế việc nạp văn bản sửa đổi đầy đủ.

## 7. Tài liệu liên quan

[docs/README.md](docs/README.md) (mục lục tài liệu) · [docs/tien-do-du-an.md](docs/tien-do-du-an.md) (tiến độ từng giai đoạn) · [docs/embedding.md](docs/embedding.md) ·
[docs/db_operations.md](docs/db_operations.md) (migration, sao lưu, kiểm tra sau ingest) ·
[docs/eval/gd3_trial_results.md](docs/eval/gd3_trial_results.md) · [RULES.md](RULES.md)

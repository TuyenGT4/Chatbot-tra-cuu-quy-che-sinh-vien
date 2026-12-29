# Hướng dẫn phát triển

Các lệnh chạy ở thư mục gốc repo. Cài đặt lần đầu và cách chạy cả hệ thống bằng một lệnh nằm ở [README](../README.md#bắt-đầu-nhanh).

- [1. Chạy từng dịch vụ](#1-chạy-từng-dịch-vụ)
- [2. Docker Compose](#2-docker-compose)
- [3. Tái tạo dữ liệu và số đo](#3-tái-tạo-dữ-liệu-và-số-đo)
- [4. Quản lý phiên bản dữ liệu](#4-quản-lý-phiên-bản-dữ-liệu)
- [5. CI](#5-ci)
- [6. Kịch bản demo](#6-kịch-bản-demo)

## 1. Chạy từng dịch vụ

Mỗi dịch vụ chạy trong một terminal riêng.

**PostgreSQL** (container `rag_postgres`):

```bash
docker compose up -d --wait db
```

**API**, mất khoảng 30 giây để nạp bge-m3. Kiểm tra tại `http://127.0.0.1:8000/health`:

```bash
PYTHONPATH=src uv run uvicorn rag.api.main:app --port 8000
```

**Chat widget**, trang demo ở `http://localhost:5173/demo.html`:

```bash
npm --prefix frontend install
npm --prefix frontend run dev
```

Biến đặt trong `frontend/.env`, đọc lúc chạy dev hoặc build:

| Biến | Ý nghĩa |
|---|---|
| `VITE_API_BASE_URL` | Địa chỉ API mặc định; bỏ trống thì dùng `http://127.0.0.1:8000` |
| `VITE_ALLOWED_API_ORIGINS` | Các origin khác mà `?api=` (tức `data-api-base` của `embed.js`) được trỏ tới, cách nhau bằng dấu phẩy. Origin của `VITE_API_BASE_URL` luôn được phép. Địa chỉ ngoài danh sách bị bỏ qua kèm cảnh báo trên console |

Khi chạy dev, `localhost` và `127.0.0.1` cùng cổng được coi là một.

**RAG Ops Console**, trang quản trị React ở `http://127.0.0.1:5174`. Đăng nhập bằng tài khoản tạo bởi `rag.create_admin`. Vite chuyển tiếp `/api` và `/health` tới `ADMIN_API_TARGET`, mặc định là `http://127.0.0.1:8000`; muốn đổi thì sao chép `admin-frontend/.env.example` thành `admin-frontend/.env.local`:

```bash
npm --prefix admin-frontend install
npm --prefix admin-frontend run dev
```

Kiểm thử và build console:

```bash
npm --prefix admin-frontend test
npm --prefix admin-frontend run build
```

Biến tùy chọn của API:

| Biến | Mặc định | Tác dụng |
|---|---|---|
| `REEMBED_TIMEOUT_S` | 30 | Hạn chờ khi tính lại vector một chunk vừa sửa |
| `EMBED_TIMEOUT_S` | 30 | Hạn chờ khi nhúng câu hỏi; quá hạn thì chat trả lỗi `embed_timeout` |
| `MAX_CONCURRENT_CHATS` | 8 | Số lượt chat chạy cùng lúc trong một tiến trình; vượt quá trả 503 kèm `Retry-After` |
| `INGEST_BATCH_SIZE` | 4 | Số chunk mỗi lô khi nạp văn bản qua console |
| `REDIS_URL` | trống | Nơi giữ bộ đếm rate limit khi chạy nhiều tiến trình. Trống hoặc Redis lỗi thì đếm trong bộ nhớ |
| `EVAL_REPORTS_DIR` | `docs/eval` | Thư mục báo cáo hiển thị ở console |

**Vai trò tài khoản.** API kiểm tra quyền; console chỉ khóa nút tương ứng.

| Vai trò | Quyền |
|---|---|
| `viewer` | Xem mọi màn hình, Retrieval Playground, chạy thử dọn phiên |
| `editor` | Thêm: nạp văn bản, sửa chunk, bật/tắt văn bản, reindex, xuất mẫu Golden Set, thử sinh câu trả lời |
| `super_admin` | Thêm: sửa và quay lại prompt, xóa phiên chat, quản lý tài khoản |

`rag.create_admin` tạo `super_admin` nếu không có `--role`.

**Nạp văn bản qua console.** API chỉ có một bản bge-m3, dùng chung cho chat, sửa chunk và nạp văn bản. Job chạy nền trong tiến trình API, tiến độ nằm ở bảng `ingestion_jobs`; API dừng giữa chừng thì job được ghi là lỗi và không có chunk nào bị đổi. File nhận: PDF có lớp chữ tối đa 15 MB và 300 trang, hoặc TXT, MD tối đa 2 MB.

**Prompt.** Lần đầu khởi động, API chép `prompts/*.md` vào bảng `prompt_versions` làm v1, sau đó dùng bản đang bật trong DB. `rag.cli` và `eval/` vẫn đọc file, nên khi bật bản khác file thì số đo không phản ánh bản đó.

`chunk_id` có ký tự `#`, nên khi gọi `/api/admin/chunks/<chunk_id>` phải mã hóa thành `%23`.

**Hỏi thử trên dòng lệnh**, không cần API đang chạy:

```bash
PYTHONPATH=src uv run python -m rag.cli "câu hỏi"
```

## 2. Docker Compose

`Dockerfile` ở thư mục gốc đóng gói backend, chạy bằng user không phải root. Chat widget và RAG Ops Console có `Dockerfile` riêng trong `frontend/` và `admin-frontend/`, phục vụ bằng nginx. Model bge-m3 (khoảng 2,3 GB) được tải lần đầu vào volume `hf_cache`.

Điền `.env` như ở README và sinh `dataset_processed/chunks.jsonl` (bước 1 của mục 3) trước, rồi chạy:

```bash
docker compose up -d --build
docker compose --profile tools run --rm ingest
docker compose restart api
docker compose exec api python -m rag.create_admin --username admin
docker compose --profile admin up -d --build admin-console
```

- `up` chạy `db`, `migrate` (áp migration rồi thoát), `api` và `widget`.
- `ingest` nạp embedding thật, chỉ cần chạy một lần. API giữ chỉ mục BM25 trong RAM nên phải khởi động lại sau khi nạp.
- `api` chỉ được đánh dấu healthy khi đã nạp xong bge-m3, lần đầu có thể mất vài phút. `widget` và `admin-console` chờ `api`.
- `widget` là bản build của chat widget, trang demo ở `http://127.0.0.1:8080/demo.html`. Trình duyệt gọi thẳng API ở `http://127.0.0.1:${API_PORT:-8000}`; địa chỉ này ghi cứng lúc build, đổi bằng `WIDGET_API_BASE_URL` rồi build lại. Đổi `WIDGET_PORT` thì phải thêm địa chỉ mới vào `CORS_ORIGINS`.
- `admin-console` là RAG Ops Console bản build, ở `http://127.0.0.1:8503` (đổi bằng `ADMIN_CONSOLE_PORT`). nginx chuyển tiếp `/api` và `/health` tới `api`, nên rate limit theo IP và cột IP trong Audit Log thấy địa chỉ của nginx.
- Trong mạng Compose, `api` gọi DB qua tên `db`, `admin-console` gọi API qua `http://api:8000`; các giá trị này ghi đè `.env`.

## 3. Tái tạo dữ liệu và số đo

Git chỉ giữ mã nguồn, dữ liệu gốc đã xử lý hoặc chép tay và báo cáo tổng kết. Các file sau được sinh ra và nằm trong `.gitignore`:

- `dataset_processed/`: `chunks.jsonl`, `chunks_stats.json`, `chunks_preview.md`, `chunks_warnings.txt`, `ocr_cleanup_report.json`
- `docs/eval/golden_set_review.md`, `docs/eval/golden_set_v2_review.md`
- `eval/results_retrieval.json`, `eval/results_retrieval_v2.json`

Bước 1 và 2 không cần DB hay khóa API.

**Bước 1. Sinh `chunks.jsonl`** từ `ocr_text/`, `manual_tables/` và `metadata.json`. Mất khoảng 10 giây; lần đầu tải tokenizer bge-m3 (khoảng 22 MB). Lệnh này ghi lại cả `clean_text/`:

```bash
uv run python scripts/chunk.py dataset_processed
```

**Bước 2. Kiểm tra dữ liệu** theo 6 tiêu chí, rồi chạy test:

```bash
uv run python scripts/verify_dataset.py dataset_processed
uv run pytest -q
```

Nếu thiếu `chunks.jsonl`, pytest tự dựng file vào thư mục tạm, hoặc bỏ qua kèm lý do khi không tải được tokenizer.

**Bước 3. Nạp PostgreSQL.** Lệnh chạy lại nhiều lần vẫn an toàn:

```bash
PYTHONPATH=src uv run python -m rag.ingest --chunks dataset_processed/chunks.jsonl --apply-schema
```

**Bước 4. Đo truy xuất.** Lệnh đầu dùng bộ đối chứng v1, lệnh sau dùng bộ chính thức v2:

```bash
PYTHONPATH=src:. uv run python -m eval.run_eval
PYTHONPATH=src:. uv run python -m eval.run_eval --golden eval/golden_set_v2.json --out docs/eval/eval_retrieval_v2.md --raw eval/results_retrieval_v2.json --notes none
```

| Bộ câu hỏi | Vai trò |
|---|---|
| `eval/golden_set_v2.json` (50 câu) | **Bộ chính thức**, có bẫy xung đột QĐ 331/543 và nhóm bảng, công thức. Dùng cho cả truy xuất và toàn trình |
| `eval/golden_set.json` (58 câu) | Đối chứng độ phủ cho truy xuất |

**Bước 5. Sinh phiếu duyệt nhãn** từ kết quả bước 4:

```bash
PYTHONPATH=src:. uv run python -m eval.build_review_sheet
PYTHONPATH=src:. uv run python -m eval.build_review_sheet --golden eval/golden_set_v2.json --results eval/results_retrieval_v2.json --out docs/eval/golden_set_v2_review.md
```

**Bước 6. Đánh giá toàn trình.** Dựng lại báo cáo từ kết quả đã lưu, không gọi LLM:

```bash
PYTHONPATH=src:. uv run python -m eval.run_e2e_eval --report-only
```

Kết quả chính thức nằm ở `eval/results_e2e_v2.jsonl` và được giữ trong Git, vì LLM không cho lại kết quả y hệt. Muốn đo lại từ đầu thì **sao lưu file này trước**, vì `--fresh` xóa kết quả cũ:

```bash
PYTHONPATH=src:. uv run python -m eval.run_e2e_eval --split test --strict-primary --fresh
PYTHONPATH=src:. uv run python -m eval.run_e2e_eval --split dev --limit 15 --strict-primary --resume
```

Công cụ ghi checkpoint sau từng câu. Gói Gemini miễn phí lúc đo giới hạn 20 request/ngày/model, nên cần chạy lệnh thứ hai nhiều lần.

**Đã kiểm chứng:** bước 1 sinh lại y hệt từng byte năm file trong `dataset_processed/` nêu trên và `clean_text/`. Phiếu duyệt v1 cũng y hệt; phiếu v2 chỉ khác dòng tiêu đề đã sửa tay.

## 4. Quản lý phiên bản dữ liệu

`ocr_text/` và `clean_text/` được giữ trong Git vì nhỏ (khoảng 2,7 MB), xem được thay đổi, và giúp người clone repo dựng lại chunk mà không phải OCR lại. PDF gốc trong `data/` không được giữ vì nặng và tải lại được từ epu.edu.vn.

Khi số văn bản tăng nhiều, nên chuyển dữ liệu sang object storage hoặc [DVC](https://dvc.org/). Khi đó Git chỉ giữ file con trỏ, CI sinh `chunks.jsonl` kèm hash của đầu vào để biết số đo nào ứng với bản dữ liệu nào.

## 5. CI

[`ci.yml`](../.github/workflows/ci.yml) chạy khi push vào `main` và khi mở pull request.

| Job | Nội dung |
|---|---|
| `lint-and-test` | Ruff, sinh `chunks.jsonl`, nạp PostgreSQL, `rag.db_check`, test không cần DB, rồi test cần DB. Job lỗi nếu số test DB khác con số khóa trong `ci.yml` (hiện là 91) hoặc có test bị bỏ qua |
| `frontend` | `npm ci`, test và build chat widget |
| `admin-frontend` | `npm ci`, test và build RAG Ops Console |
| `docker-build` | Build image backend để chắc chắn `Dockerfile` còn dùng được, không push |

**Vector giả trong CI.** Để không phải tải bge-m3 và tính embedding trên CPU ở mỗi lần chạy, `scripts/ci_seed_db.py` nạp 531 chunk bằng vector sinh từ hash của nội dung. CI vì vậy kiểm tra schema, truy vấn pgvector, bộ lọc hiệu lực, BM25 và API, nhưng không kiểm tra chất lượng ngữ nghĩa. Không chạy script này trên DB thật, vì nó ghi đè vector.

Thêm hoặc bớt test có marker `db` thì phải sửa con số 91 trong `ci.yml`.

## 6. Kịch bản demo

1. **Hỏi trong phạm vi.** Mở trang demo, bấm một câu gợi ý. Câu trả lời hiện dần; mở "Nguồn trích dẫn" để xem đoạn gốc, số trang và phạm vi áp dụng.
2. **Hỏi nối tiếp.** Hỏi tiếp một câu ngắn như "còn trường hợp … thì sao?". Tải lại trang, hội thoại vẫn còn.
3. **Hỏi ngoài phạm vi.** Hỏi một chủ đề không có trong quy chế để thấy chatbot từ chối thay vì đoán.
4. **Quản trị.** Đăng nhập trang quản trị, tắt một văn bản rồi hỏi lại để thấy nguồn đó không còn được dùng. Bật lại và xem nhật ký hỏi đáp.

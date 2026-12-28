<div align="center">

# Chatbot tra cứu quy chế sinh viên EPU

**Hỏi đáp quy chế bằng tiếng Việt, có trích dẫn điều khoản và biết từ chối khi không đủ căn cứ.**

[![CI](https://github.com/TuyenGT4/Chatbot-tra-cuu-quy-che-sinh-vien/actions/workflows/ci.yml/badge.svg)](https://github.com/TuyenGT4/Chatbot-tra-cuu-quy-che-sinh-vien/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_17-pgvector-4169E1?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

[Kết quả](#kết-quả) · [Kiến trúc](#kiến-trúc) · [Bắt đầu nhanh](#bắt-đầu-nhanh) · [API](#api) · [Tài liệu](#tài-liệu)

<img src="docs/images/chat-widget.png" alt="Chat widget nhúng trong trang mô phỏng cổng thông tin sinh viên, trả lời câu hỏi quy đổi điểm kèm nguồn trích dẫn" width="850">

<sub>Trang mô phỏng dùng cho demo, không phải trang chính thức của Trường Đại học Điện lực.</sub>

</div>

## Giới thiệu

Quy chế đào tạo, học vụ, rèn luyện, học bổng và học phí của Trường Đại học Điện lực (EPU) nằm rải rác trong nhiều văn bản dài. Tìm thủ công mất thời gian, còn hỏi thẳng một mô hình ngôn ngữ lớn (LLM) thì dễ nhận câu trả lời bịa.

Đồ án này dùng RAG (Retrieval-Augmented Generation): hệ thống tìm đoạn quy chế liên quan trước, rồi mới để LLM trả lời dựa trên đoạn đó.

- **Trích dẫn được kiểm tra lại.** Câu trả lời kèm `[Số QĐ - Điều/Khoản]`. Mỗi trích dẫn được đối chiếu với các đoạn đã truy xuất, nếu không có trích dẫn hợp lệ thì giao diện hiện cảnh báo.
- **Từ chối hai lớp.** Câu hỏi có điểm liên quan thấp bị chặn trước khi gọi LLM. Nếu qua được mà ngữ cảnh vẫn không đủ, LLM phải trả câu từ chối chuẩn.
- **Tìm kiếm hybrid.** Kết hợp vector bge-m3 với BM25 tách từ tiếng Việt, gộp bằng Reciprocal Rank Fusion (RRF).
- **Theo dõi hiệu lực văn bản.** Điều khoản đã bị sửa đổi không được đưa vào tìm kiếm mặc định. Quản trị viên bật, tắt từng văn bản mà không phải tính lại embedding.
- **Sửa dữ liệu có kiểm soát.** Quản trị viên nạp văn bản mới hoặc sửa từng chunk (ví dụ bảng OCR lỗi) sau khi xem trước và so khác biệt. Bản sửa tay mặc định không bị ghi đè khi nạp lại dữ liệu, và mọi thay đổi được ghi vào nhật ký kiểm toán.
- **Quản lý phiên bản prompt và phân quyền.** Bản prompt mới phải đạt luật an toàn (còn câu từ chối và hướng dẫn trích dẫn) mới bật được, và quay lại bản cũ được. Tài khoản quản trị có ba vai trò.
- **Hỏi nối tiếp.** Từ lượt thứ hai, câu hỏi được viết lại thành câu độc lập trước khi tìm kiếm.
- **Nhúng vào website bằng một thẻ `<script>`.** Câu trả lời hiện dần theo luồng (SSE).

## Kết quả

Đo trên bộ câu hỏi chính thức gồm 50 câu đã duyệt tay với văn bản gốc, dùng `gemini-3.5-flash`, lấy 5 đoạn liên quan nhất cho mỗi câu.

| Chỉ số | Kết quả |
|---|---|
| Câu trong phạm vi được trả lời với trích dẫn hợp lệ | **38/40** (95%) |
| Câu ngoài phạm vi bị từ chối đúng | **9/9** |
| Trích dẫn nằm trong ngữ cảnh đã truy xuất | **60/60** |
| Câu để lọt điều khoản cũ đã bị sửa đổi (nhóm bẫy QĐ 331/543) | **0/9** |
| Thời gian tới chữ đầu tiên, p50 / p95 | 1,79 s / 14,49 s |
| Tổng thời gian trả lời, p50 / p95 | 3,81 s / 15,56 s |

Hai câu còn lại bị LLM từ chối: `q010` là từ chối nhầm, chủ yếu do truy xuất không đưa đoạn chính vào top 5, còn `q002` là từ chối đúng vì kho chỉ có câu dẫn chiếu sang một quy định chưa có trong dữ liệu ([phân tích](docs/eval/audit_special_cases_v2.md)). Một câu nữa (`q040`) có đáp án nằm ngoài phạm vi tìm kiếm mặc định nên được báo cáo riêng. p95 cao do 5 câu chờ API LLM lâu, trong khi truy xuất của các câu đó vẫn chỉ mất 0,3–0,4 s.

**Chấm tay nội dung.** "Trích dẫn hợp lệ" chỉ cho biết trích dẫn trỏ đúng vào ngữ cảnh, chưa cho biết câu trả lời đúng và đủ. Vì vậy 38 câu đã trả lời được chấm riêng ([phiếu chấm](docs/eval/faithfulness_review_v2.md)):

| Đánh giá | Số câu | Ghi chú |
|---|---|---|
| Đúng hoàn toàn | **34/38** (89,5%) | |
| Thiếu ý | 3/38 | `q013` do truy xuất; `q027`, `q029` do LLM |
| Sai lệch nhẹ | 1/38 | `q039` |

Nếu chỉ xét lỗi của LLM trên ngữ cảnh được đưa vào, 35/38 câu đạt (92,1%). 37/38 câu (97,4%) không bịa và không mâu thuẫn với nguồn. Tác giả tự chấm, có bản tiền kiểm bằng AI hỗ trợ; chưa có người chấm thứ hai.

**So sánh cách truy xuất** trên 40 câu trong phạm vi:

| Cấu hình | Recall@5 | Hit@5 | MRR@5 | Trễ p50 |
|---|---|---|---|---|
| Vector (bge-m3) | 0,824 | 0,900 | 0,827 | 358 ms |
| BM25 | 0,720 | 0,900 | 0,776 | 350 ms |
| **Hybrid (RRF)** | **0,917** | **1,000** | **0,896** | 359 ms |

Tách theo tập:

| Cấu hình | Recall@5 dev (29 câu) | MRR@5 dev | Recall@5 test (11 câu) | MRR@5 test |
|---|---|---|---|---|
| Vector (bge-m3) | 0,775 | 0,779 | 0,955 | 0,955 |
| BM25 | 0,666 | 0,743 | 0,864 | 0,864 |
| Hybrid (RRF) | 0,902 | 0,879 | 0,955 | 0,939 |

Trên 11 câu test, hybrid không hơn vector: Recall@5 bằng nhau và MRR@5 thấp hơn một chút. Lợi thế của hybrid trên toàn bộ 40 câu chủ yếu đến từ tập dev, và tập test quá nhỏ để kết luận chắc chắn.

Báo cáo đầy đủ: [toàn trình](docs/eval/eval_e2e_v2.md) · [truy xuất](docs/eval/eval_retrieval_v2.md) · [đối chứng trên bộ 58 câu](docs/eval/eval_retrieval.md) · [chọn model LLM](docs/eval/spike_gemini_results.md) · [thực nghiệm cắt chunk](docs/eval/exp_chunking.md)

## Kiến trúc

```mermaid
flowchart TB
    SV([Sinh viên]) --> W["Chat widget<br/>React"]
    AD([Quản trị viên]) --> A["RAG Ops Console<br/>React"]
    W -- "POST /api/chat (SSE)" --> Q
    A -- "JWT" --> M["API quản trị"]

    subgraph API["FastAPI"]
        Q["Viết lại câu hỏi<br/>(từ lượt 2)"] --> R["Truy xuất hybrid<br/>vector + BM25 + RRF"]
        R --> T{{"Lớp 1: điểm ≥ 0,50?"}}
        T -- "có" --> G["LLM sinh câu trả lời"]
        G --> L{{"Lớp 2: đủ căn cứ?"}}
        L -- "có" --> C["Kiểm tra trích dẫn"]
        M
    end

    T -- "không" --> X["Từ chối"]
    L -- "không" --> X
    C --> O["Câu trả lời<br/>+ nguồn + cảnh báo"]
    R <--> DB[("PostgreSQL<br/>+ pgvector")]
    M <--> DB
```

| Thành phần | Công nghệ |
|---|---|
| API | FastAPI, SSE, giới hạn tần suất theo IP (slowapi, tùy chọn Redis), giới hạn số chat đồng thời |
| Truy xuất | `BAAI/bge-m3` (1024 chiều), BM25, underthesea, RRF |
| Dữ liệu | PostgreSQL 17 + pgvector, migration SQL có phiên bản (`0001`–`0007`) |
| LLM | `gemini-3.5-flash`, tự chuyển sang `gemini-3.6-flash` hoặc endpoint chuẩn OpenAI khi lỗi 429, 5xx hay quá thời gian |
| Giao diện | React + Vite (sinh viên và quản trị), Streamlit (dự phòng) |
| Chất lượng mã | pytest, Vitest, Ruff, GitHub Actions |

### Giao diện

| Thư mục | Vai trò | Chức năng |
|---|---|---|
| `frontend/` | **Giao diện chính cho sinh viên** | Chat widget React, nhúng vào website bằng `embed.js` |
| `admin-frontend/` | **Giao diện quản trị chính** | RAG Ops Console (React) gồm 8 màn hình, xem bên dưới |
| `ui/` | Dự phòng, tương thích ngược | Streamlit: chat dự phòng (`chat_app.py`) và trang quản trị cũ (`admin_app.py`) |

**Các màn hình của RAG Ops Console:**

| Màn hình | Chức năng |
|---|---|
| Tổng quan | KPI, tỷ lệ từ chối, độ trễ, phân bố điểm liên quan |
| Nhật ký & Trace | Chi tiết từng lượt hỏi; xuất mẫu câu hỏi để bổ sung bộ đánh giá |
| Kho văn bản | Bật, tắt văn bản, đồng bộ lại BM25 |
| Nạp văn bản | Bốn bước: nhập thông tin và file (PDF có lớp chữ, TXT, MD) → xem trước chunk → so khác biệt với dữ liệu đang có → theo dõi job chạy nền. Văn bản mới ở trạng thái tắt cho tới khi quản trị viên bật |
| Chunk Inspector | Duyệt chunk; sửa nội dung, bảng Markdown và metadata, có xem trước và Diff; tính lại embedding cho riêng chunk vừa sửa. Mẫu biểu và điều khoản đã bị sửa đổi không bật tìm kiếm được |
| Retrieval Playground | Thử truy xuất, không gọi LLM; `editor` và `super_admin` thử được cả bước sinh câu trả lời, tốn 1 lượt LLM và không lưu nhật ký |
| Prompt Ops | Soạn, kiểm luật an toàn, so khác biệt theo dòng, bật bản mới hoặc quay lại bản cũ của hai prompt |
| Vận hành & Kiểm toán | Nhật ký kiểm toán chỉ cho thêm dòng; dọn phiên chat cũ, phải chạy thử trước; xem báo cáo đánh giá; thông số Runtime; tài khoản và phân quyền |

Ba vai trò là `viewer` (chỉ xem), `editor` (thêm quyền sửa dữ liệu) và `super_admin` (thêm quyền sửa prompt, xóa phiên, quản lý tài khoản). API kiểm tra quyền ở từng thao tác; bảng quyền chi tiết ở [hướng dẫn phát triển](docs/development.md).

API chỉ giữ một bản bge-m3, dùng chung cho chat, sửa chunk và nạp văn bản qua một hàng đợi có ưu tiên: câu hỏi của sinh viên được xử lý trước các lô nạp đang chờ.

### Dữ liệu

Kho gồm **13 văn bản** của EPU, được OCR, làm sạch rồi cắt thành **531 chunk** theo cấu trúc Chương → Điều → Khoản → Điểm. Tìm kiếm mặc định dùng **336 chunk** của **12 văn bản**, bỏ qua mẫu biểu, phần mở đầu và điều khoản thi hành của quyết định, điều khoản đã bị sửa đổi và QĐ 1030 (thi đua, khen thưởng cho viên chức, người lao động).

Danh sách văn bản, các trường metadata và quy tắc cắt chunk nằm ở [dataset_processed/README.md](dataset_processed/README.md). Quy tắc chống bịa dữ liệu nằm ở [RULES.md](RULES.md).

## Bắt đầu nhanh

**Yêu cầu:** Linux, Python 3.12, [uv](https://docs.astral.sh/uv/), Docker, Node.js 22.12+ (nhánh 22) hoặc từ 24, một [khóa Gemini API](https://aistudio.google.com) và khoảng 2,3 GB đĩa cho model bge-m3.

### 1. Cài đặt

```bash
git clone https://github.com/TuyenGT4/Chatbot-tra-cuu-quy-che-sinh-vien.git
cd Chatbot-tra-cuu-quy-che-sinh-vien
uv sync
cp .env.example .env
```

Mở `.env` và điền các biến sau. Các biến khác đã có giá trị mặc định.

| Biến | Giá trị |
|---|---|
| `GEMINI_API_KEY` | Khóa Gemini API |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Tự đặt |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `localhost`, `5432` |
| `JWT_SECRET` | Chuỗi ngẫu nhiên từ 32 ký tự, ví dụ kết quả của `openssl rand -hex 32` |
| `JWT_EXPIRE_MINUTES` | `60` |

### 2. Nạp dữ liệu (chỉ lần đầu)

```bash
docker compose up -d --wait db
uv run python scripts/chunk.py dataset_processed
PYTHONPATH=src uv run python -m rag.ingest --chunks dataset_processed/chunks.jsonl --apply-schema
PYTHONPATH=src uv run python -m rag.create_admin --username admin
```

Các lệnh này lần lượt bật PostgreSQL, sinh `chunks.jsonl`, tạo bảng và nạp embedding, rồi tạo tài khoản quản trị.

### 3. Chạy

```bash
bash scripts/start_all.sh
```

> **Lưu ý:** script dừng mọi tiến trình đang chiếm các cổng 8000, 5173, 8501 và 8502, kể cả của dự án khác, trước khi khởi động.

| Địa chỉ | Nội dung |
|---|---|
| http://localhost:5173/demo.html | Trang demo có chat widget |
| http://localhost:8502 | Trang quản trị cũ (Streamlit) |
| http://localhost:8501 | Giao diện chat dự phòng |
| http://127.0.0.1:8000/docs | Tài liệu API (Swagger UI) |

Log nằm trong `logs/`. Dừng hệ thống bằng `bash scripts/stop_all.sh`; PostgreSQL vẫn chạy và dữ liệu được giữ nguyên.

**RAG Ops Console** chưa nằm trong `start_all.sh`. Khi API đã chạy, mở thêm một terminal:

```bash
npm --prefix admin-frontend install
npm --prefix admin-frontend run dev
```

Mở http://127.0.0.1:5174 và đăng nhập bằng tài khoản tạo ở bước 2. Vite chuyển tiếp `/api` và `/health` tới `ADMIN_API_TARGET`, mặc định là `http://127.0.0.1:8000`. Nếu API chạy ở cổng khác, sao chép `admin-frontend/.env.example` thành `admin-frontend/.env.local` rồi sửa biến này.

Docker Compose cũng có sẵn bản build của console, chạy bằng nginx (service `admin-console`, profile `admin`). Muốn chạy từng dịch vụ hoặc cả hệ thống bằng Docker Compose, xem [hướng dẫn phát triển](docs/development.md).

### Nhúng vào website

```html
<script src="https://dia-chi-widget/embed.js" data-api-base="https://dia-chi-api"></script>
```

Widget chạy trong iframe nên không ảnh hưởng CSS của trang. Địa chỉ phục vụ widget phải có trong biến `CORS_ORIGINS` của API.

Widget chỉ nhận `data-api-base` có origin trùng `VITE_API_BASE_URL` hoặc nằm trong `VITE_ALLOWED_API_ORIGINS` (cách nhau bằng dấu phẩy). Hai biến này đặt lúc build widget. Địa chỉ khác bị bỏ qua, để link lạ không lấy được mã phiên chat.

## API

| Phương thức | Đường dẫn | Chức năng |
|---|---|---|
| `POST` | `/api/chat` | Hỏi đáp, trả luồng SSE |
| `POST` | `/api/sessions` | Tạo phiên hội thoại ẩn danh |
| `GET` | `/api/sessions/{session_id}` | Lịch sử của một phiên |
| `GET` | `/api/documents` | Các văn bản đang áp dụng |
| `GET` | `/health` | Trạng thái API và cơ sở dữ liệu |
| `POST` | `/api/admin/login` | Đăng nhập, nhận JWT |
| `GET` | `/api/admin/me` | Tài khoản và vai trò đang đăng nhập |
| `GET` | `/api/admin/documents` | Danh sách văn bản cho quản trị |
| `PATCH` | `/api/admin/documents/{doc_id}` | Bật hoặc tắt một văn bản |
| `POST` | `/api/admin/reindex` | Dựng lại chỉ mục, không tính lại embedding |
| `GET` | `/api/admin/overview` | Số liệu tổng quan cho trang quản trị |
| `GET` | `/api/admin/logs` | Nhật ký hỏi đáp, có bộ lọc |
| `GET` | `/api/admin/logs/{message_id}` | Chi tiết và trace truy xuất của một lượt hỏi |
| `POST` | `/api/admin/playground/retrieve` | Thử truy xuất, không gọi LLM |
| `POST` | `/api/admin/playground/chat` | Thử sinh câu trả lời, tốn 1 lượt LLM, không lưu nhật ký |
| `POST` | `/api/admin/ingestion/preview` | Cắt thử một văn bản và so khác biệt, không ghi cơ sở dữ liệu |
| `GET`, `POST` | `/api/admin/ingestion/jobs` | Lịch sử job nạp; tạo job mới |
| `GET` | `/api/admin/ingestion/jobs/{job_id}` | Tiến độ một job |
| `POST` | `/api/admin/ingestion/jobs/{job_id}/cancel` | Hủy job |
| `GET` | `/api/admin/prompts` | Các phiên bản của hai prompt |
| `POST` | `/api/admin/prompts/{prompt_key}` | Lưu và bật bản mới |
| `POST` | `/api/admin/prompts/{prompt_key}/rollback/{version}` | Quay lại một bản cũ |
| `GET` | `/api/admin/chunks` | Danh sách chunk, có bộ lọc |
| `GET`, `PATCH` | `/api/admin/chunks/{chunk_id}` | Xem hoặc sửa một chunk (`#` trong mã phải viết là `%23`) |
| `GET` | `/api/admin/audit-logs` | Nhật ký kiểm toán |
| `POST` | `/api/admin/flywheel/export-golden` | Xuất mẫu câu hỏi từ một lượt hỏi thật |
| `GET` | `/api/admin/sessions/stats` | Thống kê phiên chat |
| `POST` | `/api/admin/sessions/cleanup` | Dọn phiên cũ, hỗ trợ `dry_run` |
| `GET` | `/api/admin/eval-reports` | Nội dung các báo cáo đánh giá |
| `GET`, `POST` | `/api/admin/users` | Danh sách tài khoản; tạo tài khoản |
| `PATCH` | `/api/admin/users/{username}` | Đổi vai trò, khóa hoặc mở khóa |
| `GET` | `/api/admin/system/health` | Thông số Runtime |

```bash
curl -N http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Điểm chữ B+ quy đổi sang thang điểm 4 là bao nhiêu?"}'
```

Các sự kiện trả về theo thứ tự `meta` → `delta` (nhiều lần) → `sources` → `done`, hoặc `error` nếu có lỗi. Gửi kèm `session_id` lấy từ `meta` để hỏi nối tiếp.

## Cấu trúc thư mục

```
├── src/rag/
│   ├── retrieval/       Tìm kiếm vector, BM25, RRF, bộ lọc hiệu lực
│   ├── generation/      Prompt, ngưỡng, gọi LLM, kiểm tra trích dẫn
│   ├── ingestion/       Đọc file, làm sạch, cắt chunk, xem trước (dùng chung với scripts/)
│   ├── api/             FastAPI: chat, phiên, quản trị, job nạp chạy nền
│   └── ui/              Lõi dùng chung của giao diện Streamlit
├── frontend/            Chat widget React, giao diện chính cho sinh viên
├── admin-frontend/      RAG Ops Console React, giao diện quản trị chính
├── ui/                  Streamlit: chat dự phòng, trang quản trị cũ
├── prompts/             Prompt hệ thống và prompt viết lại câu hỏi
├── db/migrations/       Schema PostgreSQL, SQL đánh số
├── dataset_processed/   Văn bản OCR, văn bản sạch, bảng chép tay, metadata
├── eval/                Bộ câu hỏi và công cụ đánh giá
├── scripts/             Cắt chunk, chạy hệ thống, sao lưu DB
├── tests/               Kiểm thử backend
└── docs/                Tài liệu kỹ thuật và báo cáo đo đạc
```

## Kiểm thử

```bash
uv run ruff check .
uv run pytest -q
npm --prefix frontend test
npm --prefix admin-frontend test
```

Test cần PostgreSQL tự bỏ qua khi không kết nối được. CI gồm ba job:

- **Backend:** Ruff và toàn bộ pytest trên PostgreSQL thật. Job lỗi nếu số test DB khác 91 hoặc có test bị bỏ qua.
- **`admin-frontend`:** chạy test và build trên Node 24.
- **Docker:** build image.

Test của `frontend/` hiện chỉ chạy ở máy phát triển. CI dùng vector giả nên không đo chất lượng tìm kiếm; phần đó được đo riêng bằng công cụ trong `eval/`.

## Giới hạn đã biết

- **Quy mô đánh giá.** Số liệu toàn trình là một lần chạy trên 50 câu, chưa lặp lại để đo độ dao động. Đánh giá hội thoại nhiều lượt mới chạy [3/10 lượt](docs/eval/eval_multiturn_api.md).
- **Phụ thuộc LLM bên ngoài.** Độ trễ và khả năng trả lời phụ thuộc API; gói Gemini miễn phí lúc đo giới hạn 20 request/ngày/model.
- **Từ chối nhầm.** `q010` bị từ chối vì đoạn quy chế chính không vào top 5, còn LLM quá thận trọng với đoạn liên quan đã tìm được.
- **Thiếu văn bản nguồn.** Kho chưa có quy định riêng về đánh giá kết quả học phần, nên chatbot từ chối câu hỏi về thủ tục phúc khảo (`q002`).
- **Bảng OCR nhiễu.** Một số bảng chưa được chép tay hay sửa lại trong console. Câu trả lời dùng các bảng này kèm lời nhắc đối chiếu PDF gốc.
- **PDF quét ảnh phải OCR trước.** Console chỉ nhận PDF có lớp chữ, TXT và MD.
- **Chưa nên nạp đè 13 văn bản gốc qua console.** Bảng chép tay (`manual_tables/`) và danh sách sửa lỗi OCR chỉ được ghép khi chạy `scripts/chunk.py`; nạp đè qua console sẽ thay chunk hiện có bằng bản thiếu các phần này.
- **Quy mô một máy.** bge-m3 chạy trên CPU và mỗi tiến trình API giữ một bản riêng trong RAM, nên máy ít RAM chỉ nên chạy một tiến trình. Khi quá tải, API từ chối bớt thay vì xếp hàng mãi: mặc định tối đa 8 chat đồng thời (`MAX_CONCURRENT_CHATS`), chờ nhúng câu hỏi tối đa 30 giây (`EMBED_TIMEOUT_S`). Trả lời chậm hơn trong lúc có job nạp đang chạy.
- **Chạy nhiều tiến trình.** Chỉ mục BM25 và prompt tự đồng bộ giữa các tiến trình, chậm nhất khoảng 30 giây. Bộ đếm tần suất cần `REDIS_URL` để dùng chung.
- **Giới hạn tần suất theo IP sau proxy.** Uvicorn đã bật sẵn `--proxy-headers` nhưng mặc định chỉ tin proxy ở máy cục bộ (`127.0.0.1`, `::1`). Proxy ở container hoặc máy khác thì phải thêm `--forwarded-allow-ips` với địa chỉ của proxy, nếu không mọi người dùng bị tính chung một IP. Giao diện Streamlit trong Docker Compose cũng gọi API từ một IP duy nhất, nên mọi sinh viên dùng nó chia chung hạn mức chat (mặc định 10 câu mỗi phút).
- **Dọn phiên chat còn làm bằng tay** trong console, chưa có lịch tự động.

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [Mục lục tài liệu](docs/README.md) | Toàn bộ tài liệu kỹ thuật và báo cáo |
| [Hướng dẫn phát triển](docs/development.md) | Chạy từng dịch vụ, Docker Compose, tái tạo dữ liệu và số đo, CI |
| [Vận hành PostgreSQL](docs/db_operations.md) | Migration, sao lưu, khôi phục, kiểm tra |
| [Tiến độ](docs/tien-do-du-an.md) | Nhật ký theo từng giai đoạn |

## Tác giả

**Lê Thành Tuyên**

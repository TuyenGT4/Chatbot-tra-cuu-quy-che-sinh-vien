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

Hai câu còn lại bị LLM từ chối nhầm. Một câu nữa (`q040`) có đáp án nằm ngoài phạm vi tìm kiếm mặc định nên được báo cáo riêng. p95 cao do 5 câu chờ API LLM lâu, trong khi truy xuất của các câu đó vẫn chỉ mất 0,3–0,4 s.

**So sánh cách truy xuất** trên 40 câu trong phạm vi:

| Cấu hình | Recall@5 | Hit@5 | MRR@5 | Trễ p50 |
|---|---|---|---|---|
| Vector (bge-m3) | 0,824 | 0,900 | 0,827 | 358 ms |
| BM25 | 0,720 | 0,900 | 0,776 | 350 ms |
| **Hybrid (RRF)** | **0,917** | **1,000** | **0,896** | 359 ms |

Báo cáo đầy đủ: [toàn trình](docs/eval/eval_e2e_v2.md) · [truy xuất](docs/eval/eval_retrieval_v2.md) · [đối chứng trên bộ 58 câu](docs/eval/eval_retrieval.md) · [chọn model LLM](docs/eval/spike_gemini_results.md) · [thực nghiệm cắt chunk](docs/eval/exp_chunking.md)

## Kiến trúc

```mermaid
flowchart TB
    SV([Sinh viên]) --> W["Chat widget<br/>React"]
    AD([Quản trị viên]) --> A["Trang quản trị<br/>Streamlit"]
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
| API | FastAPI, SSE, giới hạn tần suất theo IP (slowapi) |
| Truy xuất | `BAAI/bge-m3` (1024 chiều), BM25, underthesea, RRF |
| Dữ liệu | PostgreSQL 17 + pgvector, migration SQL có phiên bản |
| LLM | `gemini-3.5-flash`, tự chuyển sang `gemini-3.6-flash` hoặc endpoint chuẩn OpenAI khi lỗi 429, 5xx hay quá thời gian |
| Giao diện | React + Vite (sinh viên), Streamlit (quản trị và chat dự phòng) |
| Chất lượng mã | pytest, Vitest, Ruff, GitHub Actions |

### Dữ liệu

Kho gồm **13 văn bản** của EPU, được OCR, làm sạch rồi cắt thành **531 chunk** theo cấu trúc Chương → Điều → Khoản → Điểm. Tìm kiếm mặc định dùng **336 chunk**, bỏ qua mẫu biểu, văn bản không dành cho sinh viên và điều khoản đã bị sửa đổi.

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

| Địa chỉ | Nội dung |
|---|---|
| http://localhost:5173/demo.html | Trang demo có chat widget |
| http://localhost:8502 | Trang quản trị |
| http://localhost:8501 | Giao diện chat dự phòng |
| http://127.0.0.1:8000/docs | Tài liệu API (Swagger UI) |

Log nằm trong `logs/`. Dừng hệ thống bằng `bash scripts/stop_all.sh`; PostgreSQL vẫn chạy và dữ liệu được giữ nguyên.

Muốn chạy từng dịch vụ hoặc đóng gói API bằng Docker Compose, xem [hướng dẫn phát triển](docs/development.md).

### Nhúng vào website

```html
<script src="https://dia-chi-widget/embed.js" data-api-base="https://dia-chi-api"></script>
```

Widget chạy trong iframe nên không ảnh hưởng CSS của trang. Địa chỉ phục vụ widget phải có trong biến `CORS_ORIGINS` của API.

## API

| Phương thức | Đường dẫn | Chức năng |
|---|---|---|
| `POST` | `/api/chat` | Hỏi đáp, trả luồng SSE |
| `POST` | `/api/sessions` | Tạo phiên hội thoại ẩn danh |
| `GET` | `/api/sessions/{session_id}` | Lịch sử của một phiên |
| `GET` | `/api/documents` | Các văn bản đang áp dụng |
| `GET` | `/health` | Trạng thái API và cơ sở dữ liệu |
| `POST` | `/api/admin/login` | Đăng nhập, nhận JWT |
| `GET` | `/api/admin/documents` | Danh sách văn bản cho quản trị |
| `PATCH` | `/api/admin/documents/{doc_id}` | Bật hoặc tắt một văn bản |
| `POST` | `/api/admin/reindex` | Dựng lại chỉ mục, không tính lại embedding |
| `GET` | `/api/admin/logs` | Nhật ký hỏi đáp |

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
│   ├── api/             FastAPI: chat, phiên, quản trị
│   └── ui/              Lõi dùng chung của giao diện Streamlit
├── frontend/            Chat widget React, giao diện chính cho sinh viên
├── ui/                  Streamlit: trang quản trị, chat dự phòng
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
```

Test cần PostgreSQL tự bỏ qua khi không kết nối được. CI chạy Ruff, toàn bộ pytest trên PostgreSQL thật và build Docker image. CI dùng vector giả nên không đo chất lượng tìm kiếm; phần đó được đo riêng bằng công cụ trong `eval/`.

## Giới hạn đã biết

- **Quy mô đánh giá.** Số liệu toàn trình là một lần chạy trên 50 câu, chưa lặp lại để đo độ dao động. Đánh giá hội thoại nhiều lượt mới chạy [3/10 lượt](docs/eval/eval_multiturn_api.md).
- **Phụ thuộc LLM bên ngoài.** Độ trễ và khả năng trả lời phụ thuộc API; gói Gemini miễn phí lúc đo giới hạn 20 request/ngày/model.
- **Từ chối nhầm.** Một số câu bị từ chối dù đã tìm đúng đoạn quy chế, ví dụ `q002` trong báo cáo toàn trình.
- **Bảng OCR nhiễu.** Một số bảng chưa được chép tay. Câu trả lời dùng các bảng này kèm lời nhắc đối chiếu PDF gốc.
- **Một tiến trình.** Chỉ mục BM25, bộ đếm tần suất và khóa quản trị nằm trong RAM nên API chỉ nên chạy một worker.
- **Chưa sẵn sàng cho tải lớn.** Bước nhúng câu hỏi chạy trên CPU, chưa có timeout, chưa giới hạn số chat đồng thời và chưa tự dọn phiên cũ. Nếu đặt sau reverse proxy, cần chạy `uvicorn --proxy-headers` để giới hạn tần suất đúng theo IP.

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [Mục lục tài liệu](docs/README.md) | Toàn bộ tài liệu kỹ thuật và báo cáo |
| [Hướng dẫn phát triển](docs/development.md) | Chạy từng dịch vụ, Docker Compose, tái tạo dữ liệu và số đo, CI |
| [Vận hành PostgreSQL](docs/db_operations.md) | Migration, sao lưu, khôi phục, kiểm tra |
| [Tiến độ](docs/tien-do-du-an.md) | Nhật ký theo từng giai đoạn |

## Tác giả

**Lê Thành Tuyên**

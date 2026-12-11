# Chatbot RAG tra cứu quy chế sinh viên EPU

Đồ án tốt nghiệp: chatbot tiếng Việt trả lời câu hỏi về quy chế đào tạo, học vụ, rèn luyện, học bổng, học phí
và thủ tục của sinh viên Trường Đại học Điện lực (EPU). Hệ thống dùng RAG (Retrieval-Augmented Generation):
truy xuất đoạn quy chế liên quan rồi mới cho LLM sinh câu trả lời, **luôn kèm trích dẫn nguồn** và **từ chối
khi không có căn cứ** thay vì đoán.

## 1. Bài toán và dữ liệu

| | |
|---|---|
| Kho tài liệu | 12 văn bản quy chế EPU còn hiệu lực dành cho sinh viên (từ PDF gốc, OCR và làm sạch có kiểm soát) |
| Chunk | 531 chunk, cắt theo cấu trúc pháp lý Chương → Điều → Khoản → Điểm |
| Chunk tìm kiếm mặc định | 336 (`tim_kiem_mac_dinh = true`): loại mẫu biểu, văn bản không dành cho sinh viên, điều khoản đã bị sửa đổi |
| Embedding | `BAAI/bge-m3` (1024 chiều, cosine) lưu trong PostgreSQL + pgvector (HNSW) |
| LLM | `gemini-3.5-flash`, `thinking_level=minimal`; dự phòng `gemini-3.6-flash` hoặc OpenRouter (chuẩn OpenAI) |

Quy tắc dữ liệu và chống bịa đặt: [RULES.md](RULES.md). Nội dung quy chế chỉ đến từ kho dữ liệu, không nằm
trong mã nguồn hay test (test chỉ dùng dữ liệu đánh dấu `[MOCK]`).

## 2. Kiến trúc và luồng dữ liệu

```mermaid
flowchart LR
    SV[Sinh viên] --> UI[Streamlit chat_app.py :8501]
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
ui/                   chat_app.py, admin_app.py (Streamlit)
prompts/              system_prompt.md, query_rewrite.md
db/schema.sql         schema PostgreSQL + pgvector
dataset_processed/    chunks.jsonl và dữ liệu đã xử lý
eval/                 golden set, đo truy xuất, đánh giá toàn trình
docs/                 tiến độ, báo cáo đo đạc
```

## 3. Kết quả thực nghiệm

### 3.1 Chọn model LLM ([docs/spike_gemini_results.md](docs/spike_gemini_results.md))

Prompt 6 chunk thật (2016 token), mỗi cấu hình chạy 3 lần ở chế độ streaming, số liệu là trung vị.

| Model | thinking | TTFT | Tổng | Nhận xét |
|---|---|---|---|---|
| gemini-3.5-flash-lite | minimal | 1,22 s | 1,31 s | Từ chối sai dù ngữ cảnh đủ |
| gemini-3.5-flash | mặc định | 7,43–7,58 s | 9,35–9,73 s | Tốt nhưng chậm |
| **gemini-3.5-flash** | **minimal** | **0,87 s** | **3,34 s** | **Chọn làm model chính** |
| gemini-3.6-flash | minimal | 0,92 s | 2,68 s | Dự phòng (đã gặp 429) |

### 3.2 Truy xuất ([docs/eval_retrieval.md](docs/eval_retrieval.md), [docs/eval_retrieval_v2.md](docs/eval_retrieval_v2.md))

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

### 3.3 Toàn trình ([docs/eval_e2e_v2.md](docs/eval_e2e_v2.md))

> **SƠ BỘ: mới chạy tập test (15/50 câu)** bằng `gemini-3.5-flash` thuần (không dùng model dự phòng). Tập dev
> (35 câu) sẽ chạy tiếp theo hạn mức 20 request/ngày của gói miễn phí. Số liệu dưới đây sẽ thay đổi khi đủ bộ.

| Chỉ số (tập test) | Kết quả |
|---|---|
| Câu trong phạm vi được trả lời, trích dẫn hợp lệ | 10/11 (90,9%); 1 câu bị Lớp 2 từ chối nhầm |
| Câu ngoài phạm vi từ chối đúng | 3/3 (Lớp 1: 1, Lớp 2: 2) |
| Trích dẫn nằm trong ngữ cảnh truy xuất | 16/16 |
| Trích dẫn trỏ tới chunk kỳ vọng | 10/10 câu |
| Chunk bẫy QĐ 331 lọt vào ngữ cảnh | 0/3 câu |
| TTFT p50 / p95 | 1,65 s / 6,00 s |
| Tổng thời gian p50 / p95 | 3,45 s / 7,41 s |

Phương pháp, độ nhạy ngưỡng (0,50 / 0,55 / 0,57) và chi tiết từng câu nằm trong báo cáo. Đối chiếu số liệu
trong câu trả lời với ngữ cảnh chỉ là kiểm tra heuristic.

## 4. Cài đặt và chạy

Yêu cầu: Python ≥ 3.12, [uv](https://docs.astral.sh/uv/), Docker, khoảng 2 GB đĩa cho model bge-m3.

```bash
uv sync
cp .env.example .env   # điền GEMINI_API_KEY, POSTGRES_*, JWT_SECRET (chuỗi ngẫu nhiên dài)
```

Các lệnh dưới đây chạy ở thư mục gốc repo; mỗi lệnh dài (API, giao diện) chạy trong một terminal riêng.

1. Khởi động PostgreSQL + pgvector (container `rag_postgres`, kiểm tra `healthy`):

```bash
docker compose up -d
```

2. Nạp schema và embedding 531 chunk (idempotent; lần đầu tải bge-m3 khoảng 2 GB):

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

5. Chạy giao diện chat sinh viên (cổng 8501, biến `API_BASE_URL` mặc định `http://127.0.0.1:8000`):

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

- Mới đo toàn trình trên 15/50 câu (tập test); tập dev chờ hạn mức Gemini (20 request/ngày/model, gói miễn phí).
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

[docs/tien-do-du-an.md](docs/tien-do-du-an.md) (tiến độ từng giai đoạn) · [docs/embedding.md](docs/embedding.md) ·
[docs/gd3_trial_results.md](docs/gd3_trial_results.md) · [RULES.md](RULES.md)

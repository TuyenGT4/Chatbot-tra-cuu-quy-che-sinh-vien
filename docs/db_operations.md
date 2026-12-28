# Vận hành PostgreSQL: migration, sao lưu, kiểm tra

Các lệnh chạy ở thư mục gốc repo, container `rag_postgres` đang bật (`docker compose up -d db`).

## 1. Migration

Schema nằm ở `db/migrations/NNNN_ten.sql`. `rag.migrate` áp các file còn thiếu trong một giao dịch và ghi số, tên, checksum vào bảng `schema_migrations`.

```bash
PYTHONPATH=src uv run python -m rag.migrate status
```

```bash
PYTHONPATH=src uv run python -m rag.migrate up
```

- **Vì sao không dùng Alembic:** repo không có model SQLAlchemy để autogenerate, còn vector, HNSW và partial index đằng nào cũng phải viết SQL tay.
- **Thêm thay đổi:** tạo file số kế tiếp. Không sửa file đã áp, runner sẽ báo lệch checksum và dừng. Không viết `BEGIN`/`COMMIT` hay `CONCURRENTLY` trong file.
- **DB có từ trước:** `0001_baseline.sql` dùng `IF NOT EXISTS` nên không đổi gì trên DB cũ. Không cần bước đánh dấu riêng.
- **Quay lui:** không có migration ngược. Lỗi khi áp thì tự hoàn tác; muốn về trước khi áp thì khôi phục bản sao lưu.

| File | Nội dung |
|---|---|
| `0001_baseline` | Schema gốc, không còn phần seed `documents` |
| `0002_chunks_checks` | `n_chars`, `n_tokens`, `ocr_fixes` ≥ 0; `page_start <= page_end` (cho phép NULL) |
| `0003_chunks_documents_fk` | Bù `documents` còn thiếu, thêm khóa ngoại `chunks.doc_id`, kiểm tra lúc COMMIT |
| `0004_filter_partial_indexes` | Partial index `doc_id`, `chu_de`, `ap_dung` với `tim_kiem_mac_dinh`; bỏ index boolean cũ |
| `0005_admin_trace_and_analytics` | Cột `chat_messages.retrieval_trace` (Top-K và điểm từng chunk, NULL với lượt cũ); index theo thời gian cho tin nhắn của chatbot |
| `0006_chunk_governance_and_audit` | Cột `chunks.manual_override`, `manual_search_flag`, `updated_by` cho chunk admin sửa tay; bảng `admin_audit_logs` chỉ cho thêm dòng (trigger chặn sửa, xóa) |
| `0007_ingestion_prompts_rbac` | Bảng `ingestion_jobs` (hàng đợi và tiến độ nạp văn bản), `prompt_versions`, `system_metadata` (`bm25_index_version`); cột `admin_users.role`, `documents.managed_by`, `documents.source_file`, `chunks.source_search_flag` |

## 2. Nâng cấp DB đang có dữ liệu

```bash
bash scripts/db_backup.sh
```

```bash
PYTHONPATH=src uv run python -m rag.migrate up
```

```bash
PYTHONPATH=src uv run python -m rag.db_check --chunks dataset_processed/chunks.jsonl
```

**Migration `0006`:** áp xong phải khởi động lại API ngay bằng mã mới. Mã cũ không biết cột `manual_search_flag`, nên bật/tắt văn bản hoặc Reindex sẽ đè lên cờ tìm kiếm admin đã chọn. Ngược lại, mã mới cần `0006` mới chạy được trang quản trị và `rag.ingest`.

**Migration `0007`:** tài khoản đang có được đặt là `super_admin`; tài khoản thêm sau mặc định là `viewer`. Áp xong thì khởi động lại API bằng mã mới. Mã mới cần `0007`, nên áp migration trước rồi mới khởi động; thiếu migration thì API dừng ngay và nêu tên file còn thiếu.

Không cần nạp lại embedding. Nếu API đang giữ khóa bảng quá 10 giây, migration dừng và hoàn tác; dừng API rồi chạy lại.

## 3. Ingest

`rag.ingest` kiểm tra khóa bắt buộc (`chunk_id`, `doc_id`, `citation`, `text`), trùng `chunk_id` và độ khớp `COLUMNS` với bảng **trước** khi nạp model. Sau đó upsert `chunks` và tạo dòng `documents` còn thiếu trong cùng một giao dịch, rồi chạy `db_check`.

- Văn bản admin đã tắt vẫn bị ẩn sau khi nạp lại.
- Chunk admin đã sửa tay (`manual_override = TRUE`) được bỏ qua: không nhúng lại, không ghi đè. Muốn lấy lại bản trong file thì thêm `--force-override`; bản sửa tay được lưu vào `admin_audit_logs` trước khi bị thay.
- Cờ `tim_kiem_mac_dinh` = (`manual_search_flag` nếu đã sửa tay, không thì cờ trong `chunks.jsonl`) **và** văn bản đang bật. Vì vậy tắt rồi bật lại văn bản không làm mất lựa chọn của admin.
- Sửa tay chỉ nằm trong DB, không ghi ngược vào `chunks.jsonl`. Dựng lại DB từ file thì mất, nên cần giữ bản sao lưu.
- Văn bản nạp qua RAG Ops Console (`documents.managed_by = 'console'`) được bỏ qua, và `db_check` không so chúng với file. `--force-override` đưa văn bản có trong file về lại bản của file; chunk bị thay được lưu vào `admin_audit_logs`. Nội dung nạp qua console chỉ nằm trong DB nên cần có trong bản sao lưu.
- Khi nạp qua console, chunk đã sửa tay được giữ, trừ khi admin chọn ghi đè. Chunk sửa tay không còn trong bản mới thì bị tắt tìm kiếm (`manual_search_flag = FALSE`), nội dung vẫn giữ.
- Với văn bản do file quản lý và có trong file, chunk cũ không còn trong file bị tắt tìm kiếm, không bị xóa; `db_check` vẫn cảnh báo. Nếu là chunk sửa tay thì `manual_search_flag` cũng về `FALSE` và có dòng `chunk.ingest_search_off` trong `admin_audit_logs` (người thực hiện `cli`). Văn bản không có trong file thì giữ nguyên.
- Tắt văn bản ở trang quản trị sẽ ẩn mọi chunk của nó, kể cả chunk không còn trong file.
- API đang chạy so `bm25_index_version` mỗi 30 giây và tự dựng lại chỉ mục khi con số đổi. `rag.ingest`, reindex, sửa chunk, bật/tắt văn bản và nạp qua console đều tăng số này.

`rag.db_check` chỉ đọc, thoát mã 1 khi: còn migration chưa áp, `COLUMNS` lệch bảng, bảng trống, có embedding NULL, `doc_id` thiếu trong `documents`, chunk của văn bản đã tắt vẫn tìm được, hoặc (khi có `--chunks`) thiếu chunk so với file.

## 4. Sao lưu và khôi phục

Nên sao lưu trước khi dọn phiên chat ở RAG Ops Console: phiên đã xóa không khôi phục được, kể cả nhật ký và số liệu Tổng quan của nó.

`db_backup.sh` ghi `backups/<db>_<thời gian>.dump`. File chứa cả nội dung chat và băm mật khẩu admin nên nằm trong `.gitignore`, quyền 600.

`db_restore.sh` chỉ khôi phục vào DB **mới**, dừng nếu tên đã tồn tại:

```bash
bash scripts/db_restore.sh backups/<file>.dump rag_restore
```

```bash
POSTGRES_DB=rag_restore PYTHONPATH=src uv run python -m rag.db_check
```

Kiểm tra xong, đổi `POSTGRES_DB` trong `.env` sang tên mới rồi khởi động lại API.

## 5. Kế hoạch truy vấn

```bash
docker exec -i rag_postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -P pager=off' < db/explain_filters.sql
```

Đo ngày 2026-12-25 trên bản sao của DB thật (531 chunk):

- **Bộ lọc mặc định:** vẫn quét tuần tự, khoảng 2 ms gồm cả tính cosine. 336/531 dòng thỏa điều kiện nên partial index không giúp gì.
- **Lọc `doc_id`, `chu_de`, `ap_dung`:** dùng đúng partial index tương ứng, dưới 0,06 ms. Trước đó 0,07 đến 0,3 ms, nên lợi ích hiện tại rất nhỏ và chỉ đáng kể khi kho lớn hơn. API hiện chưa truyền các bộ lọc này.
- **HNSW (4,2 MB):** không được dùng, vì `vector_search` cố ý quét chính xác. Giữ lại cho lúc kho lớn hơn.

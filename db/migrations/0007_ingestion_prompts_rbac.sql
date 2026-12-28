-- 0007: nạp văn bản từ trang quản trị, prompt có phiên bản, phân quyền và phiên bản chỉ mục BM25. Chỉ thêm, không sửa
-- dữ liệu cũ; API bản trước vẫn chạy được trên schema này.

-- Việc nạp văn bản chạy nền. payload_json giữ nguyên văn đầu vào để chạy lại được sau khi API khởi động lại và để tra
-- cứu nguồn của văn bản nạp qua giao diện; API không trả cột này ra ngoài.
CREATE TABLE ingestion_jobs (
    job_id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    doc_id               TEXT NOT NULL,         -- không có khóa ngoại: văn bản mới chỉ có trong documents khi job xong
    status               TEXT NOT NULL DEFAULT 'queued'
                         CHECK (status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')),
    progress_current     INTEGER NOT NULL DEFAULT 0,
    progress_total       INTEGER NOT NULL DEFAULT 0,
    payload_json         JSONB NOT NULL,
    payload_summary_json JSONB NOT NULL,
    result_summary_json  JSONB,
    error_message        TEXT,
    cancel_requested     BOOLEAN NOT NULL DEFAULT FALSE,
    created_by           TEXT NOT NULL,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    started_at           TIMESTAMPTZ,
    finished_at          TIMESTAMPTZ,
    CONSTRAINT ingestion_jobs_progress CHECK (progress_current >= 0 AND progress_current <= progress_total)
);
CREATE INDEX ingestion_jobs_created_idx ON ingestion_jobs (created_at DESC);
-- Chỉ một job chạy tại một thời điểm; mỗi văn bản chỉ có một job đang chờ hoặc đang chạy.
CREATE UNIQUE INDEX ingestion_jobs_one_running ON ingestion_jobs ((TRUE)) WHERE status = 'running';
CREATE UNIQUE INDEX ingestion_jobs_one_open_per_doc ON ingestion_jobs (doc_id) WHERE status IN ('queued', 'running');

-- Nội dung một phiên bản không đổi sau khi tạo; quay lại bản cũ là bật lại bản đó.
CREATE TABLE prompt_versions (
    id          BIGSERIAL PRIMARY KEY,
    prompt_key  TEXT NOT NULL CHECK (prompt_key IN ('system_prompt', 'query_rewrite')),
    version     INTEGER NOT NULL CHECK (version >= 1),
    content     TEXT NOT NULL,
    change_note TEXT NOT NULL,
    is_active   BOOLEAN NOT NULL DEFAULT FALSE,
    created_by  TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (prompt_key, version)
);
CREATE UNIQUE INDEX prompt_versions_one_active ON prompt_versions (prompt_key) WHERE is_active;

-- Tài khoản đã có nhận quyền cao nhất như trước nay; dòng thêm sau mà không ghi rõ quyền thì chỉ được xem.
-- (is_active đã có từ 0001.)
ALTER TABLE admin_users
    ADD COLUMN role TEXT NOT NULL DEFAULT 'super_admin'
        CONSTRAINT admin_users_role_check CHECK (role IN ('viewer', 'editor', 'super_admin'));
ALTER TABLE admin_users ALTER COLUMN role SET DEFAULT 'viewer';

-- Bộ đếm của hệ thống. bm25_index_version tăng trong cùng giao dịch với mỗi thay đổi làm chỉ mục BM25 khác đi.
CREATE TABLE system_metadata (
    key        TEXT PRIMARY KEY,
    value      BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
INSERT INTO system_metadata (key, value) VALUES ('bm25_index_version', 1);

-- managed_by = 'console': nội dung do trang quản trị nạp, rag.ingest không ghi đè bằng chunks.jsonl.
ALTER TABLE documents
    ADD COLUMN managed_by  TEXT NOT NULL DEFAULT 'file'
        CONSTRAINT documents_managed_by_check CHECK (managed_by IN ('file', 'console')),
    ADD COLUMN source_file TEXT;

-- Cờ tìm kiếm gốc của chunk nạp qua giao diện (chunk từ chunks.jsonl: NULL, cờ gốc nằm trong file).
-- Cờ thực tế = COALESCE(manual_search_flag, source_search_flag, cờ trong file) VÀ documents.is_active.
ALTER TABLE chunks ADD COLUMN source_search_flag BOOLEAN;

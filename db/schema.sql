-- Schema cho kho quy chế RAG: pgvector + metadata trích dẫn.
-- Chạy sau khi đã bật extension trên PostgreSQL có cài pgvector.
-- bge-m3 sinh vector 1024 chiều (cosine). Giữ nguyên tên trường theo chunks.jsonl (RULES.md §2).

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id          TEXT PRIMARY KEY,
    doc_id            TEXT NOT NULL,
    so_hieu           TEXT,
    doc_title         TEXT,
    nam               INTEGER,
    chu_de            TEXT,
    doi_tuong         TEXT,
    hieu_luc          TEXT,
    bi_sua_doi_boi    TEXT,
    ngay_ban_hanh     DATE,
    effective_date    DATE,
    ap_dung           TEXT,               -- phạm vi/thời điểm áp dụng (khóa, học kỳ...), từ metadata.json
    phan              TEXT,
    chuong            TEXT,
    muc               TEXT,
    article           TEXT,
    article_title     TEXT,
    khoan             TEXT,
    part_label        TEXT,
    page              TEXT,
    page_start        INTEGER,
    page_end          INTEGER,
    citation          TEXT NOT NULL,
    content           TEXT NOT NULL,      -- = trường 'text' trong chunks.jsonl (text là từ khóa SQL)
    n_chars           INTEGER,
    n_tokens          INTEGER,
    char_start        INTEGER,
    char_end          INTEGER,
    loai_noi_dung     TEXT,
    tim_kiem_mac_dinh BOOLEAN NOT NULL DEFAULT TRUE,
    ocr_corrected     BOOLEAN NOT NULL DEFAULT FALSE,
    ocr_noisy_table   BOOLEAN NOT NULL DEFAULT FALSE,
    ocr_fixes         INTEGER NOT NULL DEFAULT 0,
    embedding         vector(1024) NOT NULL,
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Truy vấn mặc định lọc tim_kiem_mac_dinh = TRUE (bỏ mẫu biểu / văn bản không dành cho SV /
-- điều khoản đã bị sửa đổi) — RULES.md §2.
CREATE INDEX IF NOT EXISTS chunks_tim_kiem_idx ON chunks (tim_kiem_mac_dinh);
CREATE INDEX IF NOT EXISTS chunks_doc_id_idx ON chunks (doc_id);

-- Vector index cho tìm kiếm ngữ nghĩa theo cosine (HNSW). Tạo sau khi đã nạp dữ liệu để build nhanh hơn.
CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw
    ON chunks USING hnsw (embedding vector_cosine_ops);

-- ===================== GĐ4: văn bản, phiên chat, tài khoản admin =====================
-- Chỉ dùng CREATE ... IF NOT EXISTS: chạy lại nhiều lần không ảnh hưởng bảng `chunks` đã nạp.

-- Danh mục văn bản quy chế (GĐ5 admin quản lý). Một dòng cho mỗi doc_id trong `chunks`.
CREATE TABLE IF NOT EXISTS documents (
    doc_id         TEXT PRIMARY KEY,
    so_hieu        TEXT,
    doc_title      TEXT,
    chu_de         TEXT,
    ap_dung        TEXT,
    effective_date DATE,
    is_active      BOOLEAN NOT NULL DEFAULT TRUE,   -- FALSE = ẩn khỏi danh sách công khai
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Đồng bộ ban đầu từ `chunks` (idempotent: không ghi đè dòng đã có, kể cả khi admin đã sửa).
INSERT INTO documents (doc_id, so_hieu, doc_title, chu_de, ap_dung, effective_date, is_active)
SELECT doc_id, max(so_hieu), max(doc_title), max(chu_de), max(ap_dung), max(effective_date),
       bool_or(tim_kiem_mac_dinh)
FROM chunks
GROUP BY doc_id
ON CONFLICT (doc_id) DO NOTHING;

-- Phiên hội thoại ẩn danh: id UUID ngẫu nhiên đóng vai trò mã truy cập; không lưu IP hay danh tính.
CREATE TABLE IF NOT EXISTS chat_sessions (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_active_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id                  BIGSERIAL PRIMARY KEY,
    session_id          UUID NOT NULL REFERENCES chat_sessions (id) ON DELETE CASCADE,
    role                TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content             TEXT NOT NULL,
    standalone_question TEXT,               -- câu hỏi đã viết lại độc lập (chỉ ở lượt user từ lượt 2)
    status              TEXT,               -- assistant: answered | refused_threshold | refused_llm | unverified | error
    sources             JSONB,              -- nguồn trích dẫn đã xác thực (chunk_id, citation, page, ap_dung, trích đoạn)
    warnings            JSONB,
    top_score           REAL,               -- dense_score cao nhất trong top-k (Lớp chặn 1)
    provider            TEXT,               -- model đã trả lời
    timings_ms          JSONB,              -- retrieve / ttft / llm / total
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS chat_messages_session_idx ON chat_messages (session_id, id);

-- Tài khoản quản trị (GĐ5). Chỉ lưu băm mật khẩu (argon2), không lưu mật khẩu thô; không tạo sẵn tài khoản nào.
CREATE TABLE IF NOT EXISTS admin_users (
    id            SERIAL PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_login_at TIMESTAMPTZ
);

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

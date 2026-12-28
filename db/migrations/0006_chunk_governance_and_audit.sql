-- 0006: admin sửa từng chunk (rag.ingest và re-index không ghi đè) và nhật ký kiểm toán của trang quản trị.
-- `updated_at` đã có từ 0001 nên không thêm lại.
-- manual_search_flag: lựa chọn của admin cho cờ tìm kiếm KHI văn bản đang bật. Cờ thực tế `tim_kiem_mac_dinh`
-- = COALESCE(manual_search_flag, cờ trong chunks.jsonl) VÀ documents.is_active, nên tắt rồi bật lại văn bản không
-- làm mất lựa chọn này. Hai cột luôn đi cùng nhau.
ALTER TABLE chunks
    ADD COLUMN manual_override    BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN manual_search_flag BOOLEAN,
    ADD COLUMN updated_by         TEXT,
    ADD CONSTRAINT chunks_manual_flag_consistent CHECK (manual_override = (manual_search_flag IS NOT NULL));

CREATE TABLE admin_audit_logs (
    id             BIGSERIAL PRIMARY KEY,
    admin_username TEXT NOT NULL,          -- 'cli' = thao tác từ dòng lệnh (rag.ingest --force-override)
    action         TEXT NOT NULL,          -- document.set_active | index.reindex | chunk.update | ...
    target_type    TEXT NOT NULL,          -- document | index | chunk | session
    target_id      TEXT,                   -- NULL = thao tác trên nhiều đối tượng
    before_json    JSONB,                  -- chunk: đủ nội dung và metadata, không có vector
    after_json     JSONB,
    ip_address     TEXT,                   -- IP của admin; phiên chat của sinh viên vẫn không lưu IP
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX admin_audit_logs_created_idx ON admin_audit_logs (created_at DESC);
CREATE INDEX admin_audit_logs_target_idx ON admin_audit_logs (target_type, target_id);

-- Nhật ký chỉ thêm, không sửa, không xóa.
CREATE FUNCTION admin_audit_logs_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'admin_audit_logs chỉ được thêm dòng mới';
END
$$;
CREATE TRIGGER admin_audit_logs_no_change BEFORE UPDATE OR DELETE OR TRUNCATE ON admin_audit_logs
    FOR EACH STATEMENT EXECUTE FUNCTION admin_audit_logs_immutable();

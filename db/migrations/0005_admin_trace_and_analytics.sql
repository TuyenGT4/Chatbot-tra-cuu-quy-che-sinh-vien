-- 0005: phục vụ trang quản trị (tổng quan, nhật ký, chi tiết từng lượt hỏi).
-- retrieval_trace (dòng assistant): ngưỡng, lý do viết lại câu hỏi, provider chính và Top-K chunk kèm điểm/thứ hạng
-- của lượt đó. Không lưu toàn văn chunk (đọc lại từ `chunks`). NULL = lượt cũ hoặc chưa chạy xong bước truy xuất.
ALTER TABLE chat_messages ADD COLUMN IF NOT EXISTS retrieval_trace JSONB;

-- Thống kê và nhật ký luôn lọc role = 'assistant' theo khoảng thời gian.
CREATE INDEX IF NOT EXISTS chat_messages_assistant_created_idx
    ON chat_messages (created_at) WHERE role = 'assistant';

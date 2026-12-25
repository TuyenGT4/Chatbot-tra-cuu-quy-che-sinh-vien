-- 0003: khóa ngoại chunks.doc_id -> documents.doc_id.
-- Bù các văn bản còn thiếu trước khi thêm khóa (DB trống: không làm gì; dòng đã có, kể cả admin đã sửa, giữ nguyên).
INSERT INTO documents (doc_id, so_hieu, doc_title, chu_de, ap_dung, effective_date, is_active)
SELECT doc_id, max(so_hieu), max(doc_title), max(chu_de), max(ap_dung), max(effective_date),
       bool_or(tim_kiem_mac_dinh)
FROM chunks
GROUP BY doc_id
ON CONFLICT (doc_id) DO NOTHING;

-- DEFERRABLE INITIALLY DEFERRED: chỉ kiểm tra lúc COMMIT, nên rag.ingest vẫn nạp `chunks` trước rồi tạo
-- `documents` sau, miễn là trong cùng một giao dịch.
ALTER TABLE chunks
    ADD CONSTRAINT chunks_doc_id_fkey FOREIGN KEY (doc_id) REFERENCES documents (doc_id)
    DEFERRABLE INITIALLY DEFERRED;

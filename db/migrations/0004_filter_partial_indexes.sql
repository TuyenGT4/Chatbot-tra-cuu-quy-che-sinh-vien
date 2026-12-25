-- 0004: partial index khớp RetrievalFilter.to_sql(): `tim_kiem_mac_dinh = TRUE` luôn có, thêm tùy chọn
-- doc_id / chu_de / ap_dung = ANY(...). Kiểm chứng bằng db/explain_filters.sql.
-- Không tạo index ghép: bộ lọc có thể dùng từng cột riêng lẻ, và trong dữ liệu mỗi doc_id chỉ có một chu_de/ap_dung.
CREATE INDEX chunks_active_doc_id_idx ON chunks (doc_id) WHERE tim_kiem_mac_dinh;
CREATE INDEX chunks_active_chu_de_idx ON chunks (chu_de) WHERE tim_kiem_mac_dinh;
CREATE INDEX chunks_active_ap_dung_idx ON chunks (ap_dung) WHERE tim_kiem_mac_dinh;

-- Index trên riêng cột boolean không còn tác dụng: 336/531 dòng là TRUE nên lọc mặc định luôn quét tuần tự.
-- Giữ chunks_doc_id_idx (không điều kiện) cho JOIN documents và khóa ngoại.
DROP INDEX IF EXISTS chunks_tim_kiem_idx;

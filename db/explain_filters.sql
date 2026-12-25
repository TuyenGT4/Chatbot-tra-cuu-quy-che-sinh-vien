-- Kiểm chứng kế hoạch truy vấn của RetrievalFilter.to_sql() trên DB thật. Chỉ đọc (ANALYZE ở đây chỉ chạy SELECT).
-- Chạy: docker exec -i rag_postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -P pager=off' < db/explain_filters.sql
SET default_transaction_read_only = on;

-- Lấy giá trị lọc và vector truy vấn từ chính DB, không cần nạp model.
SELECT doc_id, chu_de, ap_dung FROM chunks WHERE tim_kiem_mac_dinh ORDER BY chunk_id LIMIT 1 \gset

\echo '== 1. Mặc định (vector_search): mong đợi Seq Scan, vì khoảng 63% số dòng thỏa điều kiện'
EXPLAIN (ANALYZE, BUFFERS)
WITH cand AS MATERIALIZED (SELECT chunk_id, embedding FROM chunks WHERE tim_kiem_mac_dinh = TRUE)
SELECT chunk_id FROM cand ORDER BY embedding <=> (SELECT embedding FROM chunks ORDER BY chunk_id LIMIT 1), chunk_id LIMIT 20;

\echo '== 2. Lọc doc_id: mong đợi chunks_active_doc_id_idx'
EXPLAIN (ANALYZE, BUFFERS)
SELECT chunk_id, embedding FROM chunks WHERE tim_kiem_mac_dinh = TRUE AND doc_id = ANY(ARRAY[:'doc_id']);

\echo '== 3. Lọc chu_de: mong đợi chunks_active_chu_de_idx'
EXPLAIN (ANALYZE, BUFFERS)
SELECT chunk_id, embedding FROM chunks WHERE tim_kiem_mac_dinh = TRUE AND chu_de = ANY(ARRAY[:'chu_de']);

\echo '== 4. Lọc ap_dung: mong đợi chunks_active_ap_dung_idx'
EXPLAIN (ANALYZE, BUFFERS)
SELECT chunk_id, embedding FROM chunks WHERE tim_kiem_mac_dinh = TRUE AND ap_dung = ANY(ARRAY[:'ap_dung']);

\echo '== Số lần dùng từng index (tích lũy, chưa gồm các lệnh vừa chạy ở trên)'
SELECT indexrelname, idx_scan, pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes WHERE relname = 'chunks' ORDER BY indexrelname;

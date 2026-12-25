-- 0002: ràng buộc miền giá trị cho `chunks`. Cột NULL vẫn hợp lệ (CHECK trả NULL được coi là đạt).
ALTER TABLE chunks
    ADD CONSTRAINT chunks_n_chars_nonneg CHECK (n_chars >= 0),
    ADD CONSTRAINT chunks_n_tokens_nonneg CHECK (n_tokens >= 0),
    ADD CONSTRAINT chunks_ocr_fixes_nonneg CHECK (ocr_fixes >= 0),
    ADD CONSTRAINT chunks_page_range CHECK (page_start <= page_end);

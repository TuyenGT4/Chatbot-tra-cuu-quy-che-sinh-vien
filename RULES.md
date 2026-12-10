# PROJECT RULES: STUDENT REGULATION RAG CHATBOT

## 1. DATA INTEGRITY (CHỐNG BỊA ĐẶT DỮ LIỆU KHI CODE & LÀM SẠCH OCR)
- STRICT: KHÔNG BAO GIỜ tự bịa nội dung quy chế, số hiệu Quyết định (QĐ), ngày ban hành, số tín chỉ, mức học phí, mốc điểm, hoặc điều khoản phạt khi viết code, comment, hay unit test.
- NEVER hardcode câu trả lời quy chế trực tiếp vào mã nguồn (trừ các câu thông báo hệ thống như lỗi kết nối, không tìm thấy dữ liệu).
- READ-ONLY: Không chỉnh sửa, tóm tắt lại, hay tự ý chuẩn hóa câu chữ pháp lý trong `data/raw/` và `dataset_processed/ocr_text/`.
- OCR CLEANUP GUARDRAIL:
  - Không được tự suy luận hoặc khôi phục số liệu, mốc điểm (thang 10 / điểm chữ / thang 4), công thức tính, ngày ký viết tay, hoặc ô bảng bị vỡ OCR chỉ từ file `.txt`.
  - `dataset_processed/manual_tables/ocr_fixes.json` chỉ dùng cho lỗi dấu tiếng Việt rõ ràng về ngữ nghĩa từ vựng; tuyệt đối không thay đổi chữ số, mốc định lượng hoặc ký hiệu điều kiện.
  - Chỉ được tạo hoặc sửa bảng trong `dataset_processed/manual_tables/` khi người dùng cung cấp ảnh/PDF gốc để đối chiếu; mọi vị trí mờ/khó đọc bắt buộc ghi `[KHÔNG RÕ]`, tuyệt đối không đoán.
- Khi cần dữ liệu giả lập (mock data) để test pipeline, chỉ dùng văn bản đánh dấu rõ ràng như `[MOCK_DOC_01] Điều 1: Nội dung giả lập` và KHÔNG viết nội dung nghe giống quy chế thật.

## 2. RAG PIPELINE & CITATION (BẢO TOÀN SCHEMA & NGUỒN TRÍCH DẪN)
- ALWAYS giữ nguyên schema metadata hiện hành của `chunks.jsonl`, tối thiểu gồm: `chunk_id`, `doc_id` (slug văn bản), `so_hieu` (số QĐ), `doc_title`, `article`, `khoan`, `page`, `effective_date`, `ap_dung`, `hieu_luc`, `bi_sua_doi_boi`, `tim_kiem_mac_dinh`, `ocr_noisy_table`, và `citation`. Không tự ý đổi tên trường khi refactor.
- Khi viết code chunking, ưu tiên cắt theo cấu trúc văn bản pháp lý (`Chương -> Điều -> Khoản -> Điểm`) trong 1 pha theo ngưỡng token, không cắt ngang câu hoặc tách rời các điểm `a, b, c` khỏi câu dẫn làm mất ngữ cảnh điều kiện (ví dụ: mất chữ "không", "trừ trường hợp").
- Truy vấn mặc định PHẢI lọc `tim_kiem_mac_dinh = true` để tránh truy xuất nhầm mẫu biểu (`mau_bieu`), văn bản không dành cho sinh viên, hoặc điều khoản đã gắn `hieu_luc = bi_sua_doi`.
- Pipeline bắt buộc phải trả về cả `answer` và danh sách `sources` (trích dẫn chính xác đoạn văn bản gốc đã dùng).

## 3. RUNTIME ANTI-HALLUCINATION (NGUYÊN TẮC CHO SYSTEM PROMPT CỦA CHATBOT)
- Mọi prompt của chatbot phải được tách ra file riêng (ví dụ `prompts/system_prompt.md`), không viết chìm trong code logic.
- Prompt của chatbot PHẢI có các ràng buộc sau:
  1. Chỉ trả lời dựa trên ngữ cảnh (`context`) được truy xuất từ cơ sở dữ liệu quy chế.
  2. Nếu `context` không chứa thông tin hoặc thông tin không đủ để kết luận, BẮT BUỘC trả lời: `"Tôi không tìm thấy thông tin này trong các văn bản quy chế hiện có"` — tuyệt đối không dùng kiến thức nền để đoán.
  3. Mọi khẳng định về số liệu, điều kiện, quy trình đều phải kèm trích dẫn `[Số QĐ - Điều/Khoản]`.
  4. Không suy diễn quy chế mới từ quy chế cũ nếu không có văn bản sửa đổi bổ sung.
  5. Không khẳng định số liệu chi tiết từ các chunk đang gắn cờ `ocr_noisy_table = true` nếu nội dung bảng bị nhiễu; cần cảnh báo người dùng đối chiếu bản PDF gốc.

## 4. FALLBACK & THRESHOLD
- Thiết lập ngưỡng điểm liên quan (similarity threshold hoặc reranker score threshold nếu dùng Hybrid Search + Reranker) khi truy xuất.
- Nếu không có chunk nào đạt ngưỡng, bỏ qua bước gọi LLM sinh câu trả lời và trả thẳng thông báo không tìm thấy dữ liệu.

## 5. VERIFICATION (KIỂM ĐỊNH SAU KHI SỬA PIPELINE)
- Sau mỗi lần chỉnh sửa `scripts/chunk.py` hoặc `scripts/text_cleanup.py`, bắt buộc chạy lại pipeline tạo `chunks.jsonl` và chạy toàn bộ bộ test trong `tests/` để xác nhận không vi phạm giới hạn token, không trùng `chunk_id`, không cắt giữa câu và không lọt `mau_bieu` vào `tim_kiem_mac_dinh = true`.
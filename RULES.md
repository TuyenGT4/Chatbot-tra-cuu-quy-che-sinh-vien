# PROJECT RULES: STUDENT REGULATION RAG CHATBOT

## 1. DATA INTEGRITY (CHỐNG BỊA ĐẶT DỮ LIỆU KHI CODE)
- STRICT: KHÔNG BAO GIỜ tự bịa nội dung quy chế, số hiệu Quyết định (QĐ), ngày ban hành, số tín chỉ, mức học phí, hoặc điều khoản phạt khi viết code, comment, hay unit test.
- NEVER hardcode câu trả lời quy chế trực tiếp vào mã nguồn (trừ các câu thông báo hệ thống như lỗi kết nối, không tìm thấy dữ liệu).
- Thư mục `data/raw/` chứa văn bản QĐ gốc của trường là READ-ONLY. Không chỉnh sửa, tóm tắt lại, hay tự ý chuẩn hóa làm thay đổi câu chữ pháp lý bên trong.
- Khi cần dữ liệu giả lập (mock data) để test pipeline, chỉ dùng văn bản đánh dấu rõ ràng như `[MOCK_DOC_01] Điều 1: Nội dung giả lập` và KHÔNG viết nội dung nghe giống quy chế thật.

## 2. RAG PIPELINE & CITATION (BẢO TOÀN NGUỒN TRÍCH DẪN)
- ALWAYS giữ nguyên metadata bắt buộc cho mọi chunk: `doc_id` (số QĐ), `doc_title` (tên văn bản), `article` (Điều/Khoản), `page` (trang), và `effective_date` (ngày hiệu lực nếu có).
- Khi viết code chunking, ưu tiên cắt theo cấu trúc văn bản pháp lý (Chương -> Điều -> Khoản) thay vì cắt ngang câu làm mất ngữ cảnh điều kiện (ví dụ: mất chữ "không", "trừ trường hợp").
- Pipeline bắt buộc phải trả về cả `answer` và danh sách `sources` (trích dẫn chính xác đoạn văn bản gốc đã dùng).

## 3. RUNTIME ANTI-HALLUCINATION (NGUYÊN TẮC CHO SYSTEM PROMPT CỦA CHATBOT)
- Mọi prompt của chatbot phải được tách ra file riêng (ví dụ `prompts/system_prompt.md`), không viết chìm trong code logic.
- Prompt của chatbot PHẢI có các ràng buộc sau:
  1. Chỉ trả lời dựa trên ngữ cảnh (`context`) được truy xuất từ cơ sở dữ liệu quy chế.
  2. Nếu `context` không chứa thông tin hoặc thông tin không đủ để kết luận, BẮT BUỘC trả lời: "Tôi không tìm thấy thông tin này trong các văn bản quy chế hiện có" — tuyệt đối không dùng kiến thức nền để đoán.
  3. Mọi khẳng định về số liệu, điều kiện, quy trình đều phải kèm trích dẫn `[Số QĐ - Điều/Khoản]`.
  4. Không suy diễn quy chế mới từ quy chế cũ nếu không có văn bản sửa đổi bổ sung.

## 4. FALLBACK & THRESHOLD
- Thiết lập ngưỡng điểm tương đồng (similarity threshold) khi truy xuất. Nếu không có chunk nào đạt ngưỡng, bỏ qua bước gọi LLM sinh câu trả lời và trả thẳng thông báo không tìm thấy dữ liệu.
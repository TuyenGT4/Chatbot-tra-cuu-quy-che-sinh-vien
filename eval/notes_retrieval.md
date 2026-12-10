## Nhận xét (viết tay, 2026-12-10, trên nhãn nháp)

1. **Hybrid đạt tiêu chí GĐ2**: Recall@5 hybrid (0,90) cao hơn dense (0,85) và BM25 (0,80) trên toàn bộ câu trong phạm vi; Hit@5 0,96. Recall@1 hybrid thấp hơn dense một chút (0,58 so với 0,60): RRF đôi khi đẩy chunk khớp từ khóa lên hạng 1. GĐ3 vẫn đưa cả top-5 vào ngữ cảnh nên ảnh hưởng nhỏ; theo dõi lại sau khi nhãn được xác nhận.
2. **Hai câu trượt (q046, q047, về phòng CTSV)**: hybrid trả về `1314_2026_quy_che_ctsv#vb-d34-*` ("Các đơn vị, cá nhân phụ trách công tác sinh viên") và các mục khác của văn bản 71. Có thể đây là đáp án hợp lệ thay thế. **Cần người dùng đối chiếu** rồi bổ sung vào `expected_chunk_ids` nếu đúng.
3. **Ngưỡng dense_score chưa tách tốt câu ngoài phạm vi**: các câu "lương giảng viên" (0,63), "mật khẩu wifi" (0,56), "đội bóng đá" (0,56) vẫn có cosine cao vì gần chủ đề nhà trường. Câu trong phạm vi thấp nhất là 0,535, các câu còn lại ≥ 0,64.
   - Ngưỡng 0,45 hiện tại chỉ chặn 2/5 câu ngoài phạm vi ở tập test. Ngưỡng 0,63 tách gần hoàn hảo khi chọn trên toàn bộ dữ liệu, nhưng đó là khớp quá mức (overfit) trên 10 câu và sẽ chặn nhầm câu trong phạm vi thấp nhất (0,535).
   - Đề xuất GĐ3: nâng `SIMILARITY_THRESHOLD` lên khoảng 0,55–0,60 làm lớp chặn thứ nhất, và **bắt buộc** giữ lớp thứ hai là system prompt từ chối ("Tôi không tìm thấy thông tin này…") khi ngữ cảnh không chứa câu trả lời.
   - Chỉ có 10 câu ngoài phạm vi (5/tập), nên ước lượng ngưỡng còn rất dao động; cần thêm câu ngoài phạm vi "gần chủ đề" khi duyệt golden set.
4. **Độ trễ** khoảng 350 ms/câu, chủ yếu do nhúng câu hỏi bằng bge-m3 trên CPU; phần SQL và BM25 chỉ vài ms. Nếu cần nhanh hơn có thể cache embedding câu hỏi lặp lại (GĐ4).

# Phiếu duyệt golden set (GĐ2)

Đã duyệt: 58/58. Nhãn là ỨNG VIÊN do Claude gợi ý; hãy đối chiếu PDF gốc.

Cách duyệt: với mỗi câu, xem các chunk nhãn có thật sự chứa câu trả lời không, và các chunk ⬜ trong
top-5 có chunk nào cũng trả lời được không (nếu có thì thêm vào nhãn). Chỉ cần báo lại theo dạng:
`q001 đúng`, `q046 thêm <chunk_id>`, `q020 bỏ <chunk_id>`, `q030 bỏ câu`. Câu không nhắc tới = đúng.

### q001 · dev · so_lieu_tu_khoa · ✔ đã duyệt

**Hỏi:** Điểm chữ B+ quy đổi sang thang điểm 4 là bao nhiêu?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d20-p2` [1835/QĐ-ĐHĐL - Điều 20, Khoản 2-5]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 2-5 2. Đối với các học phần thực hành: Sinh viên phải tham dự đầy đủ các bài thực hành. Điểm trung bình cộng của điểm các bài thực hành trong học phần được làm tròn đến một chữ số thập phân là điểm của học phần thực hành. Số lượng các bài thực hành phải được quy định trong đề cương chi tiết học phần được Hiệ…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p3` [1835/QĐ-ĐHĐL - Điều 20, Khoản 2-5]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 2-5 | Loại | Xếp loại | Thang điểm 10 | Thang điểm chữ | Thang điểm 4 | |---|---|---|---|---| | Không đạt | K…
2. ✅ `1835_2024_quy_che_dao_tao#vb-d20-p2` [1835/QĐ-ĐHĐL - Điều 20, Khoản 2-5]
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p6` [1835/QĐ-ĐHĐL - Điều 20, Khoản 8]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 8 - Vi phạm nghiêm trọng kỷ luật học tập, nội quy học đường, không trung thực trong học tập đã bị xử lý theo …
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d23-p4` [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 8-9 8. Sinh viên được xếp loại học lực theo điểm trung bình học kỳ, điểm trung bình năm học hoặc …
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d26-p2` [1835/QĐ-ĐHĐL - Điều 26, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 26. Đồ án/khóa luận tốt nghiệp | Khoản 1 đảm bảo việc chấm đồ án/khoá luận tốt nghiệp của 01 sinh viên phải do Ít nhất 02 thành viên đủ tiêu chuẩn hướng d…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q002 · test · dieu_kien · ✔ đã duyệt

**Hỏi:** Khi nào sinh viên bị cảnh báo học tập?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d24-p1` [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 1-2 Kết thúc mỗi học kỳ chính, Trường căn cứ điểm trung bình học kỳ của sinh viên để xét cảnh báo học tập. Đơn vị quản lý đào tạo chủ trì việc xét cảnh báo học tập của sinh viên. wW“ Z VCtẾ Vị 1. Cảnh báo học tập: a) Sinh viên có điểm trung bình học kỳ dưới 0,80 ở học kỳ đầu tiên của khóa học. b) Đối với họ…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d24-p1` [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d24-p4` [1835/QĐ-ĐHĐL - Điều 24, Khoản 4]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 4 4. Một số lưu ý khi xử lý kết quả học tập theo tín chỉ: a) Kết quả của việc xét cảnh báo học tập phải được…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d24-p2` [1835/QĐ-ĐHĐL - Điều 24, Khoản 3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 3 3. Quy trình, thủ tục cảnh báo học tập, buộc thôi học: | TT | Nội dung các bước công việc | Trách nhiệm th…
4. ⬜ `1628_2026_co_van_hoc_tap#vb-d9-p2` [1628/QĐ-ĐHĐL - Điều 9, Khoản 7-10]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 9. Tư vấn, hỗ trợ các vấn đề về học tập, nghiên cứu khoa học | Khoản 7-10 7. Theo dõi tình hình, kết quả học tập của sinh viên theo từng học kỳ. Khi kết …
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d13-p2` [1835/QĐ-ĐHĐL - Điều 13, Khoản 3-4]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 13. Tổ chức đăng ký khối lượng học tập | Khoản 3-4 3. Khối lượng học tập tối thiểu sinh viên cần đăng ký trong học kỳ chính không ít hơn 2/3 số lượ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q003 · dev · dieu_kien · ✔ đã duyệt

**Hỏi:** Những trường hợp nào sinh viên bị buộc thôi học?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d24-p1` [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 1-2 Kết thúc mỗi học kỳ chính, Trường căn cứ điểm trung bình học kỳ của sinh viên để xét cảnh báo học tập. Đơn vị quản lý đào tạo chủ trì việc xét cảnh báo học tập của sinh viên. wW“ Z VCtẾ Vị 1. Cảnh báo học tập: a) Sinh viên có điểm trung bình học kỳ dưới 0,80 ở học kỳ đầu tiên của khóa học. b) Đối với họ…
- `1835_2024_quy_che_dao_tao#vb-d15-p3` [1835/QĐ-ĐHĐL - Điều 15, Khoản 3]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 15. Nghỉ học tạm thời và tiếp nhận trở lại học | Khoản 3 Quá thời gian quy định sinh viên không làm hồ sơ xin tiếp nhận trở lại học coi như sinh viên đã tự ý bỏ học và Trường sẽ rà soát buộc thôi học sinh viên theo quy định. Trường hợp đặc biệt, Hiệu trưởng quyết định việc cho sinh viên được trở lại học tiếp.
- `1835_2024_quy_che_dao_tao#vb-d33` [1835/QĐ-ĐHĐL - Điều 33]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương V - XỬ LÝ VI PHẠM VÀ TỔ CHỨC THỰC HIỆN | Điều 33. Xử lý vi phạm 1. Sinh viên sử dụng hồ sơ, văn bằng, chứng chỉ giả làm điều kiện trúng tuyển hoặc điều kiện tốt nghiệp sẽ bị buộc thôi học; văn bằng tốt nghiệp nếu đã được cấp sẽ bị thu hồi, hủy bỏ. 2. Những cá nhân, tập thể và sinh viên tham gia vào quá trình đào tạo có hành vi vi phạm quy chế, tùy theo mức độ vi phạm sẽ bị xử lý kỷ luật the…
- `1314_2026_quy_che_ctsv#pl-phulucii` [1314/QĐ-ĐHĐL - Phụ lục II]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] | Phụ lục II - MỘT SÓ HÀNH VI VI PHẠM VÀ KHUNG XỬ LÝ KỶ LUẬT (Kèm theo Quyết định số /QÐ-ĐHĐL ngày tháng năm 2026 của Trường Đại học Điện lực) 1. Hành vi vi phạm ở mức độ 1, áp dụng hình thức kỷ luật khiển trách Vi phạm các quy định về an toàn giao thông (có văn bản của cơ quan Công an gửi vê Nhà trường) 2. Hành vi vi phạm ở mức độ 2, áp dụng hình thức kỷ luật cảnh cáo a) Học hộ hoặc nhờ người khác học …

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `1835_2024_quy_che_dao_tao#vb-d24-p4` [1835/QĐ-ĐHĐL - Điều 24, Khoản 4]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 4 4. Một số lưu ý khi xử lý kết quả học tập theo tín chỉ: a) Kết quả của việc xét cảnh báo học tập phải được…
2. ✅ `1835_2024_quy_che_dao_tao#vb-d15-p3` [1835/QĐ-ĐHĐL - Điều 15, Khoản 3]
3. ✅ `1835_2024_quy_che_dao_tao#vb-d24-p1` [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]
4. ✅ `1835_2024_quy_che_dao_tao#vb-d33` [1835/QĐ-ĐHĐL - Điều 33]
5. ✅ `1314_2026_quy_che_ctsv#pl-phulucii` [1314/QĐ-ĐHĐL - Phụ lục II]

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q004 · test · so_lieu · ✔ đã duyệt

**Hỏi:** Thời gian tối đa để hoàn thành khóa học đại học chính quy là bao lâu?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d3-p4` [1835/QĐ-ĐHĐL - Điều 3, Khoản 5]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 3. Chương trình đào tạo và thời gian học tập | Khoản 5 5. Thời gian đào tạo để sinh viên đại học chính quy hoàn thành khoá học bằng thời gian theo kế hoạch học tập chuẩn toàn khóa (quy định tại khoản 4 của Điều này) cộng thêm 2,5 năm. Sinh viên hệ vừa làm vừa học, sinh viên thuộc đối tượng được hưởng chính sách ưu tiên theo quy định tại Quy chế tuyên sinh đại học c…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d3-p4` [1835/QĐ-ĐHĐL - Điều 3, Khoản 5]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d3-p3` [1835/QĐ-ĐHĐL - Điều 3, Khoản 4]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 3. Chương trình đào tạo và thời gian học tập | Khoản 4 4. Đối với mỗi hình thức đào tạo, chương trình đào tạo của Trường cung cấp kế hoạch học tập chuẩn toàn khoá để đ…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d3-p5` [1835/QĐ-ĐHĐL - Điều 3, Khoản 5]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 3. Chương trình đào tạo và thời gian học tập | Khoản 5 Các đối tượng được hưởng chính sách ưu tiên theo quy định tại Quy chế tuyển sinh đại học chính quy không bị hạn …
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d3-p1` [1835/QĐ-ĐHĐL - Điều 3, Khoản 1-2]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 3. Chương trình đào tạo và thời gian học tập | Khoản 1-2 1. Chương trình đào tạo trình độ đại học của Trường (sau đây gọi chung là “chương trình đào tạo” được xây dựng…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d8-p1` [1835/QĐ-ĐHĐL - Điều 8, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 8. Các diện sinh viên | Khoản 1 1. Sinh viên đại học chính quy: Hàng năm, Trường tuyên sinh trình độ đại học hệ chính quy qua kỳ tuyển sinh theo quy định của Bộ Giáo d…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q005 · dev · dieu_kien · ✔ đã duyệt

**Hỏi:** Sinh viên được nghỉ học tạm thời và bảo lưu kết quả trong những trường hợp nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d15-p1` [1835/QĐ-ĐHĐL - Điều 15, Khoản 1-2]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 15. Nghỉ học tạm thời và tiếp nhận trở lại học | Khoản 1-2 1. Sinh viên được xin nghỉ học tạm thời và bảo lưu kết quả đã học trong các trường hợp sau: a) Được điều động vào lực lượng vũ trang; b) Được cơ quan có thẩm quyền điều động, đại diện quốc gia tham dự các kỳ thi, giải đấu quốc tế; c) Bị ốm, thai sản hoặc tai nạn phải điều trị thời gian d…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d15-p1` [1835/QĐ-ĐHĐL - Điều 15, Khoản 1-2]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d15-p2` [1835/QĐ-ĐHĐL - Điều 15, Khoản 3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 15. Nghỉ học tạm thời và tiếp nhận trở lại học | Khoản 3 3. Thủ tục xin nghỉ học tạm thời, xin thôi học, tiếp nhận trở lại học a) Sinh viên xin ngh…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d15-p3` [1835/QĐ-ĐHĐL - Điều 15, Khoản 3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 15. Nghỉ học tạm thời và tiếp nhận trở lại học | Khoản 3 Quá thời gian quy định sinh viên không làm hồ sơ xin tiếp nhận trở lại học coi như sinh vi…
4. ⬜ `331_2024_danh_gia_ren_luyen#vb-d7-p1` [331/QĐ-ĐHĐL - Điều 7, Khoản 1-8]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương III - PHÂN LOẠI KẾT QUẢ RÈN LUYỆN | Điều 7. Phân loại để đánh giá kết quả rèn luyện | Khoản 1-8 1. Trong học kỳ đánh giá, sinh viên bị kỷ luật mức khiển trách, khi …
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d24-p1` [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 1-2 Kết thúc mỗi học kỳ chính, Trường căn cứ điểm trung bình học kỳ của sinh viên để xét cảnh báo học tập. Đ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q006 · test · thu_tuc · ✔ đã duyệt

**Hỏi:** Muốn phúc khảo điểm thi kết thúc học phần thì làm thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d21` [1835/QĐ-ĐHĐL - Điều 21]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 21. Tổ chức kiểm tra, thi kết thúc học phần, phúc khảo và khiếu nại điểm 1. Cuối mỗi học kỳ Trường tổ chức một kỳ thi chính và thêm 1 kỳ thi phụ (nếu có). Đối với mỗi học phần sinh viên hệ chính quy chỉ được dự thi 1 lần; sinh viên hệ vừa làm vừa học được dự thi thêm 01 lần đối với những học phần chưa đạt sau lần thi thứ nhất. Kỳ thi phụ dành cho những …

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d21` [1835/QĐ-ĐHĐL - Điều 21]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p1` [1835/QĐ-ĐHĐL - Điều 20, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 1 1. Đối với các học phần lý thuyết hoặc học phân hỗn hợp, điểm đánh giá một học phần (gọi là điểm học phần, …
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p5` [1835/QĐ-ĐHĐL - Điều 20, Khoản 8]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 8 8. Một số trường hợp cụ thể: a) Hoãn thi:. Sinh viên được công nhận hoãn thi được áp dụng trong trường hợp …
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p6` [1835/QĐ-ĐHĐL - Điều 20, Khoản 8]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 8 - Vi phạm nghiêm trọng kỷ luật học tập, nội quy học đường, không trung thực trong học tập đã bị xử lý theo …
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p2` [1835/QĐ-ĐHĐL - Điều 20, Khoản 2-5]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 2-5 2. Đối với các học phần thực hành: Sinh viên phải tham dự đầy đủ các bài thực hành. Điểm trung bình cộng …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q007 · dev · dieu_kien · ✔ đã duyệt

**Hỏi:** Điều kiện để sinh viên được công nhận tốt nghiệp là gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d27-p1` [1835/QĐ-ĐHĐL - Điều 27, Khoản 1-4]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 27. Công nhận tốt nghiệp | Khoản 1-4 1. Sinh viên được xét và công nhận tốt nghiệp khi có đủ các điều kiện sau: a) Tích lũy đủ học phần, số tín chỉ và hoàn thành các nội dung bắt buộc khác theo yêu cầu của chương trình đào tạo, đạt chuẩn đầu ra của chương trình đào tạo; b) Điểm trung bình tích lũy của toàn khóa học đạt từ trung bình trở lên; c) Tại thờ…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d27-p1` [1835/QĐ-ĐHĐL - Điều 27, Khoản 1-4]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d27-p2` [1835/QĐ-ĐHĐL - Điều 27, Khoản 5-6]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 27. Công nhận tốt nghiệp | Khoản 5-6 5. Thời điểm xét tốt nghiệp do đơn vị quản lý căn cứ tình hình thực tế đề xuất, ít nhất mỗi học,kỳ chính xét 01 lần. …
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d29-p1` [1835/QĐ-ĐHĐL - Điều 29, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 29. Cấp giấy chứng nhận học xong chương trình, bảng kết quả học tập, phụ lục văn bằng, bằng tốt nghiệp | Khoản 1 1. Cấp giấy chứng nhận học xong chương tr…
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d8-p4` [1835/QĐ-ĐHĐL - Điều 8, Khoản 4]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 8. Các diện sinh viên | Khoản 4 4. Sinh viên dự thính: a) Đối tượng học dự thính: - Học sinh tốt nghiệp trung học phổ thông hoặc tương đương; - Sinh viên tốt nghiệp tr…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d26-p1` [1835/QĐ-ĐHĐL - Điều 26, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 26. Đồ án/khóa luận tốt nghiệp | Khoản 1 1. Trường quy định về đồ án/ khóa luận tốt nghiệp của sinh viên đại học: a) Điều kiện được làm đồ án/ khóa luận t…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q008 · test · so_lieu · ✔ đã duyệt

**Hỏi:** Hạng tốt nghiệp được xếp loại như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d28` [1835/QĐ-ĐHĐL - Điều 28]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 28. Cách tính điểm và xếp loại tốt nghiệp 1. Xếp hạng tốt nghiệp được xác định theo điểm trung bình tích lũy của toàn khóa học như sau: a) Loại xuất sắc đạt điểm trung bình tích lũy ≥ 3,60; b) Loại giỏi đạt điểm trung bình tích lũy từ 3,20 đến 3,59; c) Loại khá đạt điểm trung bình tích lũy từ 2,50 đến 3,19; đ) Loại trung bình đạt điểm trung bình tích l…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `1835_2024_quy_che_dao_tao#vb-d27-p2` [1835/QĐ-ĐHĐL - Điều 27, Khoản 5-6]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 27. Công nhận tốt nghiệp | Khoản 5-6 5. Thời điểm xét tốt nghiệp do đơn vị quản lý căn cứ tình hình thực tế đề xuất, ít nhất mỗi học,kỳ chính xét 01 lần. …
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d29-p2` [1835/QĐ-ĐHĐL - Điều 29, Khoản 2]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 29. Cấp giấy chứng nhận học xong chương trình, bảng kết quả học tập, phụ lục văn bằng, bằng tốt nghiệp | Khoản 2 2. Cấp bằng tốt nghiệp: a) Sinh viên được…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d27-p1` [1835/QĐ-ĐHĐL - Điều 27, Khoản 1-4]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 27. Công nhận tốt nghiệp | Khoản 1-4 1. Sinh viên được xét và công nhận tốt nghiệp khi có đủ các điều kiện sau: a) Tích lũy đủ học phần, số tín chỉ và hoà…
4. ✅ `1835_2024_quy_che_dao_tao#vb-d28` [1835/QĐ-ĐHĐL - Điều 28]
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d29-p1` [1835/QĐ-ĐHĐL - Điều 29, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 29. Cấp giấy chứng nhận học xong chương trình, bảng kết quả học tập, phụ lục văn bằng, bằng tốt nghiệp | Khoản 1 1. Cấp giấy chứng nhận học xong chương tr…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q009 · dev · khai_niem · ✔ đã duyệt

**Hỏi:** Điểm trung bình học kỳ được tính thế nào và dùng để xét những gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d23-p3` [1835/QĐ-ĐHĐL - Điều 23, Khoản 4-7]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 4-7 4. Điểm trung bình học kỳ là điểm trung bình có trọng số của các học phần mà sinh viên đăng ký học trong học kỳ đó, gồm cả học phần học lần đầu và học phần học lại, học cải thiện. Điểm trung bình học kỳ dùng để xét học bổng khuyến khích học tập, khen thưởng, xét cảnh báo học tập, xét thôi học…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d23-p3` [1835/QĐ-ĐHĐL - Điều 23, Khoản 4-7]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d23-p1` [1835/QĐ-ĐHĐL - Điều 23, Khoản 1-3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 1-3 1. Kết quả học tập của sinh viên được đánh giá sau từng học kỳ hoặc sau từng năm học, dựa trê…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d24-p1` [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 1-2 Kết thúc mỗi học kỳ chính, Trường căn cứ điểm trung bình học kỳ của sinh viên để xét cảnh báo học tập. Đ…
4. ⬜ `331_2024_danh_gia_ren_luyen#vb-d9` [331/QĐ-ĐHĐL - Điều 9]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 9. Thời gian và kết quả đánh giá 1. Thời gian đánh giá KQRL của sinh viên được tiến hành định kỳ theo học k…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d28` [1835/QĐ-ĐHĐL - Điều 28]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 28. Cách tính điểm và xếp loại tốt nghiệp 1. Xếp hạng tốt nghiệp được xác định theo điểm trung bình tích lũy của toàn khóa học như sau: a) Loại xuất sắc đ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q010 · test · dieu_kien · ✔ đã duyệt

**Hỏi:** Sinh viên muốn học cùng lúc hai chương trình cần điều kiện gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d18-p1` [1835/QĐ-ĐHĐL - Điều 18, Khoản 1-3]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 18. Học cùng lúc hai chương trình | Khoản 1-3 1. Sinh viên có thể đăng ký học thêm các học phần của một chương trình đào tạo của ngành khác khi điều kiện của Trường cho phép, nhưng chỉ được hưởng các quyền lợi chính thức và được xem xét công nhận tốt nghiệp chương trình thứ hai khi đã đăng ký thành công học chương trình thứ hai theo quy định của…
- `1835_2024_quy_che_dao_tao#vb-d18-p2` [1835/QĐ-ĐHĐL - Điều 18, Khoản 4-5]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 18. Học cùng lúc hai chương trình | Khoản 4-5 4. Thời gian tối đa được phép học đối với sinh viên học cùng lúc hai chương trình là thời gian tối đa quy định cho chương trình thứ nhất, quy định tại khoản 4 Điều 3 của Quy chế này. Khi học chương trình thứ hai, sinh viên được công nhận kết quả của những học phần có nội dung và khối lượng kiến thức …

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d18-p1` [1835/QĐ-ĐHĐL - Điều 18, Khoản 1-3]
2. ✅ `1835_2024_quy_che_dao_tao#vb-d18-p2` [1835/QĐ-ĐHĐL - Điều 18, Khoản 4-5]
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d8-p2` [1835/QĐ-ĐHĐL - Điều 8, Khoản 2]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 8. Các diện sinh viên | Khoản 2 2. Sinh viên đại học vừa làm vừa học: N &ã —ờ.. Là người vừa đi làm vừa đi học để hoàn thiện kiến thức chuyên môn hoặc muốn học thêm mộ…
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d10-p1` [1835/QĐ-ĐHĐL - Điều 10, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 10. Các học phần, học kỳ đặc biệt | Khoản 1 1. Các loại học phần trong chương trình đào tạo của Trường: a) Học phần bắt buộc: là học phần chứa đựng những nội dung kiến…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d10-p2` [1835/QĐ-ĐHĐL - Điều 10, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 10. Các học phần, học kỳ đặc biệt | Khoản 1 Tuy nhiên, nếu sinh viên tham gia học chương trình thứ hai thì những học phần mở rộng, nâng cao nằm trong chương trình thứ …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q011 · dev · khai_niem · ✔ đã duyệt

**Hỏi:** Sinh viên có những quyền gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1314_2026_quy_che_ctsv#vb-d18-p1` [1314/QĐ-ĐHĐL - Điều 18, Khoản 1-2]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương III - NHIỆM VỤ, TRÁCH NHIỆM VÀ QUYỀN CỦA SINH VIÊN | Điều 18. Quyền của sinh viên | Khoản 1-2 1. Được sắp xếp vào học đúng ngành, chuyên ngành đã đăng ký dự tuyển nếu đủ các điều kiện trúng tuyển theo quy định của Bộ Giáo dục và Đào tạo và Trường Đại học Điện lực. 2. Được tôn trọng và đối xử bình đẳng: được cung cấp đầy đủ thông tin cá nhân về việc học tập, rèn luyện theo quy định của nhà trường;…
- `1314_2026_quy_che_ctsv#vb-d18-p2` [1314/QĐ-ĐHĐL - Điều 18, Khoản 3]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương III - NHIỆM VỤ, TRÁCH NHIỆM VÀ QUYỀN CỦA SINH VIÊN | Điều 18. Quyền của sinh viên | Khoản 3 3. Được tạo điều kiện trong học tập, nghiên cứu khoa học và rèn luyện, bao gồm: a) Sử dụng hệ thống thư viện, các trang thiết bị và phương tiện phục vụ các hoạt động học tập, nghiên cứu khoa học, văn hóa, văn nghệ, thể dục, thể thao. b) Tham gia nghiên cứu khoa học, thi sinh viên giỏi, thi Olympic các môn …
- `1314_2026_quy_che_ctsv#vb-d18-p3` [1314/QĐ-ĐHĐL - Điều 18, Khoản 4-8]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương III - NHIỆM VỤ, TRÁCH NHIỆM VÀ QUYỀN CỦA SINH VIÊN | Điều 18. Quyền của sinh viên | Khoản 4-8 4. Được hưởng các chế độ, chính sách, được xét nhận học bổng khuyến khích học tập, học bổng do các tổ chức, cá nhân trong và ngoài nước tài trợ theo quy định hiện hành; được miễn, giảm phí khi sử dụng các dịch vụ công cộng về giao thông, giải trí, tham quan bảo tàng, di tích lịch sử, công trình văn hóa t…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1314_2026_quy_che_ctsv#vb-d18-p1` [1314/QĐ-ĐHĐL - Điều 18, Khoản 1-2]
2. ⬜ `1314_2026_quy_che_ctsv#vb-d16-p2` [1314/QĐ-ĐHĐL - Điều 16, Khoản 13-17]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương III - NHIỆM VỤ, TRÁCH NHIỆM VÀ QUYỀN CỦA SINH VIÊN | Điều 16. Nhiệm vụ của sinh viên | Khoản 13-17 13. Chấp hành nghĩa vụ làm việc có thời hạn theo sự điều động của Nhà nước khi được hưởng học bổng, …
3. ✅ `1314_2026_quy_che_ctsv#vb-d18-p2` [1314/QĐ-ĐHĐL - Điều 18, Khoản 3]
4. ⬜ `1314_2026_quy_che_ctsv#vb-d3` [1314/QĐ-ĐHĐL - Điều 3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Nguyên tắc thực hiện công tác sinh viên 1. Sinh viên là trung tâm của các hoạt động giáo dục và đào tạo của Nhà trường. Mọi hoạt động của công tác sinh viên phải hư…
5. ✅ `1314_2026_quy_che_ctsv#vb-d18-p3` [1314/QĐ-ĐHĐL - Điều 18, Khoản 4-8]

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q012 · test · dieu_kien · ✔ đã duyệt

**Hỏi:** Những hành vi nào sinh viên không được làm?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1314_2026_quy_che_ctsv#vb-d19-p1` [1314/QĐ-ĐHĐL - Điều 19, Khoản 1-8]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương III - NHIỆM VỤ, TRÁCH NHIỆM VÀ QUYỀN CỦA SINH VIÊN | Điều 19. Các hành vi sinh viên không được làm | Khoản 1-8 1. Xúc phạm nhân phẩm, danh dự, xâm phạm thân thể viên chức, người lao động, sinh viên của nhà trường và người khác. 2. Gian lận trong học tập, kiểm tra, thi cử như: quay cóp, mang tài liệu vào phòng thị, xin điểm, học, thi, thực tập hộ người khác, hoặc nhờ người khác học, thi thực tập h…
- `1314_2026_quy_che_ctsv#vb-d19-p2` [1314/QĐ-ĐHĐL - Điều 19, Khoản 9-10]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương III - NHIỆM VỤ, TRÁCH NHIỆM VÀ QUYỀN CỦA SINH VIÊN | Điều 19. Các hành vi sinh viên không được làm | Khoản 9-10 9, Đăng tải, bình luận, chia sẻ bài viết, hình ảnh có nội dung dung tục, bạo lực, đồi trụy, xâm hại an ninh quốc gia, chống phá Đảng và Nhà nước, xuyên tạc, vụ khống, xúc phạm uy tín của tổ chức, danh dự và nhân phẩm của cá nhân trên mạng Internet. 10. Tổ chức hoặc tham gia các hoạt độn…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1314_2026_quy_che_ctsv#vb-d19-p1` [1314/QĐ-ĐHĐL - Điều 19, Khoản 1-8]
2. ✅ `1314_2026_quy_che_ctsv#vb-d19-p2` [1314/QĐ-ĐHĐL - Điều 19, Khoản 9-10]
3. ⬜ `1314_2026_quy_che_ctsv#vb-d26` [1314/QĐ-ĐHĐL - Điều 26]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 26. Hành vi vi phạm bị xử lý kỷ luật 1. Sinh viên có hành vi sau đây thì bị xem xét xử lý kỷ luật: a) Các hành v…
4. ⬜ `1314_2026_quy_che_ctsv#pl-phulucii` [1314/QĐ-ĐHĐL - Phụ lục II]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] | Phụ lục II - MỘT SÓ HÀNH VI VI PHẠM VÀ KHUNG XỬ LÝ KỶ LUẬT (Kèm theo Quyết định số /QÐ-ĐHĐL ngày tháng năm 2026 của Trường Đại học Điện lực) 1. Hành vi vi phạm ở mức độ 1, áp dụng hình thức kỷ luật khiển …
5. ⬜ `1314_2026_quy_che_ctsv#vb-d28` [1314/QĐ-ĐHĐL - Điều 28]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 28. Áp dụng hình thức kỷ luật 1. Những sinh viên có hành vi vi phạm quy định tại Điều 26 của Quy chế này, tùy tí…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q013 · dev · khai_niem · ✔ đã duyệt

**Hỏi:** Có những hình thức kỷ luật sinh viên nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1314_2026_quy_che_ctsv#vb-d27` [1314/QĐ-ĐHĐL - Điều 27]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 27. Hình thức kỷ luật 1. Khiển trách. 2. Cảnh cáo. 3. Đình chỉ học tập có thời hạn. 4. Buộc thôi học.

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `1314_2026_quy_che_ctsv#vb-d28` [1314/QĐ-ĐHĐL - Điều 28]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 28. Áp dụng hình thức kỷ luật 1. Những sinh viên có hành vi vi phạm quy định tại Điều 26 của Quy chế này, tùy tí…
2. ✅ `1314_2026_quy_che_ctsv#vb-d27` [1314/QĐ-ĐHĐL - Điều 27]
3. ⬜ `1314_2026_quy_che_ctsv#vb-d29-p3` [1314/QĐ-ĐHĐL - Điều 29, Khoản 2-3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 29. Trình tự và hồ sơ xử lý kỷ luật | Khoản 2-3 2. Hồ sơ xử lý kỷ luật của sinh viên: a) Bản tự kiểm điểm của si…
4. ⬜ `1314_2026_quy_che_ctsv#vb-d25-p2` [1314/QĐ-ĐHĐL - Điều 25, Khoản 6]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 25. Mục đích, nguyên tắc xử lý kỷ luật | Khoản 6 6. Sinh viên đang trong thời gian thi hành quyết định kỷ luật m…
5. ⬜ `1314_2026_quy_che_ctsv#vb-d29-p1` [1314/QĐ-ĐHĐL - Điều 29, Khoản 1]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 29. Trình tự và hồ sơ xử lý kỷ luật | Khoản 1 1. Trình tự xử lý kỷ luật a) Phòng Công tác Sinh viên tiếp nhận hồ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q014 · test · tu_khoa · ✔ đã duyệt

**Hỏi:** Học hộ hoặc nhờ người khác học hộ bị kỷ luật ở mức nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1314_2026_quy_che_ctsv#pl-phulucii` [1314/QĐ-ĐHĐL - Phụ lục II]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] | Phụ lục II - MỘT SÓ HÀNH VI VI PHẠM VÀ KHUNG XỬ LÝ KỶ LUẬT (Kèm theo Quyết định số /QÐ-ĐHĐL ngày tháng năm 2026 của Trường Đại học Điện lực) 1. Hành vi vi phạm ở mức độ 1, áp dụng hình thức kỷ luật khiển trách Vi phạm các quy định về an toàn giao thông (có văn bản của cơ quan Công an gửi vê Nhà trường) 2. Hành vi vi phạm ở mức độ 2, áp dụng hình thức kỷ luật cảnh cáo a) Học hộ hoặc nhờ người khác học …

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1314_2026_quy_che_ctsv#pl-phulucii` [1314/QĐ-ĐHĐL - Phụ lục II]
2. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d7` [1089/QĐ-ĐHĐL - Điều 7]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 7. Đối tượng và mức hỗ trợ chi phí học tập 1. Sinh viên l…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d24-p1` [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 1-2 Kết thúc mỗi học kỳ chính, Trường căn cứ điểm trung bình học kỳ của sinh viên để xét cảnh báo học tập. Đ…
4. ⬜ `423_2026_trang_phuc#vb-d8` [423/QĐ-ĐHĐL - Điều 8]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 8. Xử lý vi phạm 1. Tùy theo tính chất, hành vi và mức độ vi phạm người học sẽ bị nhắc nhở, 7 phê bình, trừ điểm rèn luyện, và…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p6` [1835/QĐ-ĐHĐL - Điều 20, Khoản 8]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 8 - Vi phạm nghiêm trọng kỷ luật học tập, nội quy học đường, không trung thực trong học tập đã bị xử lý theo …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q015 · dev · tu_khoa · ✔ đã duyệt

**Hỏi:** Thủ khoa tuyển sinh được khen thưởng như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1314_2026_quy_che_ctsv#vb-d21` [1314/QĐ-ĐHĐL - Điều 21]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 1 - KHEN THƯỞNG ĐỐI VỚI SINH VIÊN | Điều 21. Khen thưởng thủ khoa tuyển sinh 1. Khen thưởng sinh viên đạt thủ khoa tuyển sinh được trao cho tân sinh viên có điểm xét tuyển hoặc thi tuyển cao nhất trong các tổ hợp xét tuyển của Nhà trường (không tính điểm ưu tiên). Trong trường hợp có nhiều phương thức tuyển sinh thì sử dụng kết quả kỳ thi do Bộ Gi…
- `1018_2026_hoc_bong#vb-d19` [1018/QĐ-ĐHĐL - Điều 19]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương IV - HỌC BỔNG TUYỂN SINH ĐẠI HỌC CHÍNH QUY | Điều 19. Điều kiện, tiêu chuẩn và mức học bổng tuyển sinh đại học chính quy 1. Điều kiện, tiêu chuẩn xét, cấp học bổng a) Là sinh viên đạt danh hiệu Thủ khoa của Trường trong kỳ thi tuyển sinh đại học chính quy vào Nhà trường hằng năm. b) Điểm xét học bổng là điểm xét tuyển của tổ hợp mà sinh viên đăng ký theo phương thức xét tuyển dự…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1314_2026_quy_che_ctsv#vb-d21` [1314/QĐ-ĐHĐL - Điều 21]
2. ⬜ `1314_2026_quy_che_ctsv#vb-d23-p2` [1314/QĐ-ĐHĐL - Điều 23, Khoản 3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 1 - KHEN THƯỞNG ĐỐI VỚI SINH VIÊN | Điều 23. Khen thưởng cuối khóa học | Khoản 3 3. Tiêu chuẩn xét khen thưởng a) Sinh viên giỏi toàn khóa: xếp loại …
3. ⬜ `1314_2026_quy_che_ctsv#vb-d23-p1` [1314/QĐ-ĐHĐL - Điều 23, Khoản 2]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 1 - KHEN THƯỞNG ĐỐI VỚI SINH VIÊN | Điều 23. Khen thưởng cuối khóa học | Khoản 2 L Những sinh viên được khen thưởng cuối khóa học gồm: sinh viên là t…
4. ✅ `1018_2026_hoc_bong#vb-d19` [1018/QĐ-ĐHĐL - Điều 19]
5. ⬜ `1314_2026_quy_che_ctsv#vb-d20-p2` [1314/QĐ-ĐHĐL - Điều 20, Khoản 3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 1 - KHEN THƯỞNG ĐỐI VỚI SINH VIÊN | Điều 20. Khen thưởng thường xuyên | Khoản 3 3. Trình tự, thủ tục khen thưởng a) Căn cứ vào thành tích đạt được củ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q016 · test · so_lieu · ✔ đã duyệt

**Hỏi:** Thời hiệu xử lý kỷ luật và hiệu lực của quyết định kỷ luật sinh viên là bao lâu?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1314_2026_quy_che_ctsv#vb-d31-p1` [1314/QĐ-ĐHĐL - Điều 31, Khoản 1-3]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 31. Thời hiệu, hiệu lực của quyết định kỷ luật | Khoản 1-3 1. Thời hiệu xử lý kỷ luật là mười hai (12) tháng đối với hành vi vi phạm đến mức phải kỷ luật bằng hình thức khiển trách; không áp dụng thời hiệu xử lý kỷ luật đối với các hành vi vi phạm đến mức phải kỷ luật bằng hình thức cảnh cáo trở lên. 2. Hiệu lự…
- `1314_2026_quy_che_ctsv#vb-d31-p2` [1314/QĐ-ĐHĐL - Điều 31, Khoản 4]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 31. Thời hiệu, hiệu lực của quyết định kỷ luật | Khoản 4 4. Khi hết thời hạn đình chỉ đối với hình thức kỷ luật đình chỉ học tập có thời hạn mà sinh viên không có các hành vi vi phạm đến mức độ bị xử lý kỷ luật thì sinh viên được Hiệu trưởng quyết định về việc tiếp nhận lại sinh viên. Sinh viên phải xuất trình …

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1314_2026_quy_che_ctsv#vb-d31-p1` [1314/QĐ-ĐHĐL - Điều 31, Khoản 1-3]
2. ✅ `1314_2026_quy_che_ctsv#vb-d31-p2` [1314/QĐ-ĐHĐL - Điều 31, Khoản 4]
3. ⬜ `1314_2026_quy_che_ctsv#vb-d29-p3` [1314/QĐ-ĐHĐL - Điều 29, Khoản 2-3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 29. Trình tự và hồ sơ xử lý kỷ luật | Khoản 2-3 2. Hồ sơ xử lý kỷ luật của sinh viên: a) Bản tự kiểm điểm của si…
4. ⬜ `1314_2026_quy_che_ctsv#vb-d25-p1` [1314/QĐ-ĐHĐL - Điều 25, Khoản 1-5]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 25. Mục đích, nguyên tắc xử lý kỷ luật | Khoản 1-5 1. Giáo dục, phòng ngừa, ngăn chặn và xử lý các hành vi vi ph…
5. ⬜ `1314_2026_quy_che_ctsv#vb-d29-p1` [1314/QĐ-ĐHĐL - Điều 29, Khoản 1]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 29. Trình tự và hồ sơ xử lý kỷ luật | Khoản 1 1. Trình tự xử lý kỷ luật a) Phòng Công tác Sinh viên tiếp nhận hồ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q017 · dev · dieu_kien · ✔ đã duyệt

**Hỏi:** Những đối tượng nào được miễn học phí?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1089_2026_mien_giam_hoc_phi#vb-d5-p1` [1089/QĐ-ĐHĐL - Điều 5, Khoản 1-3]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 5. Đối tượng được miễn học phí | Khoản 1-3 1. Người có công với cách mạng theo quy định tại Pháp lệnh ưu đãi người có công với cách mạng. 2. Thân nhân người có công với cách mạng bao gồm con (con đẻ, con nuôi), vợ hoặc chồng của: a) Người hoạt động cách mạn…
- `1089_2026_mien_giam_hoc_phi#vb-d5-p2` [1089/QĐ-ĐHĐL - Điều 5, Khoản 4]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 5. Đối tượng được miễn học phí | Khoản 4 4. Người từ 16 đến 22 tuổi đang học giáo dục đại học văn bằng thứ nhất là đối tượng hưởng trợ cấp xã hội hàng tháng thuộc một trong các trường hợp sau đây: a) BỊ bỏ rơi chưa có người nhận làm con nuUÔI; b) Mỗ côi cả …
- `1089_2026_mien_giam_hoc_phi#vb-d5-p3` [1089/QĐ-ĐHĐL - Điều 5, Khoản 4]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 5. Đối tượng được miễn học phí | Khoản 4 ]) Cha hoặc mẹ đang hưởng chế độ chăm sóc, nuôi dưỡng tại cơ sở trợ giúp xã hội và người còn lại đang trong thời gian chấp hành án phạt tù tại trại giam hoặc đang chấp hành quyết định xử lý vi phạm hành chính tại trư…
- `1089_2026_mien_giam_hoc_phi#vb-d5-p4` [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 5. Đối tượng được miễn học phí | Khoản 5-9 5. Sinh viên hệ cử tuyển theo quy định của Chính phủ về chế độ cử tuyển vào các cơ sở giáo dục đại học thuộc hệ thống giáo dục quốc dân. 6. Sinh viên người dân tộc thiểu số có cha hoặc mẹ hoặc cả cha và mẹ hoặc ông…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1089_2026_mien_giam_hoc_phi#vb-d5-p3` [1089/QĐ-ĐHĐL - Điều 5, Khoản 4]
2. ✅ `1089_2026_mien_giam_hoc_phi#vb-d5-p4` [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9]
3. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d6` [1089/QĐ-ĐHĐL - Điều 6]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 6. Đối tượng được giảm học phí 1. Đối tượng được giảm 70%…
4. ✅ `1089_2026_mien_giam_hoc_phi#vb-d5-p1` [1089/QĐ-ĐHĐL - Điều 5, Khoản 1-3]
5. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d3-p1` [1089/QĐ-ĐHĐL - Điều 3, Khoản 1-6]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Cơ chế xét miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | Khoản 1-6 1. Việc miễn, giảm, hỗ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q018 · test · so_lieu · ✔ đã duyệt

**Hỏi:** Sinh viên dân tộc thiểu số được giảm học phí bao nhiêu phần trăm?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1089_2026_mien_giam_hoc_phi#vb-d6` [1089/QĐ-ĐHĐL - Điều 6]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 6. Đối tượng được giảm học phí 1. Đối tượng được giảm 70% học phí a) Sinh viên là người dân tộc thiểu số (không phải là dân tộc thiểu số rất ít người) mà bản thân và cha hoặc mẹ có nơi thường trú tại thôn/bản đặc biệt khó khăn, xã khu vực III vùng dân tộc t…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1089_2026_mien_giam_hoc_phi#vb-d6` [1089/QĐ-ĐHĐL - Điều 6]
2. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d5-p4` [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 5. Đối tượng được miễn học phí | Khoản 5-9 5. Sinh viên h…
3. ⬜ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p3` [1089/QĐ-ĐHĐL - Phụ lục II]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] | Phụ lục II - Hồ sơ thủ tục thực hiện miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | dòng 5–7 | STT | Đối tượng | Hồ sơ cần nộp (Bả…
4. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d3-p2` [1089/QĐ-ĐHĐL - Điều 3, Khoản 7-9]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Cơ chế xét miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | Khoản 7-9 7. Trường hợp sinh viê…
5. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d7` [1089/QĐ-ĐHĐL - Điều 7]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 7. Đối tượng và mức hỗ trợ chi phí học tập 1. Sinh viên l…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q019 · dev · thu_tuc · ✔ đã duyệt

**Hỏi:** Hồ sơ xin miễn, giảm học phí gồm những giấy tờ gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1089_2026_mien_giam_hoc_phi#vb-d11` [1089/QĐ-ĐHĐL - Điều 11]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương III - QUY TRÌNH, THỦ TỤC THỰC HIỆN CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP VÀ HỖ TRỢ HỌC TẬP | Điều 11. Hồ sơ thủ tục 1. Hồ sơ, thủ tục miễn, giảm học phí; hỗ trợ chi phí học tập và hỗ trợ học tập thực hiện theo hướng dẫn tại Phụ lục II kèm theo Quy định này. 2. Đối với sinh viên nghỉ học tạm thời và bảo lưu kết quả, khi quay trở lại học…
- `1089_2026_mien_giam_hoc_phi#pl-phulucii-p1` [1089/QĐ-ĐHĐL - Phụ lục II]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] | Phụ lục II - Hồ sơ thủ tục thực hiện miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | dòng I. SINH VIÊN ĐƯỢC MIỄN HỌC PHÍ 100%–4 Phụ lục II HỒ SƠ THỦ TỤC THỰC HIỆN MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU (Kèm theo QĐ số: 1089/QĐ-ĐHĐL ngày [KHÔNG RÕ] tháng [KHÔNG RÕ] năm 2026 của Trường Đại học Điện…
- `1089_2026_mien_giam_hoc_phi#pl-phulucii-p2` [1089/QĐ-ĐHĐL - Phụ lục II]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] | Phụ lục II - Hồ sơ thủ tục thực hiện miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | dòng I. SINH VIÊN ĐƯỢC MIỄN HỌC PHÍ 100%–4 | STT | Đối tượng | Hồ sơ cần nộp (Bản sao có công chứng không quá 06 tháng tính đến ngày nộp hồ sơ) | Ghi chú | |---|---|---|---| | 3 | Người từ 16 đến 22 tuổi đang học giáo dục đại học văn bằng thứ nhấ…
- `1089_2026_mien_giam_hoc_phi#pl-phulucii-p3` [1089/QĐ-ĐHĐL - Phụ lục II]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] | Phụ lục II - Hồ sơ thủ tục thực hiện miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | dòng 5–7 | STT | Đối tượng | Hồ sơ cần nộp (Bản sao có công chứng không quá 06 tháng tính đến ngày nộp hồ sơ) | Ghi chú | |---|---|---|---| | 5 | Sinh viên là dân tộc thiểu số rất ít người ở vùng có điều kiện kinh tế - xã hội khó khăn hoặc đặc bi…
- `1089_2026_mien_giam_hoc_phi#pl-phulucii-p4` [1089/QĐ-ĐHĐL - Phụ lục II]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] | Phụ lục II - Hồ sơ thủ tục thực hiện miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | dòng 5–7 | STT | Đối tượng | Hồ sơ cần nộp (Bản sao có công chứng không quá 06 tháng tính đến ngày nộp hồ sơ) | Ghi chú | |---|---|---|---| | III. SINH VIÊN ĐƯỢC GIẢM 50% HỌC PHÍ | | | | | 7 | Sinh viên là con cán bộ, công chức, viên chức, công n…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p1` [1089/QĐ-ĐHĐL - Phụ lục II]
2. ✅ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p2` [1089/QĐ-ĐHĐL - Phụ lục II]
3. ✅ `1089_2026_mien_giam_hoc_phi#vb-d11` [1089/QĐ-ĐHĐL - Điều 11]
4. ✅ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p4` [1089/QĐ-ĐHĐL - Phụ lục II]
5. ✅ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p3` [1089/QĐ-ĐHĐL - Phụ lục II]

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q020 · test · tu_khoa · ✔ đã duyệt

**Hỏi:** Hỗ trợ EPU dành cho đối tượng nào và mức hỗ trợ ra sao?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1089_2026_mien_giam_hoc_phi#vb-d9` [1089/QĐ-ĐHĐL - Điều 9]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 9. Đối tượng và mức hỗ trợ EPU 1. Sinh viên có hoàn cảnh khó khăn hoặc đặc biệt khó khăn đang học tập tại Nhà trường. 2. Căn cứ hồ sơ, hoàn cảnh, đơn đề nghị của sinh viên và ý kiến của đơn VỊ quản lý sinh viên hoặc Đoàn Thanh niên; trên cơ sở đề xuất của P…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1089_2026_mien_giam_hoc_phi#vb-d9` [1089/QĐ-ĐHĐL - Điều 9]
2. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d1` [1089/QĐ-ĐHĐL - Điều 1]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 1. Phạm vi điều chỉnh và đối tượng áp dụng 1. Quy định này quy định về việc thực hiện chính sách miễn, giảm học phí; hỗ t…
3. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d7` [1089/QĐ-ĐHĐL - Điều 7]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 7. Đối tượng và mức hỗ trợ chi phí học tập 1. Sinh viên l…
4. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d8` [1089/QĐ-ĐHĐL - Điều 8]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 8. Đối tượng và mức hỗ trợ học tập 1. Sinh viên thuộc 16 …
5. ⬜ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p6` [1089/QĐ-ĐHĐL - Phụ lục II]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] | Phụ lục II - Hồ sơ thủ tục thực hiện miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | dòng IV. SINH VIÊN ĐƯỢC HỖ TRỢ CHI PHÍ HỌC TẬP…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q021 · dev · so_lieu · ✔ đã duyệt

**Hỏi:** Mức học bổng khuyến khích học tập theo từng loại là bao nhiêu?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1018_2026_hoc_bong#vb-d6-p1` [1018/QĐ-ĐHĐL - Điều 6]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương II - HỌC BỔNG KHUYẾN KHÍCH HỌC TẬP | Điều 6. Phân loại học bổng và mức học bổng khuyến khích học tập Bảng phân loại học bổng và mức học bổng khuyến khích học tập (Điều 6): | STT | Xếp loại học bổng | TBC học tập (thang điểm 4) | TBC - xếp loại | KQRL - mức điểm | KQRL - xếp loại | Mức tiền nhận học bổng | |---|---|---|---|---|---|---| | 1 | Xuất sắc | 3,60 – 4,00 | Xuất sắc | 90…
- `1018_2026_hoc_bong#vb-d6-p2` [1018/QĐ-ĐHĐL - Điều 6]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương II - HỌC BỔNG KHUYẾN KHÍCH HỌC TẬP | Điều 6. Phân loại học bổng và mức học bổng khuyến khích học tập | STT | Xếp loại học bổng | TBC học tập (thang điểm 4) | TBC - xếp loại | KQRL - mức điểm | KQRL - xếp loại | Mức tiền nhận học bổng | |---|---|---|---|---|---|---| | 3 | Khá | 2,50 – 3,19 | Khá | 65 - 79 | Khá | Học phí học kỳ | Học phí học kỳ được tính như sau: Học phí học kỳ =…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1018_2026_hoc_bong#vb-d6-p1` [1018/QĐ-ĐHĐL - Điều 6]
2. ✅ `1018_2026_hoc_bong#vb-d6-p2` [1018/QĐ-ĐHĐL - Điều 6]
3. ⬜ `1018_2026_hoc_bong#vb-d4` [1018/QĐ-ĐHĐL - Điều 4]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 4. Nguồn học bổng 1. Học bổng khuyến khích học tập (KKHT) a) Nguồn học bổng khuyến khích học tập được bố trí tối thiểu bằng 8% (tám phần trăm) tổng t…
4. ⬜ `1018_2026_hoc_bong#vb-d3` [1018/QĐ-ĐHĐL - Điều 3]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Phân loại học bổng 1. Học bổng khuyến khích học tập là học bổng cấp cho sinh viên hệ chính quy văn bằng thứ nhất có kết quả học tập, rèn luyện đượ…
5. ⬜ `1018_2026_hoc_bong#vb-d7-p1` [1018/QĐ-ĐHĐL - Điều 7, Khoản 1-5]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương II - HỌC BỔNG KHUYẾN KHÍCH HỌC TẬP | Điều 7. Nguyên tắc xét học bổng | Khoản 1-5 1. Đảm bảo tính chính xác, công khai, dân chủ, công bằng, đúng quy trình, kịp thời trên cơ sở đánh g…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q022 · test · dieu_kien · ✔ đã duyệt

**Hỏi:** Điều kiện và tiêu chuẩn để được xét học bổng khuyến khích học tập là gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1018_2026_hoc_bong#vb-d9` [1018/QĐ-ĐHĐL - Điều 9]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương II - HỌC BỔNG KHUYẾN KHÍCH HỌC TẬP | Điều 9. Điều kiện được xét, cấp học bổng 1. Sinh viên trình độ đại học, hình thức đào tạo chính quy văn bằng thứ nhất theo chương trình chuẩn tại Trường Đại học Điện lực đã hoàn thành nghĩa vụ học phí theo quy định. 2. Không xét, cấp học bổng đối với sinh viên thuộc một trong các trường hợp sau: a) Chịu hình thức kỷ luật từ mức khiển trách tr…
- `1018_2026_hoc_bong#vb-d10` [1018/QĐ-ĐHĐL - Điều 10]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương II - HỌC BỔNG KHUYẾN KHÍCH HỌC TẬP | Điều 10. Tiêu chuẩn được xét, cấp học bổng 1. Sinh viên phải đạt điểm D trở lên của các học phần đã đăng ký học trong học kỳ xét học bổng, bao gồm khối lượng học tập theo chương trình đào tạo chuẩn và khối lượng đăng ký học vượt, học lại, học cải thiện (nếu có). 2. Tổng số tín chỉ sinh viên đăng ký trong học kỳ xét học bổng tối thiểu phải lớn…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `1018_2026_hoc_bong#vb-d3` [1018/QĐ-ĐHĐL - Điều 3]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Phân loại học bổng 1. Học bổng khuyến khích học tập là học bổng cấp cho sinh viên hệ chính quy văn bằng thứ nhất có kết quả học tập, rèn luyện đượ…
2. ✅ `1018_2026_hoc_bong#vb-d10` [1018/QĐ-ĐHĐL - Điều 10]
3. ⬜ `1018_2026_hoc_bong#vb-d22` [1018/QĐ-ĐHĐL - Điều 22]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương IV - HỌC BỔNG TÀI TRỢ | Điều 22. Điều kiện, tiêu chuẩn, mức học bổng và phương thức chi trả học bổng tài trợ 1. Điều kiện được xét, cấp học bổng a) Trong năm học hoặc kỳ xét học bổn…
4. ⬜ `1018_2026_hoc_bong#vb-d7-p2` [1018/QĐ-ĐHĐL - Điều 7, Khoản 6-8]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương II - HỌC BỔNG KHUYẾN KHÍCH HỌC TẬP | Điều 7. Nguyên tắc xét học bổng | Khoản 6-8 6. Trường hợp nguồn học bổng của ngành học trong khóa học không đủ đề chi cho một suất học bổng thì …
5. ⬜ `1018_2026_hoc_bong#vb-d7-p1` [1018/QĐ-ĐHĐL - Điều 7, Khoản 1-5]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương II - HỌC BỔNG KHUYẾN KHÍCH HỌC TẬP | Điều 7. Nguyên tắc xét học bổng | Khoản 1-5 1. Đảm bảo tính chính xác, công khai, dân chủ, công bằng, đúng quy trình, kịp thời trên cơ sở đánh g…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q023 · dev · dieu_kien · ✔ đã duyệt

**Hỏi:** Học bổng du học dành cho sinh viên nào và mức hưởng ra sao?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1018_2026_hoc_bong#vb-d13` [1018/QĐ-ĐHĐL - Điều 13]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương III - HỌC BỔNG DU HỌC | Điều 13. Điều kiện, tiêu chuẩn và mức học bổng du học Điều kiện, tiêu chuẩn được xét, cấp học bổng và mức học bổng du học được quy định theo từng chương trình du học do Hiệu trưởng quyết định.

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1018_2026_hoc_bong#vb-d13` [1018/QĐ-ĐHĐL - Điều 13]
2. ⬜ `1018_2026_hoc_bong#vb-d3` [1018/QĐ-ĐHĐL - Điều 3]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Phân loại học bổng 1. Học bổng khuyến khích học tập là học bổng cấp cho sinh viên hệ chính quy văn bằng thứ nhất có kết quả học tập, rèn luyện đượ…
3. ⬜ `1018_2026_hoc_bong#vb-d14` [1018/QĐ-ĐHĐL - Điều 14]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương III - HỌC BỔNG DU HỌC | Điều 14. Quy trình đăng ký, xét, cấp học bổng du học 1. Phòng Công tác Sinh viên thông báo công khai thông tin về chương trình học bổng du học (điều kiện, ti…
4. ⬜ `1018_2026_hoc_bong#vb-d12` [1018/QĐ-ĐHĐL - Điều 12]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương III - HỌC BỔNG DU HỌC | Điều 12. Nguyên tắc xét, cấp học bổng 1. Đảm bảo tính công bằng, công khai, minh bạch, lựa chọn sinh viên có đủ điều kiện, tiêu chuẩn theo quy định của Nhà t…
5. ⬜ `1018_2026_hoc_bong#vb-d4` [1018/QĐ-ĐHĐL - Điều 4]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 4. Nguồn học bổng 1. Học bổng khuyến khích học tập (KKHT) a) Nguồn học bổng khuyến khích học tập được bố trí tối thiểu bằng 8% (tám phần trăm) tổng t…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q024 · test · dieu_kien · ✔ đã duyệt

**Hỏi:** Trường hợp nào sinh viên bị hủy bỏ và phải bồi hoàn học bổng?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1018_2026_hoc_bong#vb-d15` [1018/QĐ-ĐHĐL - Điều 15]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương III - HỌC BỔNG DU HỌC | Điều 15. Huỷ bỏ và bồi hoàn học bổng Sinh viên sẽ bị huỷ bỏ và bồi hoàn 100% học bổng trong các trường hợp sau: 1. Không hoàn thành chương trình học tập. 2. Không trở về nước đúng thời hạn quy định. 3. Vi phạm các quy định của các đối tác nước ngoài hoặc pháp luật của nước sở tại, của Nhà nước Việt Nam và của Trường Đại học Điện lực trong quá trình đi du …

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1018_2026_hoc_bong#vb-d15` [1018/QĐ-ĐHĐL - Điều 15]
2. ⬜ `1018_2026_hoc_bong#vb-d16` [1018/QĐ-ĐHĐL - Điều 16]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương III - HỌC BỔNG DU HỌC | Điều 16. Xứ lý kỷ luật 1. Sinh viên bị huỷ bỏ và thu hồi học bổng du học sẽ không được đăng ký tham gia chương trình học bổng du học các năm tới của Nhà trườ…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p7` [1835/QĐ-ĐHĐL - Điều 20, Khoản 8]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 8 Trường hợp đặc biệt, Hiệu trưởng quyết định việc công nhận kết quả các học phần đã đạt cho sinh viên. e) Hủ…
4. ⬜ `1018_2026_hoc_bong#vb-d22` [1018/QĐ-ĐHĐL - Điều 22]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương IV - HỌC BỔNG TÀI TRỢ | Điều 22. Điều kiện, tiêu chuẩn, mức học bổng và phương thức chi trả học bổng tài trợ 1. Điều kiện được xét, cấp học bổng a) Trong năm học hoặc kỳ xét học bổn…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d15-p3` [1835/QĐ-ĐHĐL - Điều 15, Khoản 3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 15. Nghỉ học tạm thời và tiếp nhận trở lại học | Khoản 3 Quá thời gian quy định sinh viên không làm hồ sơ xin tiếp nhận trở lại học coi như sinh vi…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q025 · dev · khai_niem · ✔ đã duyệt

**Hỏi:** Cố vấn học tập có nhiệm vụ gì trong quản lý lớp sinh viên?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1628_2026_co_van_hoc_tap#vb-d8-p1` [1628/QĐ-ĐHĐL - Điều 8, Khoản 1-5]
  > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 8. Quản lý lớp sinh viên | Khoản 1-5 1. Tiếp nhận danh sách sinh viên (rên hệ thống phân mêm quản lý đào tạo của Trường). Quản lý và bảo mật các thông tin cá nhân của sinh viên theo quy định của Luật Bảo vệ dữ liệu cá nhân và các quy định pháp luật liên quan. Đôn đốc sinh viên cập nhật thông tin đầy đủ theo quy định. 2. Tổ chức kiện toàn ban cán sự lớ…
- `1628_2026_co_van_hoc_tap#vb-d8-p2` [1628/QĐ-ĐHĐL - Điều 8, Khoản 6-12]
  > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 8. Quản lý lớp sinh viên | Khoản 6-12 6. Cung cấp thông tin và khuyến khích, động viên sinh viên tham gia các phong trào, hoạt động (ngoại khóa, đoàn thể, xã hội, học thuật, văn thể Mỹ, cuộc thï...); phối hợp, hỗ trợ Khoa, Đoàn thanh niên, các đơn vị chức năng và Nhà trường tổ chức các phong trào, hoạt động (ngoại khóa, đoàn thể, xã hội, học thuật, vă…
- `1628_2026_co_van_hoc_tap#vb-d8-p3` [1628/QĐ-ĐHĐL - Điều 8, Khoản 13-15]
  > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 8. Quản lý lớp sinh viên | Khoản 13-15 13. Hỗ trợ khảo sát, lấy ý kiến phản hồi của sinh viên; đôn đốc, nhắc nhở sinh viên chấp hành nghĩa vụ nộp học phí, nghĩa vụ công dân tham gia BHYT, BHTT... theo quy định. 14. Phối hợp với các phòng chức năng hướng dẫn sinh viên sử dụng cổng thông tin (khai thác thông tin, đăng ký môn học, theo dõi kết quả học tậ…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `1628_2026_co_van_hoc_tap#vb-d16-p1` [1628/QĐ-ĐHĐL - Điều 16, Khoản 1-2]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương IV - TỔ CHỨC THỰC HIỆN | Điều 16. Trách nhiệm thực hiện | Khoản 1-2 1. Khoa quản lý Cố vấn học tập a) Chịu trách nhiệm trước Hiệu trưởng về việc phân công viên chức giảng dạy thực hiện nhiệm vụ…
2. ✅ `1628_2026_co_van_hoc_tap#vb-d8-p1` [1628/QĐ-ĐHĐL - Điều 8, Khoản 1-5]
3. ✅ `1628_2026_co_van_hoc_tap#vb-d8-p2` [1628/QĐ-ĐHĐL - Điều 8, Khoản 6-12]
4. ⬜ `1628_2026_co_van_hoc_tap#vb-d12-p2` [1628/QĐ-ĐHĐL - Điều 12, Khoản 5]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 12. Tổ chức họp lớp | Khoản 5 5. Nội dung của từng buổi họp lớp định kỳ a) Nội dung buổi họp đầu tiên đối với sinh viên năm thứ nhất - Công bố ban cán sự…
5. ⬜ `1628_2026_co_van_hoc_tap#vb-d12-p3` [1628/QĐ-ĐHĐL - Điều 12, Khoản 5]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 12. Tổ chức họp lớp | Khoản 5 - Hướng dẫn sinh viên những điều cần lưu ý về phương pháp học tập, phương pháp nghiên cứu khoa học để đạt được hiệu quả tối…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q026 · test · dieu_kien · ✔ đã duyệt

**Hỏi:** Tiêu chuẩn để làm cố vấn học tập là gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1628_2026_co_van_hoc_tap#vb-d5` [1628/QĐ-ĐHĐL - Điều 5]
  > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 5. Tiêu chuẩn cố vấn học tập 1. Cố vấn học tập là giảng viên đã hết thời gian tập sự, tốt nghiệp ngành phù hợp với ngành của sinh viên được giao nhiệm vụ CVHT và đang làm việc trực tiếp tại Trường. 2. Có tư cách đạo đức tốt, tinh thần trách nhiệm cao và nhiệt tình trong công tác. Luôn gần gũi, hoà nhã và nhiệt tình, thân thiện với sinh viên. 3. Hiểu biết về đ…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1628_2026_co_van_hoc_tap#vb-d5` [1628/QĐ-ĐHĐL - Điều 5]
2. ⬜ `1628_2026_co_van_hoc_tap#vb-d15` [1628/QĐ-ĐHĐL - Điều 15]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương III - QUYỀN LỢI, KHEN THƯỞNG VÀ KỶ LUẬT | Điều 15. Khen thưởng và kỷ luật 1. Mức độ hoàn thành nhiệm vụ của viên chức và đơn vị tham gia công tác cố vấn học tập là một trong các tiêu chuẩn đề x…
3. ⬜ `1628_2026_co_van_hoc_tap#vb-d2` [1628/QĐ-ĐHĐL - Điều 2]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 2. Giải thích từ ngữ Trong Quy định này, các từ ngữ dưới đây được hiểu như sau: 1. Công tác cố vấn học tập là hoạt động giáo dục, tư vấn, hỗ trợ và hướng dẫn sin…
4. ⬜ `1628_2026_co_van_hoc_tap#vb-d3` [1628/QĐ-ĐHĐL - Điều 3]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Mục đích của công tác cố vấn học tập 1. Là căn cứ đề quản lý, tổ chức các hoạt động cố vấn học tập của Trường. 2. Tăng cường công tác quản lý, hỗ trợ và tư vấ…
5. ⬜ `1628_2026_co_van_hoc_tap#vb-d4` [1628/QĐ-ĐHĐL - Điều 4]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 4. Nguyên tắc thực hiện 1. Nội dung tư vấn phải trung thực, chính xác, không trái pháp luật, quy chế và quy định hiện hành. 2. Bảo đảm quyền lợi hợp pháp, an toà…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q027 · dev · thu_tuc · ✔ đã duyệt

**Hỏi:** Cố vấn học tập tổ chức họp lớp như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1628_2026_co_van_hoc_tap#vb-d12-p1` [1628/QĐ-ĐHĐL - Điều 12, Khoản 1-4]
  > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 12. Tổ chức họp lớp | Khoản 1-4 1. Thời gian thực hiện: cố vấn học tập tổ chức họp lớp định kỳ 1 tháng/1 lần để sinh hoạt với lớp các nội dung theo quy định. Cố vấn học tập cần thông báo lịch sinh hoạt lớp đến người học, khoa trước khi tổ chức họp lớp I tuần. 2. Hình thức họp lớp: tùy vào điều kiện của từng lớp, CVHT quyết định hình thức tổ chức họp l…
- `1628_2026_co_van_hoc_tap#vb-d12-p2` [1628/QĐ-ĐHĐL - Điều 12, Khoản 5]
  > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 12. Tổ chức họp lớp | Khoản 5 5. Nội dung của từng buổi họp lớp định kỳ a) Nội dung buổi họp đầu tiên đối với sinh viên năm thứ nhất - Công bố ban cán sự lớp do Nhà trường chỉ định. Phân công nhiệm vụ cụ thể cho ban cán sự lớp. - Phổ biến các nội dung liên quan theo quy định tại Điều 8, Điều 9, Điều 10 và Điều 11 của Quy định này đến quá trình học tập…
- `1628_2026_co_van_hoc_tap#vb-d12-p3` [1628/QĐ-ĐHĐL - Điều 12, Khoản 5]
  > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 12. Tổ chức họp lớp | Khoản 5 - Hướng dẫn sinh viên những điều cần lưu ý về phương pháp học tập, phương pháp nghiên cứu khoa học để đạt được hiệu quả tối ưu trong học kỳ. - Đối với sinh viên năm thứ tư hướng dẫn sinh viên đăng ký thực tập môn học, thực tập tốt nghiệp; hướng dẫn sinh viên chuẩn bị hồ sơ và điều kiện tốt nghiệp (/u ý tổng số tín chỉ tíc…
- `1628_2026_co_van_hoc_tap#vb-d12-p4` [1628/QĐ-ĐHĐL - Điều 12, Khoản 5]
  > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 12. Tổ chức họp lớp | Khoản 5 - Thực hiện các chủ đề tuyên truyền, giáo dục chính trị, tư tưởng, đạo đức, lối sống theo kế hoạch của Nhà trường. đ) Họp đột xuất Tùy vào tình hình cụ thể của từng lớp hoặc theo yêu cầu của cấp có thâm quyền, CVHT có thể triển khai họp đột xuất để giải quyết các yêu cầu của Khoa, Nhà trường và lớp như: họp xem xét, xử lý…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1628_2026_co_van_hoc_tap#vb-d12-p1` [1628/QĐ-ĐHĐL - Điều 12, Khoản 1-4]
2. ✅ `1628_2026_co_van_hoc_tap#vb-d12-p4` [1628/QĐ-ĐHĐL - Điều 12, Khoản 5]
3. ✅ `1628_2026_co_van_hoc_tap#vb-d12-p2` [1628/QĐ-ĐHĐL - Điều 12, Khoản 5]
4. ✅ `1628_2026_co_van_hoc_tap#vb-d12-p3` [1628/QĐ-ĐHĐL - Điều 12, Khoản 5]
5. ⬜ `1628_2026_co_van_hoc_tap#vb-d16-p1` [1628/QĐ-ĐHĐL - Điều 16, Khoản 1-2]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương IV - TỔ CHỨC THỰC HIỆN | Điều 16. Trách nhiệm thực hiện | Khoản 1-2 1. Khoa quản lý Cố vấn học tập a) Chịu trách nhiệm trước Hiệu trưởng về việc phân công viên chức giảng dạy thực hiện nhiệm vụ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q028 · dev · tu_khoa · ✔ đã duyệt

**Hỏi:** Thẻ sinh viên điện tử trên App OneUni được dùng như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1800_2026_van_hoa_hoc_duong#vb-d7` [1800/QĐ-ĐHĐL - Điều 7]
  > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương II - QUY ĐỊNH VĂN HÓA HỌC ĐƯỜNG | Điều 7. Quy định thẻ người học và tài khoản điện tử 1. Mỗi người học được cấp một tài khoản định danh điện tử trên công thông tin sinh viên, trong đó có tích hợp thẻ người học. Thẻ người học là thẻ điện tử tích hợp trên ứng dụng di động chính thức của Trường Đại học Điện lực (App OneUni). 2. Người học phải xuất trình thẻ điện tử đã…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1800_2026_van_hoa_hoc_duong#vb-d7` [1800/QĐ-ĐHĐL - Điều 7]
2. ⬜ `1314_2026_quy_che_ctsv#vb-d11` [1314/QĐ-ĐHĐL - Điều 11]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương II - NỘI DUNG CÔNG TÁC SINH VIÊN | Mục 3 - CÔNG TÁC QUẢN LÝ SINH VIÊN | Điều 11. Tổ chức, hành chính 1. Tổ chức tiếp nhận thí sinh trúng tuyến, sắp xếp sinh viên vào các lớp; chỉ định Ban Cán sự lâm …
3. ⬜ `1314_2026_quy_che_ctsv#vb-d32-p2` [1314/QĐ-ĐHĐL - Điều 32, Khoản 6]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương V - TRÁCH NHIỆM CỦA TỔ CHỨC, CÁ NHÂN TRONG CÔNG TÁC SINH VIÊN | Điều 32. Trách nhiệm của Nhà trường | Khoản 6 6. Đánh giá thực hiện công tác sinh viên a) Đánh giá công tác sinh viên của nhà trường đư…
4. ⬜ `1314_2026_quy_che_ctsv#vb-d18-p3` [1314/QĐ-ĐHĐL - Điều 18, Khoản 4-8]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương III - NHIỆM VỤ, TRÁCH NHIỆM VÀ QUYỀN CỦA SINH VIÊN | Điều 18. Quyền của sinh viên | Khoản 4-8 4. Được hưởng các chế độ, chính sách, được xét nhận học bổng khuyến khích học tập, học bổng do các tổ chứ…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d17` [1835/QĐ-ĐHĐL - Điều 17]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 17. Trao đỗi sinh viên và hợp tác trong đào tạo 1. Trường xây dựng và ban hành quy định về việc công nhận lẫn nhau về quy trình đào tạo, nội dung đ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q029 · test · khai_niem · ✔ đã duyệt

**Hỏi:** Sinh viên cần ứng xử thế nào trên không gian mạng?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1800_2026_van_hoa_hoc_duong#vb-d14` [1800/QĐ-ĐHĐL - Điều 14]
  > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương III - QUY TẮC ỨNG XỬ CỦA NGƯỜI HỌC | Điều 14. Ứng xử trên không gian mạng TUẦN THỦ - CHUẢN MỰC - SÁNG SUỐT - TÍCH CỰC - AN TOÀN 1. Tuân thủ pháp luật, quy định của Nhà trường và các quy tắc ứng xử trên không gian mạng; chịu trách nhiệm cá nhân về tính chính xác và chuẩn mực của mọi thông tin đăng tải, chia sẻ và bình luận. 2. Khi tham gia không gian mạng, phải giao…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1800_2026_van_hoa_hoc_duong#vb-d14` [1800/QĐ-ĐHĐL - Điều 14]
2. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d13` [1800/QĐ-ĐHĐL - Điều 13]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương III - QUY TẮC ỨNG XỬ CỦA NGƯỜI HỌC | Điều 13. Ứng xử với cộng đồng GẮN KÉT - HỢP TÁC - VĂN MINH - TẬN TÂM - CỒNG HIẾN 1. Khi tham gia các hoạt động cộng đồng, người họ…
3. ⬜ `1314_2026_quy_che_ctsv#vb-d19-p2` [1314/QĐ-ĐHĐL - Điều 19, Khoản 9-10]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương III - NHIỆM VỤ, TRÁCH NHIỆM VÀ QUYỀN CỦA SINH VIÊN | Điều 19. Các hành vi sinh viên không được làm | Khoản 9-10 9, Đăng tải, bình luận, chia sẻ bài viết, hình ảnh có nội dung dung tục, bạo lực, đồi t…
4. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d10` [1800/QĐ-ĐHĐL - Điều 10]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương III - QUY TẮC ỨNG XỬ CỦA NGƯỜI HỌC | Điều 10. Ứng xử với bản thân, gia đình và bạn bè TRÁCH NHIỆM - TỰ LẬP - HIỀU NGHĨA - CHÂN THÀNH - ĐOÀN KÉT 1. Xây dựng lối sống có…
5. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d11-p1` [1800/QĐ-ĐHĐL - Điều 11, Khoản 1-4]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương III - QUY TẮC ỨNG XỬ CỦA NGƯỜI HỌC | Điều 11. Ứng xử với viên chức, nhà giáo và người lao động và khách của Nhà trường | Khoản 1-4 TÔN TRỌNG - THÂN THIỆN - LỊCH SỰ - C…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q030 · dev · dieu_kien · ✔ đã duyệt

**Hỏi:** Quy định về giữ gìn an ninh trật tự, an toàn giao thông đối với người học là gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1800_2026_van_hoa_hoc_duong#vb-d9` [1800/QĐ-ĐHĐL - Điều 9]
  > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương II - QUY ĐỊNH VĂN HÓA HỌC ĐƯỜNG | Điều 9. Quy định về giữ gìn an ninh trật tự, an toàn giao thông 1. Chấp hành nghiêm chỉnh pháp luật, nội quy, quy chế của Nhà trường và các đơn vị nơi học tập, thực hành, nghiên cứu, công tác; thực hiện đầy đủ các quy định về cư trú và các hoạt động tập thể. 2. Giữ gìn an ninh, trật tự trong và ngoài Nhà trường; không tụ tập gây rồ…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1800_2026_van_hoa_hoc_duong#vb-d9` [1800/QĐ-ĐHĐL - Điều 9]
2. ⬜ `1314_2026_quy_che_ctsv#vb-d15` [1314/QĐ-ĐHĐL - Điều 15]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương II - NỘI DUNG CÔNG TÁC SINH VIÊN | Mục 3 - CÔNG TÁC QUẢN LÝ SINH VIÊN | Điều 15. Bảo đảm an ninh trật tự, an toàn trường học 1. Xây dựng, ban hành và thực hiện nội quy, quy định, chương trình, kế hoạ…
3. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d1` [1800/QĐ-ĐHĐL - Điều 1]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 1. Phạm vi và đối tượng áp dụng Quy định này áp dụng đối với học sinh, sinh viên, học viên (sau đây gọi tắt là người học) các khóa học,…
4. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d8` [1800/QĐ-ĐHĐL - Điều 8]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương II - QUY ĐỊNH VĂN HÓA HỌC ĐƯỜNG | Điều 8. Quy định về bảo vệ tài sản, giữ gìn vệ sinh, cảnh quan môi trường 1. Chấp hành nghiêm túc các quy định của Nhà trường về quản…
5. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d6` [1800/QĐ-ĐHĐL - Điều 6]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương II - QUY ĐỊNH VĂN HÓA HỌC ĐƯỜNG | Điều 6. Quy định về tác phong, đạo đức, lối sống 1. Chấp hành nghiêm túc pháp luật, nội quy, quy chế của Nhà trường: thực hiện đúng g…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q031 · dev · so_lieu · ✔ đã duyệt

**Hỏi:** Tiêu chí ý thức công dân trong quan hệ cộng đồng của phiếu rèn luyện được tối đa bao nhiêu điểm?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p5` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–4.3 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 4 | Đánh giá về ý thức công dân trong quan hệ cộng đồng | 25 | | | 4.1 | Ý thức chấp hành và tham gia tuyên truyền các chủ trương của Đảng, chính sách, pháp luật của Nhà nước trong cộng đồng: Tham gia đầy đủ các hoạt động theo q…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p7` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 4–4.3 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 4 | Đánh giá về ý thức công dân trong quan hệ cộng đồng | 25 | | | | 4.1 | Ý thức chấp hành và tham gia tuyên truyền các chủ trương của Đảng, chính sách, pháp luật của Nhà nước trong cộng đồng:…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p7` [543/QĐ-ĐHĐL - Phụ lục 2]
2. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p5` [543/QĐ-ĐHĐL - Phụ lục 1]
3. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p8` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p5` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–3.2.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
5. ⬜ `331_2024_danh_gia_ren_luyen#vb-d3` [331/QĐ-ĐHĐL - Điều 3]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Nội dung đánh giá và thang điểm 1. Nội dung đánh giá KQRL của sinh viên được định lượng về ý thức, thái độ dựa trên các mặt: a) Ý…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q032 · test · so_lieu · ✔ đã duyệt

**Hỏi:** Hướng dẫn chấm điểm rèn luyện cho việc tham gia công tác cán bộ lớp, đoàn thể như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p6` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 5 | Đánh giá về ý thức và kết quả tham gia công tác cán bộ lớp, các đoàn thể, tổ chức khác trong Nhà trường hoặc sinh viên đạt được các thành tích đặc biệt trong học tập và rèn luyện | 10 | | | 5.1 | Ý thức, tinh thần, thái độ…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p8` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 5 | Đánh giá về ý thức và kết quả tham gia công tác cán bộ lớp, các đoàn thể, tổ chức khác trong Nhà trường hoặc sinh viên đạt được các thành tích đặc biệt trong học tập và rèn luyện | 10 | |…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p9` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 5.2 | Kỹ năng tổ chức, quản lý lớp; quản lý các tổ chức Đảng, Đoàn thanh niên và các tổ chức khác trong Nhà trường. Tổng điểm ở các mục 1,2,3,4 tối thiểu đạt 80 điểm trở lên. Tỷ lệ hoàn thành…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p8` [543/QĐ-ĐHĐL - Phụ lục 2]
2. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p9` [543/QĐ-ĐHĐL - Phụ lục 2]
3. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p6` [543/QĐ-ĐHĐL - Phụ lục 1]
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p6` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–3.2.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p1` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 PHỤ LỤC 2 (Kèm theo Quyết định số 543/QĐ-ĐHĐL ngày 12 tháng 3 năm 2026 của Trường Đại…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q033 · dev · khai_niem · ✔ đã duyệt

**Hỏi:** Tiêu chí tham gia hoạt động chính trị, xã hội, văn hóa, văn nghệ, thể thao trong phiếu rèn luyện gồm những gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p4` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–4.3 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 3 | Đánh giá về ý thức tham gia các hoạt động chính trị, xã hội, văn hóa, văn nghệ, thể thao, phòng chống tội phạm và các tệ nạn xã hội | 20 | | | 3.1 | Tham gia các hoạt động chính trị - xã hội (các buổi Lễ, các hoạt động tuyển…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p5` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–3.2.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 3 | Đánh giá về ý thức tham gia các hoạt động chính trị, xã hội, văn hóa, văn nghệ, thể thao, phòng chống tội phạm và các tệ nạn xã hội | 20 | | | | 3.1 | Tham gia các hoạt động chính trị - x…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p6` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–3.2.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 3.2.1 | Thực hiện hỗ trợ hoặc tham gia ban tổ chức triển khai các hoạt động cấp khoa và Đoàn thanh niên | | 2 điểm/1 hoạt động | | | 3.2.2 | Thực hiện hỗ trợ hoặc tham gia ban tổ chức triển k…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p5` [543/QĐ-ĐHĐL - Phụ lục 2]
2. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p4` [543/QĐ-ĐHĐL - Phụ lục 1]
3. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p5` [543/QĐ-ĐHĐL - Phụ lục 1]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–4.3 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 4 | Đánh giá về ý thức công …
4. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p6` [543/QĐ-ĐHĐL - Phụ lục 2]
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p7` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 4–4.3 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q034 · dev · khai_niem · ✔ đã duyệt

**Hỏi:** Công tác tư vấn học đường gồm những nội dung gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1434_2026_tu_van_hoc_duong#vb-d5-p1` [1434/QĐ-ĐHĐL - Điều 5, Khoản 1-4]
  > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 5. Nội dung công tác tư vấn học đường và công tác xã hội | Khoản 1-4 1. Tư vấn, hỗ trợ các vấn đề về học tập a) Xác định mục tiêu học tập; xây dựng kế hoạch học tập. b) Quản lý thời gian học tập; lựa chọn cách thức, phương pháp học tập. c) Giải quyết các khó khăn về học t…
- `1434_2026_tu_van_hoc_duong#vb-d5-p2` [1434/QĐ-ĐHĐL - Điều 5, Khoản 5-7]
  > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 5. Nội dung công tác tư vấn học đường và công tác xã hội | Khoản 5-7 5. Tư vấn, hỗ trợ các vấn đề về hướng nghiệp, việc làm, khởi nghiệp a) Thông tin về nghề nghiệp, ngành học, chương trình đào tạo, xu hướng thị trường lao động. b) Kỹ năng nhận thức về sở thích, nguyện vọ…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1434_2026_tu_van_hoc_duong#vb-d5-p1` [1434/QĐ-ĐHĐL - Điều 5, Khoản 1-4]
2. ✅ `1434_2026_tu_van_hoc_duong#vb-d5-p2` [1434/QĐ-ĐHĐL - Điều 5, Khoản 5-7]
3. ⬜ `1434_2026_tu_van_hoc_duong#vb-d6-p2` [1434/QĐ-ĐHĐL - Điều 6, Khoản 10]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 6. Hình thức thực hiện | Khoản 10 10. Sau khi thực hiện các hoạt động tư…
4. ⬜ `1434_2026_tu_van_hoc_duong#vb-d4` [1434/QĐ-ĐHĐL - Điều 4]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 4. Nguyên tắc thực hiện công tác tư vấn học đường, công tác xã hội và công tác cố vấn học tập cho sinh viên 1. Nội dung tư vấn phải trung th…
5. ⬜ `1434_2026_tu_van_hoc_duong#vb-d7-p1` [1434/QĐ-ĐHĐL - Điều 7, Khoản 1-3]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 7. Quy trình thực hiện | Khoản 1-3 1. Tiếp nhận, thu thập thông tin, phâ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q035 · test · thu_tuc · ✔ đã duyệt

**Hỏi:** Sinh viên có thể được tư vấn học đường qua những hình thức nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1434_2026_tu_van_hoc_duong#vb-d6-p1` [1434/QĐ-ĐHĐL - Điều 6, Khoản 1-9]
  > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 6. Hình thức thực hiện | Khoản 1-9 1. Tư vấn, hỗ trợ trực tiếp cho sinh viên hoặc nhóm sinh viên tại địa điểm phù hợp của Nhà trường và sinh viên. 2. Tư vấn, hỗ trợ sinh viên qua các kênh trực tuyến như mạng nội bộ, trang thông tin điện tử của nhà trường, hộp thư điện tử,…
- `1434_2026_tu_van_hoc_duong#vb-d6-p2` [1434/QĐ-ĐHĐL - Điều 6, Khoản 10]
  > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 6. Hình thức thực hiện | Khoản 10 10. Sau khi thực hiện các hoạt động tư vấn học đường và công tác xã hội, tổ chức hoạt động hỗ trợ phát triển, hòa nhập cộng đồng cho sinh viên bao gồm: tư vấn chính sách, phục hồi tâm lý và một số hoạt động khác.

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1434_2026_tu_van_hoc_duong#vb-d6-p1` [1434/QĐ-ĐHĐL - Điều 6, Khoản 1-9]
2. ⬜ `1434_2026_tu_van_hoc_duong#vb-d4` [1434/QĐ-ĐHĐL - Điều 4]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 4. Nguyên tắc thực hiện công tác tư vấn học đường, công tác xã hội và công tác cố vấn học tập cho sinh viên 1. Nội dung tư vấn phải trung th…
3. ✅ `1434_2026_tu_van_hoc_duong#vb-d6-p2` [1434/QĐ-ĐHĐL - Điều 6, Khoản 10]
4. ⬜ `1434_2026_tu_van_hoc_duong#vb-d7-p2` [1434/QĐ-ĐHĐL - Điều 7, Khoản 4-5]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 7. Quy trình thực hiện | Khoản 4-5 4. Kết thúc Kế hoạch công tác tư vấn …
5. ⬜ `1434_2026_tu_van_hoc_duong#vb-d7-p1` [1434/QĐ-ĐHĐL - Điều 7, Khoản 1-3]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 7. Quy trình thực hiện | Khoản 1-3 1. Tiếp nhận, thu thập thông tin, phâ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q036 · dev · khai_niem · ✔ đã duyệt

**Hỏi:** Nguyên tắc thực hiện công tác tư vấn học đường và công tác xã hội là gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1434_2026_tu_van_hoc_duong#vb-d4` [1434/QĐ-ĐHĐL - Điều 4]
  > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 4. Nguyên tắc thực hiện công tác tư vấn học đường, công tác xã hội và công tác cố vấn học tập cho sinh viên 1. Nội dung tư vấn phải trung thực, chính xác, không trái pháp luật, quy chế và quy định hiện hành. 2. Bảo đảm quyền lợi hợp pháp, an toàn và bảo mật thông tin, quyền được tham gia, tự nguyện, tự quyết định của sinh viên. 3. Sinh vi…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1434_2026_tu_van_hoc_duong#vb-d4` [1434/QĐ-ĐHĐL - Điều 4]
2. ⬜ `1434_2026_tu_van_hoc_duong#vb-d7-p1` [1434/QĐ-ĐHĐL - Điều 7, Khoản 1-3]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 7. Quy trình thực hiện | Khoản 1-3 1. Tiếp nhận, thu thập thông tin, phâ…
3. ⬜ `1434_2026_tu_van_hoc_duong#vb-d5-p1` [1434/QĐ-ĐHĐL - Điều 5, Khoản 1-4]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 5. Nội dung công tác tư vấn học đường và công tác xã hội | Khoản 1-4 1. …
4. ⬜ `1434_2026_tu_van_hoc_duong#vb-d7-p2` [1434/QĐ-ĐHĐL - Điều 7, Khoản 4-5]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 7. Quy trình thực hiện | Khoản 4-5 4. Kết thúc Kế hoạch công tác tư vấn …
5. ⬜ `1434_2026_tu_van_hoc_duong#vb-d6-p1` [1434/QĐ-ĐHĐL - Điều 6, Khoản 1-9]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 6. Hình thức thực hiện | Khoản 1-9 1. Tư vấn, hỗ trợ trực tiếp cho sinh …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q037 · dev · so_lieu · ✔ đã duyệt

**Hỏi:** Kết quả rèn luyện được xếp loại thế nào theo thang điểm?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `331_2024_danh_gia_ren_luyen#vb-d6` [331/QĐ-ĐHĐL - Điều 6]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương III - PHÂN LOẠI KẾT QUẢ RÈN LUYỆN | Điều 6. Phân loại kết quả rèn luyện 1. Kết quả rèn luyện được phân thành các loại: Xuất sắc, Tốt, Khá, Trung bình, Yếu và Kém. 2. Các mức xếp loại KQRL: a) Loại Xuất sắc: Từ 90 đến 100 điểm b) Loại Tốt: Từ 80 đến 89 điểm c) Loại Khá: Từ 65 đến 79 điểm d) Loại Trung bình: Từ 50 đến 64 điểm e) Loại Yếu: Từ 35 đến 49 điểm f) Loại…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `331_2024_danh_gia_ren_luyen#vb-d6` [331/QĐ-ĐHĐL - Điều 6]
2. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
3. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p2` [543/QĐ-ĐHĐL - Phụ lục 1]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–2.2.4 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 1.4 | Tinh thần vượt khó, …
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d23-p4` [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 8-9 8. Sinh viên được xếp loại học lực theo điểm trung bình học kỳ, điểm trung bình năm học hoặc …
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p3` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q038 · test · khai_niem · ✔ đã duyệt

**Hỏi:** Kết quả rèn luyện được sử dụng vào những việc gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `331_2024_danh_gia_ren_luyen#vb-d10` [331/QĐ-ĐHĐL - Điều 10]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 10. Sử dụng kết quả rèn luyện 1. KQRL của sinh viên được sử dụng trong việc xét duyệt: học bổng, xét khen thưởng, kỷ luật, ngừng học, thôi học, xét lưu trú ký túc xá và các ưu tiên khác theo quy định của Trường. 2. KQRL của sinh viên được lưu trong hồ sơ quản lý sinh viên của Trường, làm căn cứ để xét điều…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `331_2024_danh_gia_ren_luyen#vb-d10` [331/QĐ-ĐHĐL - Điều 10]
2. ⬜ `331_2024_danh_gia_ren_luyen#vb-d11` [331/QĐ-ĐHĐL - Điều 11]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 11. Giải quyết kiến nghị, phản ảnh, khiếu nại Sinh viên có quyền khiếu nại kết quả rèn luyện trong vòng 05 …
3. ⬜ `331_2024_danh_gia_ren_luyen#vb-d9` [331/QĐ-ĐHĐL - Điều 9]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 9. Thời gian và kết quả đánh giá 1. Thời gian đánh giá KQRL của sinh viên được tiến hành định kỳ theo học k…
4. ⬜ `331_2024_danh_gia_ren_luyen#vb-d8-p2` [331/QĐ-ĐHĐL - Điều 8]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 8. Quy trình đánh giá kết quả rèn luyện | TT | Nội dung công việc | Đơn vị thực hiện | Đơn vị phối hợp | Kế…
5. ⬜ `331_2024_danh_gia_ren_luyen#vb-d7-p1` [331/QĐ-ĐHĐL - Điều 7, Khoản 1-8]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương III - PHÂN LOẠI KẾT QUẢ RÈN LUYỆN | Điều 7. Phân loại để đánh giá kết quả rèn luyện | Khoản 1-8 1. Trong học kỳ đánh giá, sinh viên bị kỷ luật mức khiển trách, khi …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q039 · dev · thu_tuc · ✔ đã duyệt

**Hỏi:** Quy trình đánh giá kết quả rèn luyện diễn ra như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `331_2024_danh_gia_ren_luyen#vb-d8-p1` [331/QĐ-ĐHĐL - Điều 8]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 8. Quy trình đánh giá kết quả rèn luyện | TT | Nội dung công việc | Đơn vị thực hiện | Đơn vị phối hợp | Kết quả thực hiện | Thời gian thực hiện | Ghi chú | |---|---|---|---|---|---|---| | 1 | Kế hoạch đánh giá kết quả rèn luyện học kỳ/năm học | Phòng CTSV | Các khoa QLCTĐT, ĐT, KT&ĐBCL, KHTC, QLKH&HTQT, Đ…
- `331_2024_danh_gia_ren_luyen#vb-d8-p2` [331/QĐ-ĐHĐL - Điều 8]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 8. Quy trình đánh giá kết quả rèn luyện | TT | Nội dung công việc | Đơn vị thực hiện | Đơn vị phối hợp | Kết quả thực hiện | Thời gian thực hiện | Ghi chú | |---|---|---|---|---|---|---| | 4 | Hội đồng cấp khoa đánh giá KQRL của sinh viên, duyệt kết quả rèn luyện | Lãnh đạo khoa | CVHT, Bí thư liên chi đoà…
- `331_2024_danh_gia_ren_luyen#vb-d8-p3` [331/QĐ-ĐHĐL - Điều 8]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 8. Quy trình đánh giá kết quả rèn luyện Các đơn vị cung cấp dữ liệu theo từng học kỳ dùng làm minh chứng để thực hiện việc đánh giá KQRL sinh viên cụ thể như sau: Phòng Công tác sinh viên: Danh sách sinh viên khen thưởng, kỷ luật; danh sách cán bộ lớp theo Quyết định (mẫu 1). Phòng Đào tạo: Danh sách sinh …

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `331_2024_danh_gia_ren_luyen#vb-d8-p1` [331/QĐ-ĐHĐL - Điều 8]
2. ✅ `331_2024_danh_gia_ren_luyen#vb-d8-p2` [331/QĐ-ĐHĐL - Điều 8]
3. ✅ `331_2024_danh_gia_ren_luyen#vb-d8-p3` [331/QĐ-ĐHĐL - Điều 8]
4. ⬜ `331_2024_danh_gia_ren_luyen#vb-d10` [331/QĐ-ĐHĐL - Điều 10]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 10. Sử dụng kết quả rèn luyện 1. KQRL của sinh viên được sử dụng trong việc xét duyệt: học bổng, xét khen t…
5. ⬜ `331_2024_danh_gia_ren_luyen#vb-d9` [331/QĐ-ĐHĐL - Điều 9]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 9. Thời gian và kết quả đánh giá 1. Thời gian đánh giá KQRL của sinh viên được tiến hành định kỳ theo học k…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q040 · dev · thu_tuc · ✔ đã duyệt

**Hỏi:** Quy trình xử lý kỷ luật sinh viên gồm những bước nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `2022_2026_quy_trinh_ky_luat#vb-m5-p1` [2022/QĐ-ĐHĐL - Mục 5]
  > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 5 - NỘI DUNG QUY TRÌNH 5. NỘI DUNG QUY TRÌNH 5.1. Lưu đồ | Bước | Tiến trình | Trách nhiệm | Thời gian xử lý | Biểu mẫu | |---|---|---|---|---| | 1 | Tiếp nhận hồ sơ vi phạm của SV, rà soát và phân loại. Nhánh 1: "Hồ sơ đủ căn cứ để quyết định hình thức kỷ luật" → chuyển thẳng sang bước 6. Nhánh 2: "Hồ sơ chưa đủ căn cứ để quyết định hình thức kỷ luật" → sang bước 2. | P. CT…
- `2022_2026_quy_trinh_ky_luat#vb-m5-p2` [2022/QĐ-ĐHĐL - Mục 5]
  > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 5 - NỘI DUNG QUY TRÌNH | Bước | Tiến trình | Trách nhiệm | Thời gian xử lý | Biểu mẫu | |---|---|---|---|---| | 6 | P. CTSV trình Hiệu trưởng ký ban hành Quyết định kỷ luật SV | Hiệu trưởng, Phòng CTSV | 05 ngày | BM.09.CTSV.02 | | 7 | Phòng CTSV cập nhật lên hệ thống và lưu hồ sơ | Phòng CTSV | 02 ngày | |
- `2022_2026_quy_trinh_ky_luat#vb-m5-p3` [2022/QĐ-ĐHĐL - Mục 5]
  > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 5 - NỘI DUNG QUY TRÌNH | dòng 1–7 (Luồng trong lưu đồ: bước 1 → [nhánh "chưa đủ căn cứ"] → 2 → 3 → 4 → 5 → 6 → 7; nhánh "đủ căn cứ" của bước 1 đi thẳng tới bước 6.) 5.2. Diễn giải quy trình | Bước | Tiến trình | Trách nhiệm | Thời gian xử lý | Biểu mẫu | |---|---|---|---|---| | 1 | Tiếp nhận hồ sơ vi phạm của sinh viên, rà soát và phân loại. 1.1. Đối với các hành vi vi phạm …
- `2022_2026_quy_trinh_ky_luat#vb-m5-p4` [2022/QĐ-ĐHĐL - Mục 5]
  > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 5 - NỘI DUNG QUY TRÌNH | dòng 1–7 | Bước | Tiến trình | Trách nhiệm | Thời gian xử lý | Biểu mẫu | |---|---|---|---|---| | 3 | Đại diện lãnh đạo khoa (chủ trì) tổ chức họp với CVHT, đại diện liên chi đoàn khoa, đại diện BCS lớp để xem xét, đề xuất hình thức kỷ luật SV và báo cáo Hiệu trưởng qua Phòng CTSV. | Đại diện lãnh đạo khoa, CVHT, đại diện liên chi đoàn, đại diện BCS …
- `2022_2026_quy_trinh_ky_luat#vb-m5-p5` [2022/QĐ-ĐHĐL - Mục 5]
  > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 5 - NỘI DUNG QUY TRÌNH | dòng 1–7 | Bước | Tiến trình | Trách nhiệm | Thời gian xử lý | Biểu mẫu | |---|---|---|---|---| | 6 | Trên cơ sở kiến nghị của Hội đồng kỷ luật, Phòng CTSV trình Hiệu trưởng xem xét, ban hành quyết định kỷ luật SV. | Hiệu trưởng, Phòng CTSV | 05 ngày | BM.09.CTSV.02 | | 7 | Phòng CTSV cập nhật thông tin về QĐ kỷ luật sinh viên lên hệ thống và lưu hồ …
- `1314_2026_quy_che_ctsv#vb-d29-p1` [1314/QĐ-ĐHĐL - Điều 29, Khoản 1]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 29. Trình tự và hồ sơ xử lý kỷ luật | Khoản 1 1. Trình tự xử lý kỷ luật a) Phòng Công tác Sinh viên tiếp nhận hồ sơ, thông tin vi phạm của sinh viên. Thu thập thêm thông tin liên quan đến sự việc vi phạm (»ếu cân bổ sung hỗ sơ) và chuyển Cố vấn học tập. b) Có vấn học tập tổ chức buổi họp với sự có mặt của ban c…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `2022_2026_quy_trinh_ky_luat#vb-m5-p3` [2022/QĐ-ĐHĐL - Mục 5]
2. ✅ `2022_2026_quy_trinh_ky_luat#vb-m5-p1` [2022/QĐ-ĐHĐL - Mục 5]
3. ✅ `1314_2026_quy_che_ctsv#vb-d29-p1` [1314/QĐ-ĐHĐL - Điều 29, Khoản 1]
4. ⬜ `1314_2026_quy_che_ctsv#vb-d29-p3` [1314/QĐ-ĐHĐL - Điều 29, Khoản 2-3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 29. Trình tự và hồ sơ xử lý kỷ luật | Khoản 2-3 2. Hồ sơ xử lý kỷ luật của sinh viên: a) Bản tự kiểm điểm của si…
5. ✅ `2022_2026_quy_trinh_ky_luat#vb-m5-p5` [2022/QĐ-ĐHĐL - Mục 5]

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q041 · test · thu_tuc · ✔ đã duyệt

**Hỏi:** Hồ sơ xử lý kỷ luật sinh viên được lưu trữ ra sao?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `2022_2026_quy_trinh_ky_luat#vb-m6-p1` [2022/QĐ-ĐHĐL - Mục 6]
  > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 6 - HỒ SƠ VÀ LƯU TRỮ 6. HỒ SƠ VÀ LƯU TRỮ | STT | Tên hồ sơ/tài liệu | Mã hiệu | Nơi lưu | Hình thức lưu | Thời gian lưu | |---|---|---|---|---|---| | 1 | Tài liệu liên quan đến thông tin vi phạm của sinh viên (Biên bản xử lý vi phạm do học hộ, thi hộ,..., Quyết định xử lý vi phạm của cơ quan có thẩm quyền hoặc các văn bản ghi nhận hành vi vi phạm...). | | Phòng CTSV | Bản gi…
- `2022_2026_quy_trinh_ky_luat#vb-m6-p2` [2022/QĐ-ĐHĐL - Mục 6]
  > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 6 - HỒ SƠ VÀ LƯU TRỮ | STT | Tên hồ sơ/tài liệu | Mã hiệu | Nơi lưu | Hình thức lưu | Thời gian lưu | |---|---|---|---|---|---| | 7 | Phiếu biểu quyết của thành viên HĐKL về hình thức kỷ luật SV. | BM.07.CTSV.02 | Phòng CTSV | Bản giấy | Theo quy định của Trường ĐHĐL | | 8 | Quyết định kỷ luật SV. | BM.09.CTSV.02 | Phòng CTSV | Bản giấy + điện tử | Theo quy định của Trường Đ…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `2022_2026_quy_trinh_ky_luat#vb-m6-p1` [2022/QĐ-ĐHĐL - Mục 6]
2. ⬜ `1314_2026_quy_che_ctsv#vb-d29-p3` [1314/QĐ-ĐHĐL - Điều 29, Khoản 2-3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 29. Trình tự và hồ sơ xử lý kỷ luật | Khoản 2-3 2. Hồ sơ xử lý kỷ luật của sinh viên: a) Bản tự kiểm điểm của si…
3. ⬜ `1314_2026_quy_che_ctsv#vb-d29-p1` [1314/QĐ-ĐHĐL - Điều 29, Khoản 1]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 29. Trình tự và hồ sơ xử lý kỷ luật | Khoản 1 1. Trình tự xử lý kỷ luật a) Phòng Công tác Sinh viên tiếp nhận hồ…
4. ✅ `2022_2026_quy_trinh_ky_luat#vb-m6-p2` [2022/QĐ-ĐHĐL - Mục 6]
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d30` [1835/QĐ-ĐHĐL - Điều 30]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương V - XỬ LÝ VI PHẠM VÀ TỔ CHỨC THỰC HIỆN | Điều 30. Chế độ báo cáo, lưu trữ, công khai thông tin 1. Trước ngày 31 tháng 12 hàng năm đơn vị quản lý đào tạo chủ trì lập báo cáo trình Hiệu trưởng ph…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q042 · dev · tu_khoa · ✔ đã duyệt

**Hỏi:** Quy trình kỷ luật QT.CTSV.02 áp dụng cho đối tượng và phạm vi nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `2022_2026_quy_trinh_ky_luat#vb-m2` [2022/QĐ-ĐHĐL - Mục 2]
  > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 2. PHẠM VI VÀ ĐỐI TƯỢNG ÁP DỤNG 2.1. Phạm vi Quy trình này áp dụng đối với cá nhân và các đơn vị liên quan đến công tác kỷ luật sinh viên tại Trường Đại học Điện lực. 2.2. Đối tượng áp dụng Ban Giám hiệu; Hội đồng kỷ luật sinh viên; Các khoa quản lý sinh viên; Cố vấn học tập: Ban cán sự lớp; Sinh viên; Phòng Công tác Sinh viên, Phòng Quản lý Đào tạo, Phòng Khảo thí và Đảm bả…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `2022_2026_quy_trinh_ky_luat#vb-m5-p2` [2022/QĐ-ĐHĐL - Mục 5]
   > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 5 - NỘI DUNG QUY TRÌNH | Bước | Tiến trình | Trách nhiệm | Thời gian xử lý | Biểu mẫu | |---|---|---|---|---| | 6 | P. CTSV trình Hiệu trưởng ký ban hành Quyết định kỷ luật SV |…
2. ✅ `2022_2026_quy_trinh_ky_luat#vb-m2` [2022/QĐ-ĐHĐL - Mục 2]
3. ⬜ `2022_2026_quy_trinh_ky_luat#vb-m5-p1` [2022/QĐ-ĐHĐL - Mục 5]
   > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 5 - NỘI DUNG QUY TRÌNH 5. NỘI DUNG QUY TRÌNH 5.1. Lưu đồ | Bước | Tiến trình | Trách nhiệm | Thời gian xử lý | Biểu mẫu | |---|---|---|---|---| | 1 | Tiếp nhận hồ sơ vi phạm của…
4. ⬜ `2022_2026_quy_trinh_ky_luat#vb-m5-p5` [2022/QĐ-ĐHĐL - Mục 5]
   > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 5 - NỘI DUNG QUY TRÌNH | dòng 1–7 | Bước | Tiến trình | Trách nhiệm | Thời gian xử lý | Biểu mẫu | |---|---|---|---|---| | 6 | Trên cơ sở kiến nghị của Hội đồng kỷ luật, Phòng C…
5. ⬜ `2022_2026_quy_trinh_ky_luat#vb-m1` [2022/QĐ-ĐHĐL - Mục 1]
   > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 1. MỤC ĐÍCH Quy trình này thống nhất trình tự, thủ tục, trách nhiệm các đơn vị, cá nhân liên quan trong việc tiếp nhận, xử lý kỷ luật sinh viên. Đảm bảo việc xử lý kỷ luật được …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q043 · dev · dieu_kien · ✔ đã duyệt

**Hỏi:** Sinh viên phải mặc đồng phục trong những trường hợp nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `423_2026_trang_phuc#vb-d6` [423/QĐ-ĐHĐL - Điều 6]
  > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 6. Quy định về đồng phục 1. Tiêu chuẩn a. Đồng phục mùa hè: Áo polo (0eo mẫu quy định tại phụ lục 1), quần âu sâm màu, giày (hoặc đép quai hậu), đối với nữ có thể mặc chân váy tôi màu chiêu đài tối thiểu tới đâu gôi. b. Đồng phục mùa đông: Áo khoác (heo mẫu quy định tại phụ lục 1), quần âu sâm màu, giày (hoặc dép quai hậu), …
- `1800_2026_van_hoa_hoc_duong#vb-d5` [1800/QĐ-ĐHĐL - Điều 5]
  > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương II - QUY ĐỊNH VĂN HÓA HỌC ĐƯỜNG | Điều 5. Quy định về trang phục Trong giờ học, làm việc, tham gia các hoạt động tại Trường hoặc ngoài Trường dưới danh nghĩa là người học của Nhà trường, người học phải tuân theo các quy định sau: 1. Trang phục thường ngày a) Trang phục phải gọn gàng, lịch sự, kín đáo, nghiêm túc, phù hợp với thuần phong mỹ tục, môi trường giáo dục …

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1800_2026_van_hoa_hoc_duong#vb-d5` [1800/QĐ-ĐHĐL - Điều 5]
2. ✅ `423_2026_trang_phuc#vb-d6` [423/QĐ-ĐHĐL - Điều 6]
3. ⬜ `423_2026_trang_phuc#vb-d4` [423/QĐ-ĐHĐL - Điều 4]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 4. Nguyên tắc mặc đồng phục, trang phục và lễ phục 1. Trang phục a. Bảo đảm tính thẩm mỹ, phù hợp với giới tính, lứa tuổi của ng…
4. ⬜ `423_2026_trang_phuc#vb-d3` [423/QĐ-ĐHĐL - Điều 3]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Trang phục, đồng phục và lễ phục 1. Trang phục là quần áo (hoặc váy đối với nữ) mà người học sử dụng khi tham gia hoạt động h…
5. ⬜ `423_2026_trang_phuc#vb-d7` [423/QĐ-ĐHĐL - Điều 7]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 7. Lễ phục 1. Tiêu chuẩn a. Lễ phục Áo: sơ mi trắng, cô đức (khuyến khích mặc áo vest bên ngoài nếu trời lạnh). Nữ khuyên khíc…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q044 · test · khai_niem · ✔ đã duyệt

**Hỏi:** Lễ phục tốt nghiệp được quy định như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `423_2026_trang_phuc#vb-d7` [423/QĐ-ĐHĐL - Điều 7]
  > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 7. Lễ phục 1. Tiêu chuẩn a. Lễ phục Áo: sơ mi trắng, cô đức (khuyến khích mặc áo vest bên ngoài nếu trời lạnh). Nữ khuyên khích mặc áo dài trăng. Quần: quần âu sẫm màu (đen hoặc màu xanh đen). Giày/dép: giày hoặc dép quai hậu. b. Lễ phục tốt nghiệp Bên trong mặc lễ phục được quy định tại mục a, Điều này. Bên ngoài mặc lễ phụ…
- `423_2026_trang_phuc#pl-phuluc2` [423/QĐ-ĐHĐL - Phụ lục 2]
  > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] | Phụ lục 2 - QUY ĐỊNH VÈ LẺ PHỤC TÓT NGHIỆP (Ban hành kèm theo Quyết định số 423 /QĐÐ-ĐHDL ngày j§ tháng \3»ăm 2026 của Trường Đại học Điện lực) 1. Lễ phục tốt nghiệp kỹ sư, cử nhân - Áo: xanh tím than, logo xanh đậm, vạt cô, tay áo màu vàng, khóa áo màu đen. - Mũ: Mũ cử nhận màu xanh tím than, dây tua màu vàng. - Chất liệu: Vải polyester pha cotton (65/35). Mũ xa…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `423_2026_trang_phuc#vb-d7` [423/QĐ-ĐHĐL - Điều 7]
2. ⬜ `423_2026_trang_phuc#vb-d4` [423/QĐ-ĐHĐL - Điều 4]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 4. Nguyên tắc mặc đồng phục, trang phục và lễ phục 1. Trang phục a. Bảo đảm tính thẩm mỹ, phù hợp với giới tính, lứa tuổi của ng…
3. ✅ `423_2026_trang_phuc#pl-phuluc2` [423/QĐ-ĐHĐL - Phụ lục 2]
4. ⬜ `423_2026_trang_phuc#vb-d3` [423/QĐ-ĐHĐL - Điều 3]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Trang phục, đồng phục và lễ phục 1. Trang phục là quần áo (hoặc váy đối với nữ) mà người học sử dụng khi tham gia hoạt động h…
5. ⬜ `423_2026_trang_phuc#vb-d9` [423/QĐ-ĐHĐL - Điều 9]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương III - TỔ CHỨC THỰC HIỆN | Điều 9. Trách nhiệm thực hiện 1. Phòng Công tác Sinh viên đầu mối thực hiện tuyên truyền, nhắc nhở người học sử dụng trang phục đúng q…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q045 · dev · dieu_kien · ✔ đã duyệt

**Hỏi:** Vi phạm quy định về trang phục, đồng phục bị xử lý thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `423_2026_trang_phuc#vb-d8` [423/QĐ-ĐHĐL - Điều 8]
  > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 8. Xử lý vi phạm 1. Tùy theo tính chất, hành vi và mức độ vi phạm người học sẽ bị nhắc nhở, 7 phê bình, trừ điểm rèn luyện, và xử lý kỷ luật. : 2. Người học vi phạm sẽ không được tham gia lớp học, buổi thực hành, \ thực tập và các hoạt động (nếu hoạt động đó có quy định về trang phục, đồng phục và lễ phục); bị từ chối tiếp, …

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `423_2026_trang_phuc#vb-d8` [423/QĐ-ĐHĐL - Điều 8]
2. ⬜ `423_2026_trang_phuc#vb-d9` [423/QĐ-ĐHĐL - Điều 9]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương III - TỔ CHỨC THỰC HIỆN | Điều 9. Trách nhiệm thực hiện 1. Phòng Công tác Sinh viên đầu mối thực hiện tuyên truyền, nhắc nhở người học sử dụng trang phục đúng q…
3. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d5` [1800/QĐ-ĐHĐL - Điều 5]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương II - QUY ĐỊNH VĂN HÓA HỌC ĐƯỜNG | Điều 5. Quy định về trang phục Trong giờ học, làm việc, tham gia các hoạt động tại Trường hoặc ngoài Trường dưới danh nghĩa là người …
4. ⬜ `423_2026_trang_phuc#vb-d4` [423/QĐ-ĐHĐL - Điều 4]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 4. Nguyên tắc mặc đồng phục, trang phục và lễ phục 1. Trang phục a. Bảo đảm tính thẩm mỹ, phù hợp với giới tính, lứa tuổi của ng…
5. ⬜ `423_2026_trang_phuc#vb-d5` [423/QĐ-ĐHĐL - Điều 5]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 5. Quy định về trang phục 1. Tiêu chuẩn a. Áo: áo có ông tay, không được quá mỏng. wx`|ð98 2 b. Quần: quần dài hoặc chân váy c…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q046 · dev · khai_niem · ✔ đã duyệt

**Hỏi:** Phòng Công tác sinh viên có chức năng gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `71_2024_chuc_nang_phong_ctsv#vb-cIIm1` [71/NQ-HĐT - Chương II, Mục 1]
  > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương II - CHỨC NĂNG, NHIỆM VỤ, CƠ CẤU TỔ CHỨC | Chương II, Mục 1. Chức năng Tham mưu, giúp việc cho Hiệu trưởng, Hội đồng trường trong công tác quản lý, tổ chức thực hiện các nhiệm vụ: - Giáo dục chính trỊ, tư tưởng cho sinh viên; - Quản lý sinh viên; - Thực hiện các chế độ chính sách cho sinh viên.
- `1314_2026_quy_che_ctsv#vb-d34-p1` [1314/QĐ-ĐHĐL - Điều 34, Khoản 1-2]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương V - TRÁCH NHIỆM CỦA TỔ CHỨC, CÁ NHÂN TRONG CÔNG TÁC SINH VIÊN | Điều 34. Các đơn vị, cá nhân phụ trách công tác sinh viên | Khoản 1-2 1. Phòng Công tác Sinh viên a) Là đơn vị phụ trách công tác sinh viên, tham mưu cho Hiệu trưởng trong chỉ đạo công tác sinh viên Nhà trường. b) Tổ chức triển khai các hoạt động công tác sinh viên theo chức năng, nhiệm vụ của đơn vị được giao. c) Thường trực các Hội…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1314_2026_quy_che_ctsv#vb-d34-p1` [1314/QĐ-ĐHĐL - Điều 34, Khoản 1-2]
2. ⬜ `71_2024_chuc_nang_phong_ctsv#vb-cIm4` [71/NQ-HĐT - Chương I, Mục 4]
   > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương I - QUY ĐỊNH CHUNG | Chương I, Mục 4. Mối quan hệ công tác - Phòng Công tác sinh viên là đơn vị quản lý cấp 2 của Trường Đại học Điện lực, chịu sự chỉ đạo trực tiếp của Hiệu…
3. ⬜ `71_2024_chuc_nang_phong_ctsv#vb-cIm2` [71/NQ-HĐT - Chương I, Mục 2]
   > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương I - QUY ĐỊNH CHUNG | Chương I, Mục 2. Phạm vi điều chỉnh, đối tượng áp dụng Văn bản này quy định cụ thể chức năng, nhiệm vụ, cơ cấu tổ chức của Phòng Công tác sinh viên thuộ…
4. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d14-tr11-p1` [1089/QĐ-ĐHĐL - Điều 14, Khoản 1-4]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương IV - TỔ CHỨC THỰC HIỆN | Điều 14. Trách nhiệm thực hiện | Khoản 1-4 1. Phòng Công tác Sinh viên a) Chủ trì triển khai công tác xét miễn, giảm học phí; hỗ…
5. ⬜ `71_2024_chuc_nang_phong_ctsv#vb-cIIm3-p1` [71/NQ-HĐT - Chương II, Mục 3]
   > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương II - CHỨC NĂNG, NHIỆM VỤ, CƠ CẤU TỔ CHỨC | Chương II, Mục 3. Cơ cấu tổ chức Cơ cấu tổ chức của Phòng Công tác sinh viên thuộc Trường Đại học Điện lực bao gồm: Trưởng phòng, …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q047 · test · khai_niem · ✔ đã duyệt

**Hỏi:** Phòng Công tác sinh viên có những nhiệm vụ gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `71_2024_chuc_nang_phong_ctsv#vb-cIIm2-p1` [71/NQ-HĐT - Chương II, Mục 2]
  > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương II - CHỨC NĂNG, NHIỆM VỤ, CƠ CẤU TỔ CHỨC | Chương II, Mục 2. Nhiệm vụ 2.1. Công tác giáo dục chính trị, tư tưởng - Cập nhật chủ trương, đường lối, chính sách của Đảng, pháp luật của Nhà nước trong công tác giáo dục chính trị, tư tưởng cho sinh viên; tổ chức phổ biến cho sinh viên; - Xây dựng kế hoạch và tổ chức thực hiện các chương trình, hoạt động giáo dục, tuyên truyền…
- `71_2024_chuc_nang_phong_ctsv#vb-cIIm2-p2` [71/NQ-HĐT - Chương II, Mục 2]
  > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương II - CHỨC NĂNG, NHIỆM VỤ, CƠ CẤU TỔ CHỨC | Chương II, Mục 2. Nhiệm vụ - Thực hiện việc cấp giấy xác nhận cho sinh viên về: Vay vốn tín dụng, tạm _ANSI ;Í Ý| di. hoãn nghĩa vụ quân sự, sơ yếu lý lịch, xác nhận sinh viên, ... - Tiếp nhận và thực hiện các thủ tục di chuyển, đăng ký nghĩa vụ quân sự cho sinh viên; - Tổ chức thực hiện công tác cho sinh viên tốt nghiệp đi đào …
- `71_2024_chuc_nang_phong_ctsv#vb-cIIm2-p3` [71/NQ-HĐT - Chương II, Mục 2]
  > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương II - CHỨC NĂNG, NHIỆM VỤ, CƠ CẤU TỔ CHỨC | Chương II, Mục 2. Nhiệm vụ - Phối hợp với Đoàn Thanh niên Cộng sản Hồ Chí Minh, Hội Sinh viên và các đoàn thể khác trong Nhà trường tổ chức các hoạt động văn hóa, văn nghệ, thể dục thể thao, các hoạt động xã hội từ thiện, đền ơn đáp nghĩa và các hoạt động giáo dục ngoại khóa, hoạt động vì cộng đồng cho sinh viên; - Phối hợp với …
- `1314_2026_quy_che_ctsv#vb-d34-p1` [1314/QĐ-ĐHĐL - Điều 34, Khoản 1-2]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương V - TRÁCH NHIỆM CỦA TỔ CHỨC, CÁ NHÂN TRONG CÔNG TÁC SINH VIÊN | Điều 34. Các đơn vị, cá nhân phụ trách công tác sinh viên | Khoản 1-2 1. Phòng Công tác Sinh viên a) Là đơn vị phụ trách công tác sinh viên, tham mưu cho Hiệu trưởng trong chỉ đạo công tác sinh viên Nhà trường. b) Tổ chức triển khai các hoạt động công tác sinh viên theo chức năng, nhiệm vụ của đơn vị được giao. c) Thường trực các Hội…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1314_2026_quy_che_ctsv#vb-d34-p1` [1314/QĐ-ĐHĐL - Điều 34, Khoản 1-2]
2. ⬜ `1314_2026_quy_che_ctsv#vb-d34-p3` [1314/QĐ-ĐHĐL - Điều 34, Khoản 6]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương V - TRÁCH NHIỆM CỦA TỔ CHỨC, CÁ NHÂN TRONG CÔNG TÁC SINH VIÊN | Điều 34. Các đơn vị, cá nhân phụ trách công tác sinh viên | Khoản 6 6. Ban cán sự lớp sinh viên a) Ban cán sự lớp sinh viên gồm lớp trư…
3. ⬜ `1628_2026_co_van_hoc_tap#vb-d16-p2` [1628/QĐ-ĐHĐL - Điều 16, Khoản 3-4]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương IV - TỔ CHỨC THỰC HIỆN | Điều 16. Trách nhiệm thực hiện | Khoản 3-4 3. Phòng Công tác Sinh viên a) Tham mưu Hiệu trưởng ban hành các quy chế, quy định có liên quan đến công tác CVHT. b) Tiếp nh…
4. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d14-tr11-p1` [1089/QĐ-ĐHĐL - Điều 14, Khoản 1-4]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương IV - TỔ CHỨC THỰC HIỆN | Điều 14. Trách nhiệm thực hiện | Khoản 1-4 1. Phòng Công tác Sinh viên a) Chủ trì triển khai công tác xét miễn, giảm học phí; hỗ…
5. ⬜ `1314_2026_quy_che_ctsv#vb-d34-p2` [1314/QĐ-ĐHĐL - Điều 34, Khoản 3-5]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương V - TRÁCH NHIỆM CỦA TỔ CHỨC, CÁ NHÂN TRONG CÔNG TÁC SINH VIÊN | Điều 34. Các đơn vị, cá nhân phụ trách công tác sinh viên | Khoản 3-5 3. Các phòng, trung tâm phụ trách công tác sinh viên a) Các phòng…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q048 · dev · khai_niem · ✔ đã duyệt

**Hỏi:** Cơ cấu tổ chức của phòng Công tác sinh viên gồm những bộ phận nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `71_2024_chuc_nang_phong_ctsv#vb-cIIm3-p1` [71/NQ-HĐT - Chương II, Mục 3]
  > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương II - CHỨC NĂNG, NHIỆM VỤ, CƠ CẤU TỔ CHỨC | Chương II, Mục 3. Cơ cấu tổ chức Cơ cấu tổ chức của Phòng Công tác sinh viên thuộc Trường Đại học Điện lực bao gồm: Trưởng phòng, không quá 02 Phó Trưởng phòng, viên chức theo đề án vị trí việc làm và người lao động. 3.1. Trưởng phòng: chịu trách nhiệm chỉ đạo, điều hành các hoạt động của đơn vị mình theo chức năng, nhiệm vụ; ph…

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `71_2024_chuc_nang_phong_ctsv#vb-cIIm3-p1` [71/NQ-HĐT - Chương II, Mục 3]
2. ⬜ `1314_2026_quy_che_ctsv#vb-d34-p3` [1314/QĐ-ĐHĐL - Điều 34, Khoản 6]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương V - TRÁCH NHIỆM CỦA TỔ CHỨC, CÁ NHÂN TRONG CÔNG TÁC SINH VIÊN | Điều 34. Các đơn vị, cá nhân phụ trách công tác sinh viên | Khoản 6 6. Ban cán sự lớp sinh viên a) Ban cán sự lớp sinh viên gồm lớp trư…
3. ⬜ `71_2024_chuc_nang_phong_ctsv#vb-cIm2` [71/NQ-HĐT - Chương I, Mục 2]
   > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương I - QUY ĐỊNH CHUNG | Chương I, Mục 2. Phạm vi điều chỉnh, đối tượng áp dụng Văn bản này quy định cụ thể chức năng, nhiệm vụ, cơ cấu tổ chức của Phòng Công tác sinh viên thuộ…
4. ⬜ `71_2024_chuc_nang_phong_ctsv#vb-cIm1` [71/NQ-HĐT - Chương I, Mục 1]
   > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương I - QUY ĐỊNH CHUNG | Chương I, Mục 1. Mục đích Là cơ sở pháp lý để tổ chức bộ máy, quy định nhiệm vụ, phân công công tác, giám sát và đánh giá kết quả thực hiện của Phòng Cô…
5. ⬜ `71_2024_chuc_nang_phong_ctsv#vb-cIm4` [71/NQ-HĐT - Chương I, Mục 4]
   > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương I - QUY ĐỊNH CHUNG | Chương I, Mục 4. Mối quan hệ công tác - Phòng Công tác sinh viên là đơn vị quản lý cấp 2 của Trường Đại học Điện lực, chịu sự chỉ đạo trực tiếp của Hiệu…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q049 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Thư viện trường mở cửa lúc mấy giờ?

Ngoài phạm vi. Hybrid top-1: `1835_2024_quy_che_dao_tao#vb-d14-p2` [1835/QĐ-ĐHĐL - Điều 14, Khoản 2]; dense_score cao nhất 0.520

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q050 · test · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Lương của giảng viên được tính như thế nào?

Ngoài phạm vi. Hybrid top-1: `1835_2024_quy_che_dao_tao#vb-d14-p1` [1835/QĐ-ĐHĐL - Điều 14, Khoản 1]; dense_score cao nhất 0.628

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q051 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Trường có bãi đỗ xe ô tô cho sinh viên không?

Ngoài phạm vi. Hybrid top-1: `1434_2026_tu_van_hoc_duong#vb-d8-p4` [1434/QĐ-ĐHĐL - Điều 8, Khoản 4]; dense_score cao nhất 0.512

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q052 · test · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Làm sao để đăng ký vào đội bóng đá của trường?

Ngoài phạm vi. Hybrid top-1: `1835_2024_quy_che_dao_tao#vb-d13-p1` [1835/QĐ-ĐHĐL - Điều 13, Khoản 1-2]; dense_score cao nhất 0.559

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q053 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Thủ tục làm hộ chiếu để đi du lịch nước ngoài là gì?

Ngoài phạm vi. Hybrid top-1: `1835_2024_quy_che_dao_tao#vb-d8-p1` [1835/QĐ-ĐHĐL - Điều 8, Khoản 1]; dense_score cao nhất 0.465

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q054 · test · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Căng tin trường bán những món gì?

Ngoài phạm vi. Hybrid top-1: `1434_2026_tu_van_hoc_duong#vb-d8-p3` [1434/QĐ-ĐHĐL - Điều 8, Khoản 3]; dense_score cao nhất 0.392

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q055 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Điểm chuẩn tuyển sinh ngành Hệ thống điện năm 2025 là bao nhiêu?

Ngoài phạm vi. Hybrid top-1: `2022_2026_quy_trinh_ky_luat#vb-m3` [2022/QĐ-ĐHĐL - Mục 3]; dense_score cao nhất 0.548

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q056 · test · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Mật khẩu wifi của trường là gì?

Ngoài phạm vi. Hybrid top-1: `1800_2026_van_hoa_hoc_duong#vb-d1` [1800/QĐ-ĐHĐL - Điều 1]; dense_score cao nhất 0.564

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q057 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Thời tiết Hà Nội tuần này thế nào?

Ngoài phạm vi. Hybrid top-1: `1835_2024_quy_che_dao_tao#vb-d15-p1` [1835/QĐ-ĐHĐL - Điều 15, Khoản 1-2]; dense_score cao nhất 0.398

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q058 · test · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Cách cài đặt Python trên máy tính?

Ngoài phạm vi. Hybrid top-1: `1800_2026_van_hoa_hoc_duong#vb-d7` [1800/QĐ-ĐHĐL - Điều 7]; dense_score cao nhất 0.360

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

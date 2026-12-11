# Phiếu duyệt golden set v2 (50 câu, đã duyệt 50/50 — eval/golden_set_v2.json)

Đã duyệt: 50/50. Nhãn là ỨNG VIÊN do Claude gợi ý; hãy đối chiếu PDF gốc.

Cách duyệt: với mỗi câu, xem các chunk nhãn có thật sự chứa câu trả lời không, và các chunk ⬜ trong
top-5 có chunk nào cũng trả lời được không (nếu có thì thêm vào nhãn). Chỉ cần báo lại theo dạng:
`q001 đúng`, `q046 thêm <chunk_id>`, `q020 bỏ <chunk_id>`, `q030 bỏ câu`. Câu không nhắc tới = đúng.

### q001 · dev · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Thời gian tối đa để hoàn thành khóa học đại học chính quy là bao lâu?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d3-p4` [1835/QĐ-ĐHĐL - Điều 3, Khoản 5]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 3. Chương trình đào tạo và thời gian học tập | Khoản 5 5. Thời gian đào tạo để sinh viên đại học chính quy hoàn thành khoá học bằng thời gian theo kế hoạch học tập chuẩn toàn khóa (quy định tại khoản 4 của Điều này) cộng thêm 2,5 năm. Sinh viên hệ vừa làm vừa học, sinh viên thuộc đối tượng được hưởng chính sách ưu tiên theo quy định tại Quy chế tuyên sinh đại học c…
Trích dẫn mong đợi: [1835/QĐ-ĐHĐL - Điều 3, Khoản 5]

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

### q002 · test · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Muốn phúc khảo điểm thi kết thúc học phần thì làm thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d21` [1835/QĐ-ĐHĐL - Điều 21]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 21. Tổ chức kiểm tra, thi kết thúc học phần, phúc khảo và khiếu nại điểm 1. Cuối mỗi học kỳ Trường tổ chức một kỳ thi chính và thêm 1 kỳ thi phụ (nếu có). Đối với mỗi học phần sinh viên hệ chính quy chỉ được dự thi 1 lần; sinh viên hệ vừa làm vừa học được dự thi thêm 01 lần đối với những học phần chưa đạt sau lần thi thứ nhất. Kỳ thi phụ dành cho những …
Trích dẫn mong đợi: [1835/QĐ-ĐHĐL - Điều 21]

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

### q003 · dev · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Có những hình thức kỷ luật sinh viên nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1314_2026_quy_che_ctsv#vb-d27` [1314/QĐ-ĐHĐL - Điều 27]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 27. Hình thức kỷ luật 1. Khiển trách. 2. Cảnh cáo. 3. Đình chỉ học tập có thời hạn. 4. Buộc thôi học.
Trích dẫn mong đợi: [1314/QĐ-ĐHĐL - Điều 27]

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

### q004 · dev · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Thời hiệu xử lý kỷ luật và hiệu lực của quyết định kỷ luật sinh viên là bao lâu?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1314_2026_quy_che_ctsv#vb-d31-p1` [1314/QĐ-ĐHĐL - Điều 31, Khoản 1-3]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 31. Thời hiệu, hiệu lực của quyết định kỷ luật | Khoản 1-3 1. Thời hiệu xử lý kỷ luật là mười hai (12) tháng đối với hành vi vi phạm đến mức phải kỷ luật bằng hình thức khiển trách; không áp dụng thời hiệu xử lý kỷ luật đối với các hành vi vi phạm đến mức phải kỷ luật bằng hình thức cảnh cáo trở lên. 2. Hiệu lự…
- `1314_2026_quy_che_ctsv#vb-d31-p2` [1314/QĐ-ĐHĐL - Điều 31, Khoản 4]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 31. Thời hiệu, hiệu lực của quyết định kỷ luật | Khoản 4 4. Khi hết thời hạn đình chỉ đối với hình thức kỷ luật đình chỉ học tập có thời hạn mà sinh viên không có các hành vi vi phạm đến mức độ bị xử lý kỷ luật thì sinh viên được Hiệu trưởng quyết định về việc tiếp nhận lại sinh viên. Sinh viên phải xuất trình …
Trích dẫn mong đợi: [1314/QĐ-ĐHĐL - Điều 31, Khoản 1-3], [1314/QĐ-ĐHĐL - Điều 31, Khoản 4]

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

### q005 · test · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Học bổng du học dành cho sinh viên nào và mức hưởng ra sao?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1018_2026_hoc_bong#vb-d13` [1018/QĐ-ĐHĐL - Điều 13]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương III - HỌC BỔNG DU HỌC | Điều 13. Điều kiện, tiêu chuẩn và mức học bổng du học Điều kiện, tiêu chuẩn được xét, cấp học bổng và mức học bổng du học được quy định theo từng chương trình du học do Hiệu trưởng quyết định.
Trích dẫn mong đợi: [1018/QĐ-ĐHĐL - Điều 13]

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

### q006 · dev · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Tiêu chuẩn để làm cố vấn học tập là gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1628_2026_co_van_hoc_tap#vb-d5` [1628/QĐ-ĐHĐL - Điều 5]
  > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 5. Tiêu chuẩn cố vấn học tập 1. Cố vấn học tập là giảng viên đã hết thời gian tập sự, tốt nghiệp ngành phù hợp với ngành của sinh viên được giao nhiệm vụ CVHT và đang làm việc trực tiếp tại Trường. 2. Có tư cách đạo đức tốt, tinh thần trách nhiệm cao và nhiệt tình trong công tác. Luôn gần gũi, hoà nhã và nhiệt tình, thân thiện với sinh viên. 3. Hiểu biết về đ…
Trích dẫn mong đợi: [1628/QĐ-ĐHĐL - Điều 5]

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

### q007 · dev · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Thẻ sinh viên điện tử trên App OneUni được dùng như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1800_2026_van_hoa_hoc_duong#vb-d7` [1800/QĐ-ĐHĐL - Điều 7]
  > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương II - QUY ĐỊNH VĂN HÓA HỌC ĐƯỜNG | Điều 7. Quy định thẻ người học và tài khoản điện tử 1. Mỗi người học được cấp một tài khoản định danh điện tử trên công thông tin sinh viên, trong đó có tích hợp thẻ người học. Thẻ người học là thẻ điện tử tích hợp trên ứng dụng di động chính thức của Trường Đại học Điện lực (App OneUni). 2. Người học phải xuất trình thẻ điện tử đã…
Trích dẫn mong đợi: [1800/QĐ-ĐHĐL - Điều 7]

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

### q008 · dev · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Công tác tư vấn học đường gồm những nội dung gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1434_2026_tu_van_hoc_duong#vb-d5-p1` [1434/QĐ-ĐHĐL - Điều 5, Khoản 1-4]
  > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 5. Nội dung công tác tư vấn học đường và công tác xã hội | Khoản 1-4 1. Tư vấn, hỗ trợ các vấn đề về học tập a) Xác định mục tiêu học tập; xây dựng kế hoạch học tập. b) Quản lý thời gian học tập; lựa chọn cách thức, phương pháp học tập. c) Giải quyết các khó khăn về học t…
- `1434_2026_tu_van_hoc_duong#vb-d5-p2` [1434/QĐ-ĐHĐL - Điều 5, Khoản 5-7]
  > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 5. Nội dung công tác tư vấn học đường và công tác xã hội | Khoản 5-7 5. Tư vấn, hỗ trợ các vấn đề về hướng nghiệp, việc làm, khởi nghiệp a) Thông tin về nghề nghiệp, ngành học, chương trình đào tạo, xu hướng thị trường lao động. b) Kỹ năng nhận thức về sở thích, nguyện vọ…
Trích dẫn mong đợi: [1434/QĐ-ĐHĐL - Điều 5, Khoản 1-4], [1434/QĐ-ĐHĐL - Điều 5, Khoản 5-7]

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

### q009 · test · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Lễ phục tốt nghiệp được quy định như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `423_2026_trang_phuc#vb-d7` [423/QĐ-ĐHĐL - Điều 7]
  > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 7. Lễ phục 1. Tiêu chuẩn a. Lễ phục Áo: sơ mi trắng, cô đức (khuyến khích mặc áo vest bên ngoài nếu trời lạnh). Nữ khuyên khích mặc áo dài trăng. Quần: quần âu sẫm màu (đen hoặc màu xanh đen). Giày/dép: giày hoặc dép quai hậu. b. Lễ phục tốt nghiệp Bên trong mặc lễ phục được quy định tại mục a, Điều này. Bên ngoài mặc lễ phụ…
- `423_2026_trang_phuc#pl-phuluc2` [423/QĐ-ĐHĐL - Phụ lục 2]
  > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] | Phụ lục 2 - QUY ĐỊNH VÈ LẺ PHỤC TÓT NGHIỆP (Ban hành kèm theo Quyết định số 423 /QĐÐ-ĐHDL ngày j§ tháng \3»ăm 2026 của Trường Đại học Điện lực) 1. Lễ phục tốt nghiệp kỹ sư, cử nhân - Áo: xanh tím than, logo xanh đậm, vạt cô, tay áo màu vàng, khóa áo màu đen. - Mũ: Mũ cử nhận màu xanh tím than, dây tua màu vàng. - Chất liệu: Vải polyester pha cotton (65/35). Mũ xa…
Trích dẫn mong đợi: [423/QĐ-ĐHĐL - Điều 7], [423/QĐ-ĐHĐL - Phụ lục 2]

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

### q010 · dev · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Phòng Công tác sinh viên có chức năng gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `71_2024_chuc_nang_phong_ctsv#vb-cIIm1` [71/NQ-HĐT - Chương II, Mục 1]
  > [71/NQ-HĐT - Quy định chức năng, nhiệm vụ, cơ cấu tổ chức phòng CTSV] Chương II - CHỨC NĂNG, NHIỆM VỤ, CƠ CẤU TỔ CHỨC | Chương II, Mục 1. Chức năng Tham mưu, giúp việc cho Hiệu trưởng, Hội đồng trường trong công tác quản lý, tổ chức thực hiện các nhiệm vụ: - Giáo dục chính trỊ, tư tưởng cho sinh viên; - Quản lý sinh viên; - Thực hiện các chế độ chính sách cho sinh viên.
- `1314_2026_quy_che_ctsv#vb-d34-p1` [1314/QĐ-ĐHĐL - Điều 34, Khoản 1-2]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương V - TRÁCH NHIỆM CỦA TỔ CHỨC, CÁ NHÂN TRONG CÔNG TÁC SINH VIÊN | Điều 34. Các đơn vị, cá nhân phụ trách công tác sinh viên | Khoản 1-2 1. Phòng Công tác Sinh viên a) Là đơn vị phụ trách công tác sinh viên, tham mưu cho Hiệu trưởng trong chỉ đạo công tác sinh viên Nhà trường. b) Tổ chức triển khai các hoạt động công tác sinh viên theo chức năng, nhiệm vụ của đơn vị được giao. c) Thường trực các Hội…
Trích dẫn mong đợi: [71/NQ-HĐT - Chương II, Mục 1], [1314/QĐ-ĐHĐL - Điều 34, Khoản 1-2]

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

### q011 · dev · dieu_khoan_le · ✔ đã duyệt

**Hỏi:** Kết quả rèn luyện được sử dụng vào những việc gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `331_2024_danh_gia_ren_luyen#vb-d10` [331/QĐ-ĐHĐL - Điều 10]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 10. Sử dụng kết quả rèn luyện 1. KQRL của sinh viên được sử dụng trong việc xét duyệt: học bổng, xét khen thưởng, kỷ luật, ngừng học, thôi học, xét lưu trú ký túc xá và các ưu tiên khác theo quy định của Trường. 2. KQRL của sinh viên được lưu trong hồ sơ quản lý sinh viên của Trường, làm căn cứ để xét điều…
Trích dẫn mong đợi: [331/QĐ-ĐHĐL - Điều 10]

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

### q012 · dev · bang_cong_thuc · ✔ đã duyệt

**Hỏi:** Điểm chữ B+ quy đổi sang thang điểm 4 là bao nhiêu?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d20-p2` [1835/QĐ-ĐHĐL - Điều 20, Khoản 2-5]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 2-5 2. Đối với các học phần thực hành: Sinh viên phải tham dự đầy đủ các bài thực hành. Điểm trung bình cộng của điểm các bài thực hành trong học phần được làm tròn đến một chữ số thập phân là điểm của học phần thực hành. Số lượng các bài thực hành phải được quy định trong đề cương chi tiết học phần được Hiệ…
Trích dẫn mong đợi: [1835/QĐ-ĐHĐL - Điều 20, Khoản 2-5]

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

### q013 · dev · bang_cong_thuc · ✔ đã duyệt

**Hỏi:** Điểm trung bình học kỳ được tính theo công thức nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d23-p2` [1835/QĐ-ĐHĐL - Điều 23, Khoản 1-3]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 1-3 A = (Σ(i=1..N) a_i * n_i) / (Σ(i=1..N) n_i) Trong đó: - A là điểm trung bình - a_i là điểm học phần của học phần thứ i - n_i là số tín chỉ của học phần thứ i - N là tổng số học phần
- `1835_2024_quy_che_dao_tao#vb-d23-p3` [1835/QĐ-ĐHĐL - Điều 23, Khoản 4-7]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 4-7 4. Điểm trung bình học kỳ là điểm trung bình có trọng số của các học phần mà sinh viên đăng ký học trong học kỳ đó, gồm cả học phần học lần đầu và học phần học lại, học cải thiện. Điểm trung bình học kỳ dùng để xét học bổng khuyến khích học tập, khen thưởng, xét cảnh báo học tập, xét thôi học…
Trích dẫn mong đợi: [1835/QĐ-ĐHĐL - Điều 23, Khoản 1-3], [1835/QĐ-ĐHĐL - Điều 23, Khoản 4-7]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d23-p3` [1835/QĐ-ĐHĐL - Điều 23, Khoản 4-7]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d23-p1` [1835/QĐ-ĐHĐL - Điều 23, Khoản 1-3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 1-3 1. Kết quả học tập của sinh viên được đánh giá sau từng học kỳ hoặc sau từng năm học, dựa trê…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d23-p4` [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 8-9 8. Sinh viên được xếp loại học lực theo điểm trung bình học kỳ, điểm trung bình năm học hoặc …
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p1` [1835/QĐ-ĐHĐL - Điều 20, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 1 1. Đối với các học phần lý thuyết hoặc học phân hỗn hợp, điểm đánh giá một học phần (gọi là điểm học phần, …
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d24-p1` [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 1-2 Kết thúc mỗi học kỳ chính, Trường căn cứ điểm trung bình học kỳ của sinh viên để xét cảnh báo học tập. Đ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q014 · test · bang_cong_thuc · ✔ đã duyệt

**Hỏi:** Sinh viên được xếp loại học lực theo điểm trung bình thang điểm 4 như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d23-p4` [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 8-9 8. Sinh viên được xếp loại học lực theo điểm trung bình học kỳ, điểm trung bình năm học hoặc điểm trung bình tích lũy theo thang điểm 4 như sau: | Mức điểm | Xếp loại | Ghi chú | |---|---|---| | Từ 3,60 đến 4,0 | Xuất sắc | | | Từ 3,20 đến 3,59 | Giỏi | | | Từ 2,50 đến 3,19 | Khá | | | Từ 2,0…
Trích dẫn mong đợi: [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d23-p4` [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]
2. ⬜ `1314_2026_quy_che_ctsv#vb-d23-p2` [1314/QĐ-ĐHĐL - Điều 23, Khoản 3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 1 - KHEN THƯỞNG ĐỐI VỚI SINH VIÊN | Điều 23. Khen thưởng cuối khóa học | Khoản 3 3. Tiêu chuẩn xét khen thưởng a) Sinh viên giỏi toàn khóa: xếp loại …
3. ⬜ `1314_2026_quy_che_ctsv#vb-d32-p2` [1314/QĐ-ĐHĐL - Điều 32, Khoản 6]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương V - TRÁCH NHIỆM CỦA TỔ CHỨC, CÁ NHÂN TRONG CÔNG TÁC SINH VIÊN | Điều 32. Trách nhiệm của Nhà trường | Khoản 6 6. Đánh giá thực hiện công tác sinh viên a) Đánh giá công tác sinh viên của nhà trường đư…
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d23-p3` [1835/QĐ-ĐHĐL - Điều 23, Khoản 4-7]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 4-7 4. Điểm trung bình học kỳ là điểm trung bình có trọng số của các học phần mà sinh viên đăng k…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d28` [1835/QĐ-ĐHĐL - Điều 28]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 28. Cách tính điểm và xếp loại tốt nghiệp 1. Xếp hạng tốt nghiệp được xác định theo điểm trung bình tích lũy của toàn khóa học như sau: a) Loại xuất sắc đ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q015 · dev · bang_cong_thuc · ✔ đã duyệt

**Hỏi:** Sinh viên được xếp là năm thứ mấy căn cứ vào số tín chỉ tích lũy ra sao?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d23-p4` [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 8-9 8. Sinh viên được xếp loại học lực theo điểm trung bình học kỳ, điểm trung bình năm học hoặc điểm trung bình tích lũy theo thang điểm 4 như sau: | Mức điểm | Xếp loại | Ghi chú | |---|---|---| | Từ 3,60 đến 4,0 | Xuất sắc | | | Từ 3,20 đến 3,59 | Giỏi | | | Từ 2,50 đến 3,19 | Khá | | | Từ 2,0…
- `1835_2024_quy_che_dao_tao#vb-d23-p5` [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 8-9 | Trình độ | Số tín chỉ tích lũy | Chi tiết - Kĩ sư | Chi tiết - Cử nhân | |---|---|---|---| | Năm thứ ba | 2M ≤ N < 3M | 64 đến 96 | 64 đến 96 | | Năm thứ tư | 3M ≤ N < 4M | 96 đến 128 | Từ 96 trở lên | | Năm thứ năm | 4M ≤ N < 5M | Từ 128 trở lên | |
Trích dẫn mong đợi: [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d23-p4` [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]
2. ✅ `1835_2024_quy_che_dao_tao#vb-d23-p5` [1835/QĐ-ĐHĐL - Điều 23, Khoản 8-9]
3. ⬜ `1314_2026_quy_che_ctsv#vb-d32-p2` [1314/QĐ-ĐHĐL - Điều 32, Khoản 6]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương V - TRÁCH NHIỆM CỦA TỔ CHỨC, CÁ NHÂN TRONG CÔNG TÁC SINH VIÊN | Điều 32. Trách nhiệm của Nhà trường | Khoản 6 6. Đánh giá thực hiện công tác sinh viên a) Đánh giá công tác sinh viên của nhà trường đư…
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d27-p1` [1835/QĐ-ĐHĐL - Điều 27, Khoản 1-4]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương IV - XÉT VÀ CÁP BẰNG TỐT NGHIỆP | Điều 27. Công nhận tốt nghiệp | Khoản 1-4 1. Sinh viên được xét và công nhận tốt nghiệp khi có đủ các điều kiện sau: a) Tích lũy đủ học phần, số tín chỉ và hoà…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d23-p3` [1835/QĐ-ĐHĐL - Điều 23, Khoản 4-7]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 4-7 4. Điểm trung bình học kỳ là điểm trung bình có trọng số của các học phần mà sinh viên đăng k…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q016 · dev · bang_cong_thuc · ✔ đã duyệt

**Hỏi:** Các tiết học trong ngày bắt đầu và kết thúc lúc mấy giờ?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d7-p1` [1835/QĐ-ĐHĐL - Điều 7]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 7. Hình thức đào tạo I. Đào tạo chính quy: a) Hoạt động giảng dạy các học phần trong chương trình đào tạo được thực hiện tại Trường. Một số học phần thực hành, thực tập, hoạt động trải nghiệm thực tế và giảng dạy trực tuyến có thể thực hiện ngoài Trường nhưng phải được quy định trong chương trình đào tạo được Hiệu trưởng phê duyệt. Trong trường hợp đặc biệt thực hi…
- `1835_2024_quy_che_dao_tao#vb-d7-p2` [1835/QĐ-ĐHĐL - Điều 7]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 7. Hình thức đào tạo | TT | Tiết học | Giờ bắt đầu | Giờ kết thúc | Thời gian học | Thời gian nghỉ | STT tiết ghi trong TKB | |---|---|---|---|---|---|---| | 8 | Tiết 8 | 14:20 | 15:10 | 50 phút | 10 phút | 8 | | 9 | Tiết 9 | 15:20 | 16:10 | 50 phút | 05 phút | 9 | | 10 | Tiết 10 | 16:15 | 17:05 | 50 phút | | 0 | | BUỔI TỐI | | | | | | | | 11 | Tiết 11 | 17:30 | 18…
Trích dẫn mong đợi: [1835/QĐ-ĐHĐL - Điều 7]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d7-p1` [1835/QĐ-ĐHĐL - Điều 7]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d12-p1` [1835/QĐ-ĐHĐL - Điều 12, Khoản 1-3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 12. Kế hoạch giảng dạy và học tập | Khoản 1-3 1. Kế hoạch giảng dạy và học tập là việc chi tiết hóa việc tổ chức thực hiện các chương trình đào tạo…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d14-p2` [1835/QĐ-ĐHĐL - Điều 14, Khoản 2]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 14. Tổ chức giảng dạy và học tập | Khoản 2 2. Trường quy định: a) Căn cứ vào chương trình đào tạo, tiến độ đào tạo trong năm học, kế hoạch mở lớp h…
4. ✅ `1835_2024_quy_che_dao_tao#vb-d7-p2` [1835/QĐ-ĐHĐL - Điều 7]
5. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d5` [1800/QĐ-ĐHĐL - Điều 5]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương II - QUY ĐỊNH VĂN HÓA HỌC ĐƯỜNG | Điều 5. Quy định về trang phục Trong giờ học, làm việc, tham gia các hoạt động tại Trường hoặc ngoài Trường dưới danh nghĩa là người …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q017 · test · bang_cong_thuc · ✔ đã duyệt

**Hỏi:** Mức học bổng khuyến khích học tập theo từng loại là bao nhiêu?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1018_2026_hoc_bong#vb-d6-p1` [1018/QĐ-ĐHĐL - Điều 6]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương II - HỌC BỔNG KHUYẾN KHÍCH HỌC TẬP | Điều 6. Phân loại học bổng và mức học bổng khuyến khích học tập Bảng phân loại học bổng và mức học bổng khuyến khích học tập (Điều 6): | STT | Xếp loại học bổng | TBC học tập (thang điểm 4) | TBC - xếp loại | KQRL - mức điểm | KQRL - xếp loại | Mức tiền nhận học bổng | |---|---|---|---|---|---|---| | 1 | Xuất sắc | 3,60 – 4,00 | Xuất sắc | 90…
- `1018_2026_hoc_bong#vb-d6-p2` [1018/QĐ-ĐHĐL - Điều 6]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương II - HỌC BỔNG KHUYẾN KHÍCH HỌC TẬP | Điều 6. Phân loại học bổng và mức học bổng khuyến khích học tập | STT | Xếp loại học bổng | TBC học tập (thang điểm 4) | TBC - xếp loại | KQRL - mức điểm | KQRL - xếp loại | Mức tiền nhận học bổng | |---|---|---|---|---|---|---| | 3 | Khá | 2,50 – 3,19 | Khá | 65 - 79 | Khá | Học phí học kỳ | Học phí học kỳ được tính như sau: Học phí học kỳ =…
Trích dẫn mong đợi: [1018/QĐ-ĐHĐL - Điều 6]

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

### q018 · dev · bang_cong_thuc · ✔ đã duyệt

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
Trích dẫn mong đợi: [1089/QĐ-ĐHĐL - Điều 11], [1089/QĐ-ĐHĐL - Phụ lục II]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p1` [1089/QĐ-ĐHĐL - Phụ lục II]
2. ✅ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p2` [1089/QĐ-ĐHĐL - Phụ lục II]
3. ✅ `1089_2026_mien_giam_hoc_phi#vb-d11` [1089/QĐ-ĐHĐL - Điều 11]
4. ✅ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p4` [1089/QĐ-ĐHĐL - Phụ lục II]
5. ✅ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p3` [1089/QĐ-ĐHĐL - Phụ lục II]

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q019 · dev · bang_cong_thuc · ✔ đã duyệt

**Hỏi:** Quy trình xử lý kỷ luật sinh viên gồm những bước nào, ai chịu trách nhiệm?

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
Trích dẫn mong đợi: [2022/QĐ-ĐHĐL - Mục 5], [1314/QĐ-ĐHĐL - Điều 29, Khoản 1]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `2022_2026_quy_trinh_ky_luat#vb-m5-p1` [2022/QĐ-ĐHĐL - Mục 5]
2. ✅ `2022_2026_quy_trinh_ky_luat#vb-m5-p3` [2022/QĐ-ĐHĐL - Mục 5]
3. ✅ `1314_2026_quy_che_ctsv#vb-d29-p1` [1314/QĐ-ĐHĐL - Điều 29, Khoản 1]
4. ⬜ `2022_2026_quy_trinh_ky_luat#vb-m1` [2022/QĐ-ĐHĐL - Mục 1]
   > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 1. MỤC ĐÍCH Quy trình này thống nhất trình tự, thủ tục, trách nhiệm các đơn vị, cá nhân liên quan trong việc tiếp nhận, xử lý kỷ luật sinh viên. Đảm bảo việc xử lý kỷ luật được …
5. ✅ `2022_2026_quy_trinh_ky_luat#vb-m5-p5` [2022/QĐ-ĐHĐL - Mục 5]

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q020 · test · bang_cong_thuc · ✔ đã duyệt

**Hỏi:** Hồ sơ xử lý kỷ luật sinh viên được lưu trữ ở đâu và trong bao lâu?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `2022_2026_quy_trinh_ky_luat#vb-m6-p1` [2022/QĐ-ĐHĐL - Mục 6]
  > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 6 - HỒ SƠ VÀ LƯU TRỮ 6. HỒ SƠ VÀ LƯU TRỮ | STT | Tên hồ sơ/tài liệu | Mã hiệu | Nơi lưu | Hình thức lưu | Thời gian lưu | |---|---|---|---|---|---| | 1 | Tài liệu liên quan đến thông tin vi phạm của sinh viên (Biên bản xử lý vi phạm do học hộ, thi hộ,..., Quyết định xử lý vi phạm của cơ quan có thẩm quyền hoặc các văn bản ghi nhận hành vi vi phạm...). | | Phòng CTSV | Bản gi…
- `2022_2026_quy_trinh_ky_luat#vb-m6-p2` [2022/QĐ-ĐHĐL - Mục 6]
  > [2022/QĐ-ĐHĐL - Quy trình công tác kỷ luật sinh viên (QT.CTSV.02)] | Mục 6 - HỒ SƠ VÀ LƯU TRỮ | STT | Tên hồ sơ/tài liệu | Mã hiệu | Nơi lưu | Hình thức lưu | Thời gian lưu | |---|---|---|---|---|---| | 7 | Phiếu biểu quyết của thành viên HĐKL về hình thức kỷ luật SV. | BM.07.CTSV.02 | Phòng CTSV | Bản giấy | Theo quy định của Trường ĐHĐL | | 8 | Quyết định kỷ luật SV. | BM.09.CTSV.02 | Phòng CTSV | Bản giấy + điện tử | Theo quy định của Trường Đ…
Trích dẫn mong đợi: [2022/QĐ-ĐHĐL - Mục 6]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `2022_2026_quy_trinh_ky_luat#vb-m6-p1` [2022/QĐ-ĐHĐL - Mục 6]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d30` [1835/QĐ-ĐHĐL - Điều 30]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương V - XỬ LÝ VI PHẠM VÀ TỔ CHỨC THỰC HIỆN | Điều 30. Chế độ báo cáo, lưu trữ, công khai thông tin 1. Trước ngày 31 tháng 12 hàng năm đơn vị quản lý đào tạo chủ trì lập báo cáo trình Hiệu trưởng ph…
3. ⬜ `1314_2026_quy_che_ctsv#vb-d29-p1` [1314/QĐ-ĐHĐL - Điều 29, Khoản 1]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 29. Trình tự và hồ sơ xử lý kỷ luật | Khoản 1 1. Trình tự xử lý kỷ luật a) Phòng Công tác Sinh viên tiếp nhận hồ…
4. ✅ `2022_2026_quy_trinh_ky_luat#vb-m6-p2` [2022/QĐ-ĐHĐL - Mục 6]
5. ⬜ `1314_2026_quy_che_ctsv#vb-d29-p3` [1314/QĐ-ĐHĐL - Điều 29, Khoản 2-3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 29. Trình tự và hồ sơ xử lý kỷ luật | Khoản 2-3 2. Hồ sơ xử lý kỷ luật của sinh viên: a) Bản tự kiểm điểm của si…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q021 · dev · bang_cong_thuc · ✔ đã duyệt

**Hỏi:** Quy trình đánh giá kết quả rèn luyện gồm những bước nào và đơn vị nào thực hiện?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `331_2024_danh_gia_ren_luyen#vb-d8-p1` [331/QĐ-ĐHĐL - Điều 8]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 8. Quy trình đánh giá kết quả rèn luyện | TT | Nội dung công việc | Đơn vị thực hiện | Đơn vị phối hợp | Kết quả thực hiện | Thời gian thực hiện | Ghi chú | |---|---|---|---|---|---|---| | 1 | Kế hoạch đánh giá kết quả rèn luyện học kỳ/năm học | Phòng CTSV | Các khoa QLCTĐT, ĐT, KT&ĐBCL, KHTC, QLKH&HTQT, Đ…
- `331_2024_danh_gia_ren_luyen#vb-d8-p2` [331/QĐ-ĐHĐL - Điều 8]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 8. Quy trình đánh giá kết quả rèn luyện | TT | Nội dung công việc | Đơn vị thực hiện | Đơn vị phối hợp | Kết quả thực hiện | Thời gian thực hiện | Ghi chú | |---|---|---|---|---|---|---| | 4 | Hội đồng cấp khoa đánh giá KQRL của sinh viên, duyệt kết quả rèn luyện | Lãnh đạo khoa | CVHT, Bí thư liên chi đoà…
- `331_2024_danh_gia_ren_luyen#vb-d8-p3` [331/QĐ-ĐHĐL - Điều 8]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 8. Quy trình đánh giá kết quả rèn luyện Các đơn vị cung cấp dữ liệu theo từng học kỳ dùng làm minh chứng để thực hiện việc đánh giá KQRL sinh viên cụ thể như sau: Phòng Công tác sinh viên: Danh sách sinh viên khen thưởng, kỷ luật; danh sách cán bộ lớp theo Quyết định (mẫu 1). Phòng Đào tạo: Danh sách sinh …
Trích dẫn mong đợi: [331/QĐ-ĐHĐL - Điều 8]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `331_2024_danh_gia_ren_luyen#vb-d8-p2` [331/QĐ-ĐHĐL - Điều 8]
2. ✅ `331_2024_danh_gia_ren_luyen#vb-d8-p1` [331/QĐ-ĐHĐL - Điều 8]
3. ⬜ `331_2024_danh_gia_ren_luyen#vb-d7-p1` [331/QĐ-ĐHĐL - Điều 7, Khoản 1-8]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương III - PHÂN LOẠI KẾT QUẢ RÈN LUYỆN | Điều 7. Phân loại để đánh giá kết quả rèn luyện | Khoản 1-8 1. Trong học kỳ đánh giá, sinh viên bị kỷ luật mức khiển trách, khi …
4. ✅ `331_2024_danh_gia_ren_luyen#vb-d8-p3` [331/QĐ-ĐHĐL - Điều 8]
5. ⬜ `331_2024_danh_gia_ren_luyen#vb-d2` [331/QĐ-ĐHĐL - Điều 2]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 2. Nguyên tắc đánh giá 1. Thực hiện nghiêm túc quy trình và các tiêu chí đánh giá được quy định tại quy định này; đảm bảo khách quan…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q022 · dev · tinh_huong · ✔ đã duyệt

**Hỏi:** Em bị cảnh báo học tập nhiều học kỳ thì có thể bị buộc thôi học không?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d24-p1` [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 1-2 Kết thúc mỗi học kỳ chính, Trường căn cứ điểm trung bình học kỳ của sinh viên để xét cảnh báo học tập. Đơn vị quản lý đào tạo chủ trì việc xét cảnh báo học tập của sinh viên. wW“ Z VCtẾ Vị 1. Cảnh báo học tập: a) Sinh viên có điểm trung bình học kỳ dưới 0,80 ở học kỳ đầu tiên của khóa học. b) Đối với họ…
Trích dẫn mong đợi: [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d24-p1` [1835/QĐ-ĐHĐL - Điều 24, Khoản 1-2]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d24-p4` [1835/QĐ-ĐHĐL - Điều 24, Khoản 4]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 4 4. Một số lưu ý khi xử lý kết quả học tập theo tín chỉ: a) Kết quả của việc xét cảnh báo học tập phải được…
3. ⬜ `331_2024_danh_gia_ren_luyen#vb-d7-p1` [331/QĐ-ĐHĐL - Điều 7, Khoản 1-8]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương III - PHÂN LOẠI KẾT QUẢ RÈN LUYỆN | Điều 7. Phân loại để đánh giá kết quả rèn luyện | Khoản 1-8 1. Trong học kỳ đánh giá, sinh viên bị kỷ luật mức khiển trách, khi …
4. ⬜ `1314_2026_quy_che_ctsv#pl-phulucii` [1314/QĐ-ĐHĐL - Phụ lục II]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] | Phụ lục II - MỘT SÓ HÀNH VI VI PHẠM VÀ KHUNG XỬ LÝ KỶ LUẬT (Kèm theo Quyết định số /QÐ-ĐHĐL ngày tháng năm 2026 của Trường Đại học Điện lực) 1. Hành vi vi phạm ở mức độ 1, áp dụng hình thức kỷ luật khiển …
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d24-p2` [1835/QĐ-ĐHĐL - Điều 24, Khoản 3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 24. Xử lý kết quả học tập theo tín chỉ | Khoản 3 3. Quy trình, thủ tục cảnh báo học tập, buộc thôi học: | TT | Nội dung các bước công việc | Trách nhiệm th…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q023 · test · tinh_huong · ✔ đã duyệt

**Hỏi:** Em bị ốm phải điều trị dài ngày thì có được nghỉ học tạm thời và bảo lưu kết quả không?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d15-p1` [1835/QĐ-ĐHĐL - Điều 15, Khoản 1-2]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 15. Nghỉ học tạm thời và tiếp nhận trở lại học | Khoản 1-2 1. Sinh viên được xin nghỉ học tạm thời và bảo lưu kết quả đã học trong các trường hợp sau: a) Được điều động vào lực lượng vũ trang; b) Được cơ quan có thẩm quyền điều động, đại diện quốc gia tham dự các kỳ thi, giải đấu quốc tế; c) Bị ốm, thai sản hoặc tai nạn phải điều trị thời gian d…
Trích dẫn mong đợi: [1835/QĐ-ĐHĐL - Điều 15, Khoản 1-2]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d15-p1` [1835/QĐ-ĐHĐL - Điều 15, Khoản 1-2]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d15-p2` [1835/QĐ-ĐHĐL - Điều 15, Khoản 3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 15. Nghỉ học tạm thời và tiếp nhận trở lại học | Khoản 3 3. Thủ tục xin nghỉ học tạm thời, xin thôi học, tiếp nhận trở lại học a) Sinh viên xin ngh…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d15-p3` [1835/QĐ-ĐHĐL - Điều 15, Khoản 3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 15. Nghỉ học tạm thời và tiếp nhận trở lại học | Khoản 3 Quá thời gian quy định sinh viên không làm hồ sơ xin tiếp nhận trở lại học coi như sinh vi…
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p5` [1835/QĐ-ĐHĐL - Điều 20, Khoản 8]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 8 8. Một số trường hợp cụ thể: a) Hoãn thi:. Sinh viên được công nhận hoãn thi được áp dụng trong trường hợp …
5. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d3-p2` [1089/QĐ-ĐHĐL - Điều 3, Khoản 7-9]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Cơ chế xét miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | Khoản 7-9 7. Trường hợp sinh viê…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q024 · dev · tinh_huong · ✔ đã duyệt

**Hỏi:** Em muốn học thêm một ngành thứ hai song song với ngành hiện tại thì cần điều kiện gì?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1835_2024_quy_che_dao_tao#vb-d18-p1` [1835/QĐ-ĐHĐL - Điều 18, Khoản 1-3]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 18. Học cùng lúc hai chương trình | Khoản 1-3 1. Sinh viên có thể đăng ký học thêm các học phần của một chương trình đào tạo của ngành khác khi điều kiện của Trường cho phép, nhưng chỉ được hưởng các quyền lợi chính thức và được xem xét công nhận tốt nghiệp chương trình thứ hai khi đã đăng ký thành công học chương trình thứ hai theo quy định của…
- `1835_2024_quy_che_dao_tao#vb-d18-p2` [1835/QĐ-ĐHĐL - Điều 18, Khoản 4-5]
  > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 18. Học cùng lúc hai chương trình | Khoản 4-5 4. Thời gian tối đa được phép học đối với sinh viên học cùng lúc hai chương trình là thời gian tối đa quy định cho chương trình thứ nhất, quy định tại khoản 4 Điều 3 của Quy chế này. Khi học chương trình thứ hai, sinh viên được công nhận kết quả của những học phần có nội dung và khối lượng kiến thức …
Trích dẫn mong đợi: [1835/QĐ-ĐHĐL - Điều 18, Khoản 1-3], [1835/QĐ-ĐHĐL - Điều 18, Khoản 4-5]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1835_2024_quy_che_dao_tao#vb-d18-p1` [1835/QĐ-ĐHĐL - Điều 18, Khoản 1-3]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d16-p1` [1835/QĐ-ĐHĐL - Điều 16, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 16. Chuyển ngành, chuyển chuyên ngành, chuyển hình thức đào tạo trong Trường | Khoản 1 Trường xem xét việc chuyền ngành, chuyên chuyên ngành, chuyê…
3. ⬜ `1835_2024_quy_che_dao_tao#vb-d8-p2` [1835/QĐ-ĐHĐL - Điều 8, Khoản 2]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 8. Các diện sinh viên | Khoản 2 2. Sinh viên đại học vừa làm vừa học: N &ã —ờ.. Là người vừa đi làm vừa đi học để hoàn thiện kiến thức chuyên môn hoặc muốn học thêm mộ…
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d19-p1` [1835/QĐ-ĐHĐL - Điều 19, Khoản 1-3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương II - LẬP KẾ HOẠCH VÀ TỔ CHỨC GIẢNG ĐẠY | Điều 19. Chuyển trường | Khoản 1-3 1. Đối tượng chuyền trường: Sinh viên đại học chính quy, vừa làm vừa học; sinh viên đại học liên thông chính quy và v…
5. ✅ `1835_2024_quy_che_dao_tao#vb-d18-p2` [1835/QĐ-ĐHĐL - Điều 18, Khoản 4-5]

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q025 · dev · tinh_huong · ✔ đã duyệt

**Hỏi:** Nếu em nhờ người khác đi học hộ thì bị xử lý kỷ luật thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1314_2026_quy_che_ctsv#pl-phulucii` [1314/QĐ-ĐHĐL - Phụ lục II]
  > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] | Phụ lục II - MỘT SÓ HÀNH VI VI PHẠM VÀ KHUNG XỬ LÝ KỶ LUẬT (Kèm theo Quyết định số /QÐ-ĐHĐL ngày tháng năm 2026 của Trường Đại học Điện lực) 1. Hành vi vi phạm ở mức độ 1, áp dụng hình thức kỷ luật khiển trách Vi phạm các quy định về an toàn giao thông (có văn bản của cơ quan Công an gửi vê Nhà trường) 2. Hành vi vi phạm ở mức độ 2, áp dụng hình thức kỷ luật cảnh cáo a) Học hộ hoặc nhờ người khác học …
Trích dẫn mong đợi: [1314/QĐ-ĐHĐL - Phụ lục II]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1314_2026_quy_che_ctsv#pl-phulucii` [1314/QĐ-ĐHĐL - Phụ lục II]
2. ⬜ `423_2026_trang_phuc#vb-d8` [423/QĐ-ĐHĐL - Điều 8]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 8. Xử lý vi phạm 1. Tùy theo tính chất, hành vi và mức độ vi phạm người học sẽ bị nhắc nhở, 7 phê bình, trừ điểm rèn luyện, và…
3. ⬜ `1314_2026_quy_che_ctsv#vb-d26` [1314/QĐ-ĐHĐL - Điều 26]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 26. Hành vi vi phạm bị xử lý kỷ luật 1. Sinh viên có hành vi sau đây thì bị xem xét xử lý kỷ luật: a) Các hành v…
4. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p6` [1835/QĐ-ĐHĐL - Điều 20, Khoản 8]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 8 - Vi phạm nghiêm trọng kỷ luật học tập, nội quy học đường, không trung thực trong học tập đã bị xử lý theo …
5. ⬜ `1628_2026_co_van_hoc_tap#vb-d9-p2` [1628/QĐ-ĐHĐL - Điều 9, Khoản 7-10]
   > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 9. Tư vấn, hỗ trợ các vấn đề về học tập, nghiên cứu khoa học | Khoản 7-10 7. Theo dõi tình hình, kết quả học tập của sinh viên theo từng học kỳ. Khi kết …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q026 · test · tinh_huong · ✔ đã duyệt

**Hỏi:** Em đi du học bằng học bổng của trường nhưng không hoàn thành chương trình thì có phải bồi hoàn học bổng không?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1018_2026_hoc_bong#vb-d15` [1018/QĐ-ĐHĐL - Điều 15]
  > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương III - HỌC BỔNG DU HỌC | Điều 15. Huỷ bỏ và bồi hoàn học bổng Sinh viên sẽ bị huỷ bỏ và bồi hoàn 100% học bổng trong các trường hợp sau: 1. Không hoàn thành chương trình học tập. 2. Không trở về nước đúng thời hạn quy định. 3. Vi phạm các quy định của các đối tác nước ngoài hoặc pháp luật của nước sở tại, của Nhà nước Việt Nam và của Trường Đại học Điện lực trong quá trình đi du …
Trích dẫn mong đợi: [1018/QĐ-ĐHĐL - Điều 15]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1018_2026_hoc_bong#vb-d15` [1018/QĐ-ĐHĐL - Điều 15]
2. ⬜ `1018_2026_hoc_bong#vb-d16` [1018/QĐ-ĐHĐL - Điều 16]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương III - HỌC BỔNG DU HỌC | Điều 16. Xứ lý kỷ luật 1. Sinh viên bị huỷ bỏ và thu hồi học bổng du học sẽ không được đăng ký tham gia chương trình học bổng du học các năm tới của Nhà trườ…
3. ⬜ `1018_2026_hoc_bong#vb-d3` [1018/QĐ-ĐHĐL - Điều 3]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 3. Phân loại học bổng 1. Học bổng khuyến khích học tập là học bổng cấp cho sinh viên hệ chính quy văn bằng thứ nhất có kết quả học tập, rèn luyện đượ…
4. ⬜ `1018_2026_hoc_bong#vb-d13` [1018/QĐ-ĐHĐL - Điều 13]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương III - HỌC BỔNG DU HỌC | Điều 13. Điều kiện, tiêu chuẩn và mức học bổng du học Điều kiện, tiêu chuẩn được xét, cấp học bổng và mức học bổng du học được quy định theo từng chương trìn…
5. ⬜ `1018_2026_hoc_bong#vb-d12` [1018/QĐ-ĐHĐL - Điều 12]
   > [1018/QĐ-ĐHĐL - Quy chế xét, cấp học bổng dành cho sinh viên] Chương III - HỌC BỔNG DU HỌC | Điều 12. Nguyên tắc xét, cấp học bổng 1. Đảm bảo tính công bằng, công khai, minh bạch, lựa chọn sinh viên có đủ điều kiện, tiêu chuẩn theo quy định của Nhà t…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q027 · dev · tinh_huong · ✔ đã duyệt

**Hỏi:** Em là người dân tộc thiểu số, muốn xin giảm học phí thì thuộc diện nào và cần nộp hồ sơ gì?

*Ghi chú:* Đã kiểm chunks.jsonl: mục II (giảm 70%, dòng 6 DTTS không phải rất ít người) nằm trọn trong pl-phulucii-p3; p4 bắt đầu từ mục III (giảm 50%) nên giữ nhãn p3.

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1089_2026_mien_giam_hoc_phi#vb-d6` [1089/QĐ-ĐHĐL - Điều 6]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 6. Đối tượng được giảm học phí 1. Đối tượng được giảm 70% học phí a) Sinh viên là người dân tộc thiểu số (không phải là dân tộc thiểu số rất ít người) mà bản thân và cha hoặc mẹ có nơi thường trú tại thôn/bản đặc biệt khó khăn, xã khu vực III vùng dân tộc t…
- `1089_2026_mien_giam_hoc_phi#pl-phulucii-p3` [1089/QĐ-ĐHĐL - Phụ lục II]
  > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] | Phụ lục II - Hồ sơ thủ tục thực hiện miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | dòng 5–7 | STT | Đối tượng | Hồ sơ cần nộp (Bản sao có công chứng không quá 06 tháng tính đến ngày nộp hồ sơ) | Ghi chú | |---|---|---|---| | 5 | Sinh viên là dân tộc thiểu số rất ít người ở vùng có điều kiện kinh tế - xã hội khó khăn hoặc đặc bi…
Trích dẫn mong đợi: [1089/QĐ-ĐHĐL - Điều 6], [1089/QĐ-ĐHĐL - Phụ lục II]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p3` [1089/QĐ-ĐHĐL - Phụ lục II]
2. ⬜ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p5` [1089/QĐ-ĐHĐL - Phụ lục II]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] | Phụ lục II - Hồ sơ thủ tục thực hiện miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | dòng IV. SINH VIÊN ĐƯỢC HỖ TRỢ CHI PHÍ HỌC TẬP…
3. ⬜ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p2` [1089/QĐ-ĐHĐL - Phụ lục II]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] | Phụ lục II - Hồ sơ thủ tục thực hiện miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | dòng I. SINH VIÊN ĐƯỢC MIỄN HỌC PHÍ 100%–4 | S…
4. ⬜ `1089_2026_mien_giam_hoc_phi#pl-phulucii-p6` [1089/QĐ-ĐHĐL - Phụ lục II]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] | Phụ lục II - Hồ sơ thủ tục thực hiện miễn, giảm học phí; hỗ trợ chi phí học tập; hỗ trợ học tập và hỗ trợ EPU | dòng IV. SINH VIÊN ĐƯỢC HỖ TRỢ CHI PHÍ HỌC TẬP…
5. ⬜ `1089_2026_mien_giam_hoc_phi#vb-d5-p4` [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9]
   > [1089/QĐ-ĐHĐL - Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập] Chương II - CHÍNH SÁCH MIỄN, GIẢM HỌC PHÍ; HỖ TRỢ CHI PHÍ HỌC TẬP; HỖ TRỢ HỌC TẬP VÀ HỖ TRỢ EPU | Điều 5. Đối tượng được miễn học phí | Khoản 5-9 5. Sinh viên h…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q028 · dev · tinh_huong · ✔ đã duyệt

**Hỏi:** Em đăng bài nói xấu bạn cùng lớp lên mạng xã hội thì có vi phạm quy tắc ứng xử không?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1800_2026_van_hoa_hoc_duong#vb-d14` [1800/QĐ-ĐHĐL - Điều 14]
  > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương III - QUY TẮC ỨNG XỬ CỦA NGƯỜI HỌC | Điều 14. Ứng xử trên không gian mạng TUẦN THỦ - CHUẢN MỰC - SÁNG SUỐT - TÍCH CỰC - AN TOÀN 1. Tuân thủ pháp luật, quy định của Nhà trường và các quy tắc ứng xử trên không gian mạng; chịu trách nhiệm cá nhân về tính chính xác và chuẩn mực của mọi thông tin đăng tải, chia sẻ và bình luận. 2. Khi tham gia không gian mạng, phải giao…
Trích dẫn mong đợi: [1800/QĐ-ĐHĐL - Điều 14]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `1800_2026_van_hoa_hoc_duong#vb-d14` [1800/QĐ-ĐHĐL - Điều 14]
2. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d10` [1800/QĐ-ĐHĐL - Điều 10]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương III - QUY TẮC ỨNG XỬ CỦA NGƯỜI HỌC | Điều 10. Ứng xử với bản thân, gia đình và bạn bè TRÁCH NHIỆM - TỰ LẬP - HIỀU NGHĨA - CHÂN THÀNH - ĐOÀN KÉT 1. Xây dựng lối sống có…
3. ⬜ `1314_2026_quy_che_ctsv#vb-d19-p2` [1314/QĐ-ĐHĐL - Điều 19, Khoản 9-10]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương III - NHIỆM VỤ, TRÁCH NHIỆM VÀ QUYỀN CỦA SINH VIÊN | Điều 19. Các hành vi sinh viên không được làm | Khoản 9-10 9, Đăng tải, bình luận, chia sẻ bài viết, hình ảnh có nội dung dung tục, bạo lực, đồi t…
4. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d16` [1800/QĐ-ĐHĐL - Điều 16]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương IV - TỔ CHỨC THỰC HIỆN | Điều 16. Khen thưởng và xử lý vi phạm 1. Thực hiện nghiêm túc Quy định là một trong các tiêu chí để đánh giá kết quả rèn luyện, xét thi đua, k…
5. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d15-p1` [1800/QĐ-ĐHĐL - Điều 15, Khoản 1-3]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương IV - TỔ CHỨC THỰC HIỆN | Điều 15. Trách nhiệm thực hiện | Khoản 1-3 1. Trách nhiệm của người học a) Toàn thể người học đang học tập tại Trường đều phải có trách nhiệm …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q029 · test · tinh_huong · ✔ đã duyệt

**Hỏi:** Hôm nay em không mặc đồng phục khi đến trường thì bị xử lý thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `423_2026_trang_phuc#vb-d8` [423/QĐ-ĐHĐL - Điều 8]
  > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 8. Xử lý vi phạm 1. Tùy theo tính chất, hành vi và mức độ vi phạm người học sẽ bị nhắc nhở, 7 phê bình, trừ điểm rèn luyện, và xử lý kỷ luật. : 2. Người học vi phạm sẽ không được tham gia lớp học, buổi thực hành, \ thực tập và các hoạt động (nếu hoạt động đó có quy định về trang phục, đồng phục và lễ phục); bị từ chối tiếp, …
Trích dẫn mong đợi: [423/QĐ-ĐHĐL - Điều 8]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `1800_2026_van_hoa_hoc_duong#vb-d5` [1800/QĐ-ĐHĐL - Điều 5]
   > [1800/QĐ-ĐHĐL - Quy định văn hóa học đường và quy tắc ứng xử của người học] Chương II - QUY ĐỊNH VĂN HÓA HỌC ĐƯỜNG | Điều 5. Quy định về trang phục Trong giờ học, làm việc, tham gia các hoạt động tại Trường hoặc ngoài Trường dưới danh nghĩa là người …
2. ⬜ `423_2026_trang_phuc#vb-d6` [423/QĐ-ĐHĐL - Điều 6]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 6. Quy định về đồng phục 1. Tiêu chuẩn a. Đồng phục mùa hè: Áo polo (0eo mẫu quy định tại phụ lục 1), quần âu sâm màu, giày (h…
3. ✅ `423_2026_trang_phuc#vb-d8` [423/QĐ-ĐHĐL - Điều 8]
4. ⬜ `423_2026_trang_phuc#vb-d4` [423/QĐ-ĐHĐL - Điều 4]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 4. Nguyên tắc mặc đồng phục, trang phục và lễ phục 1. Trang phục a. Bảo đảm tính thẩm mỹ, phù hợp với giới tính, lứa tuổi của ng…
5. ⬜ `423_2026_trang_phuc#vb-d5` [423/QĐ-ĐHĐL - Điều 5]
   > [423/QĐ-ĐHĐL - Quy định về sử dụng trang phục, đồng phục và lễ phục của người học] Chương II - NHỮNG QUY ĐỊNH CỤ THẺ | Điều 5. Quy định về trang phục 1. Tiêu chuẩn a. Áo: áo có ông tay, không được quá mỏng. wx`|ð98 2 b. Quần: quần dài hoặc chân váy c…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q030 · dev · tinh_huong · ✔ đã duyệt

**Hỏi:** Em bị kỷ luật khiển trách trong học kỳ này thì kết quả rèn luyện bị ảnh hưởng ra sao?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `331_2024_danh_gia_ren_luyen#vb-d7-p1` [331/QĐ-ĐHĐL - Điều 7, Khoản 1-8]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương III - PHÂN LOẠI KẾT QUẢ RÈN LUYỆN | Điều 7. Phân loại để đánh giá kết quả rèn luyện | Khoản 1-8 1. Trong học kỳ đánh giá, sinh viên bị kỷ luật mức khiển trách, khi đánh giá kết quả rèn luyện không được vượt quá loại khá. 2. Trong học kỳ đánh giá, sinh viên bị kỷ luật mức cảnh cáo, khi đánh giá kết quả rèn luyện không được vượt quá loại trung bình. 3. Irong học k…
Trích dẫn mong đợi: [331/QĐ-ĐHĐL - Điều 7, Khoản 1-8]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `331_2024_danh_gia_ren_luyen#vb-d7-p1` [331/QĐ-ĐHĐL - Điều 7, Khoản 1-8]
2. ⬜ `331_2024_danh_gia_ren_luyen#vb-d10` [331/QĐ-ĐHĐL - Điều 10]
   > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương IV - TỔ CHỨC ĐÁNH GIÁ VÀ SỬ DỤNG KẾT QUẢ ĐÁNH GIÁ | Điều 10. Sử dụng kết quả rèn luyện 1. KQRL của sinh viên được sử dụng trong việc xét duyệt: học bổng, xét khen t…
3. ⬜ `1314_2026_quy_che_ctsv#vb-d28` [1314/QĐ-ĐHĐL - Điều 28]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 28. Áp dụng hình thức kỷ luật 1. Những sinh viên có hành vi vi phạm quy định tại Điều 26 của Quy chế này, tùy tí…
4. ⬜ `1314_2026_quy_che_ctsv#vb-d31-p1` [1314/QĐ-ĐHĐL - Điều 31, Khoản 1-3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 2 - KỶ LUẬT ĐỐI VỚI SINH VIÊN | Điều 31. Thời hiệu, hiệu lực của quyết định kỷ luật | Khoản 1-3 1. Thời hiệu xử lý kỷ luật là mười hai (12) tháng đối…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p6` [1835/QĐ-ĐHĐL - Điều 20, Khoản 8]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 8 - Vi phạm nghiêm trọng kỷ luật học tập, nội quy học đường, không trung thực trong học tập đã bị xử lý theo …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q031 · dev · tinh_huong · ✔ đã duyệt

**Hỏi:** Em đang căng thẳng, muốn được tư vấn tâm lý ở trường thì có những cách nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `1434_2026_tu_van_hoc_duong#vb-d6-p1` [1434/QĐ-ĐHĐL - Điều 6, Khoản 1-9]
  > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 6. Hình thức thực hiện | Khoản 1-9 1. Tư vấn, hỗ trợ trực tiếp cho sinh viên hoặc nhóm sinh viên tại địa điểm phù hợp của Nhà trường và sinh viên. 2. Tư vấn, hỗ trợ sinh viên qua các kênh trực tuyến như mạng nội bộ, trang thông tin điện tử của nhà trường, hộp thư điện tử,…
- `1628_2026_co_van_hoc_tap#vb-d11` [1628/QĐ-ĐHĐL - Điều 11]
  > [1628/QĐ-ĐHĐL - Quy định công tác cố vấn học tập] Chương II - NHIỆM VỤ CỦA CÓ VẤN HỌC TẬP | Điều 11. Tư vấn, hỗ trợ các vấn đề về kỹ năng sống, về giới, quan hệ xã hội và tâm lý 1. Kịp thời nắm bắt những tâm tư, nguyện vọng, các vấn đề phát sinh về tâm sinh lý, giới, sức khỏe, quan hệ xã hội, khó khăn tâm lý... để thực hiện giải đáp trong phạm vi chức năng, nhiệm vụ, chuyên môn của CVHT hoặc ghi nhận, chuyền tới các đơn vị chức năng để có biện ph…
Trích dẫn mong đợi: [1434/QĐ-ĐHĐL - Điều 6, Khoản 1-9], [1628/QĐ-ĐHĐL - Điều 11]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `1434_2026_tu_van_hoc_duong#vb-d2` [1434/QĐ-ĐHĐL - Điều 2]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương I - NHỮNG QUY ĐỊNH CHUNG | Điều 2. Giải thích từ ngữ Trong Quy định này, các từ ngữ dưới đây được hiểu như sau: 1. Công tác tư vấn học đường và công tác xã hội trong trường…
2. ⬜ `1434_2026_tu_van_hoc_duong#vb-d5-p1` [1434/QĐ-ĐHĐL - Điều 5, Khoản 1-4]
   > [1434/QĐ-ĐHĐL - Quy định công tác tư vấn học đường và công tác xã hội] Chương II - NỘI DUNG, HÌNH THỨC VÀ QUY TRÌNH THỰC HIỆN CÔNG TÁC TƯ VẤN HỌC ĐƯỜNG VÀ CÔNG TÁC XÃ HỘI | Điều 5. Nội dung công tác tư vấn học đường và công tác xã hội | Khoản 1-4 1. …
3. ✅ `1628_2026_co_van_hoc_tap#vb-d11` [1628/QĐ-ĐHĐL - Điều 11]
4. ✅ `1434_2026_tu_van_hoc_duong#vb-d6-p1` [1434/QĐ-ĐHĐL - Điều 6, Khoản 1-9]
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d10-p1` [1835/QĐ-ĐHĐL - Điều 10, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương I - QUY ĐỊNH CHUNG | Điều 10. Các học phần, học kỳ đặc biệt | Khoản 1 1. Các loại học phần trong chương trình đào tạo của Trường: a) Học phần bắt buộc: là học phần chứa đựng những nội dung kiến…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q032 · dev · xung_dot_331_543 · ✔ đã duyệt

**Hỏi:** Mục đánh giá ý thức học tập trong phiếu rèn luyện hiện hành được tối đa bao nhiêu điểm?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p1` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–2.2.4 PHỤ LỤC 1 (Kèm theo Quyết định số 543/QĐ-ĐHĐL ngày 12 tháng 3 năm 2026 của Trường Đại học Điện lực) PHIẾU ĐÁNH GIÁ KẾT QUẢ RÈN LUYỆN SINH VIÊN Học kỳ: ... Năm học: ... Mã sinh viên: ... Họ và tên: ... Lớp: ... | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 1 | Đánh giá về …
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p1` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 PHỤ LỤC 2 (Kèm theo Quyết định số 543/QĐ-ĐHĐL ngày 12 tháng 3 năm 2026 của Trường Đại học Điện lực) HƯỚNG DẪN CHẤM Phiếu đánh giá kết quả rèn luyện sinh viên | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 1 | Đánh giá về ý thức học tập | …
Trích dẫn mong đợi: [543/QĐ-ĐHĐL - Phụ lục 1], [543/QĐ-ĐHĐL - Phụ lục 2]
Bẫy: 13 chunk QĐ 331 đã bị sửa đổi không được xuất hiện

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
2. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p7` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 4–4.3 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|…
3. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p1` [543/QĐ-ĐHĐL - Phụ lục 2]
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p8` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p4` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 2–2.2.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q033 · dev · xung_dot_331_543 · ✔ đã duyệt

**Hỏi:** Tiêu chí ý thức chấp hành nội quy, quy chế trong phiếu rèn luyện hiện hành được tối đa bao nhiêu điểm?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p2` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–2.2.4 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 1.4 | Tinh thần vượt khó, phấn đấu vươn lên trong học tập. | 3 | | | 1.4.1 | Tổng điểm mục 1.1 và 1.3 đạt từ 1 đến dưới 5 điểm. | | 1 | | 1.4.2 | Tổng điểm mục 1.1 và 1.3 đạt từ 5-8 điểm. | | 2 | | 1.4.3 | Tổng điểm mục 1.1 và…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p4` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 2–2.2.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 2 | Đánh giá về ý thức và kết quả chấp hành nội quy, quy chế, quy định trong Nhà trường | 25 | | | | 2.1 | Chấp hành tốt các quy định, văn bản chỉ đạo của ngành, của cơ quan chỉ đạo cấp trên …
Trích dẫn mong đợi: [543/QĐ-ĐHĐL - Phụ lục 1], [543/QĐ-ĐHĐL - Phụ lục 2]
Bẫy: 13 chunk QĐ 331 đã bị sửa đổi không được xuất hiện

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p4` [543/QĐ-ĐHĐL - Phụ lục 2]
2. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p2` [543/QĐ-ĐHĐL - Phụ lục 1]
3. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p7` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 4–4.3 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|…
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p5` [543/QĐ-ĐHĐL - Phụ lục 1]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–4.3 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 4 | Đánh giá về ý thức công …
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p8` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q034 · test · xung_dot_331_543 · ✔ đã duyệt

**Hỏi:** Việc tham gia các kỳ thi kết thúc học phần được chấm điểm rèn luyện như thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p1` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–2.2.4 PHỤ LỤC 1 (Kèm theo Quyết định số 543/QĐ-ĐHĐL ngày 12 tháng 3 năm 2026 của Trường Đại học Điện lực) PHIẾU ĐÁNH GIÁ KẾT QUẢ RÈN LUYỆN SINH VIÊN Học kỳ: ... Năm học: ... Mã sinh viên: ... Họ và tên: ... Lớp: ... | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 1 | Đánh giá về …
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 1.2.2 | Tham gia từ 2 hoạt động trở lên. | | 2 | | | 1.3 | Ý thức và thái độ tham gia các kỳ thi kết thúc học phần | 5 | | | | 1.3.1 | Không vi phạm quy chế thi. | | 3 | Không vi phạm quy chế…
Trích dẫn mong đợi: [543/QĐ-ĐHĐL - Phụ lục 1], [543/QĐ-ĐHĐL - Phụ lục 2]
Bẫy: 13 chunk QĐ 331 đã bị sửa đổi không được xuất hiện

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2` [543/QĐ-ĐHĐL - Phụ lục 2]
2. ⬜ `1835_2024_quy_che_dao_tao#vb-d20-p1` [1835/QĐ-ĐHĐL - Điều 20, Khoản 1]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 20. Đánh giá kết quả học tập học phần | Khoản 1 1. Đối với các học phần lý thuyết hoặc học phân hỗn hợp, điểm đánh giá một học phần (gọi là điểm học phần, …
3. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p4` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 2–2.2.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p1` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 PHỤ LỤC 2 (Kèm theo Quyết định số 543/QĐ-ĐHĐL ngày 12 tháng 3 năm 2026 của Trường Đại…
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p8` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q035 · dev · xung_dot_331_543 · ✔ đã duyệt

**Hỏi:** Tiêu chí tinh thần vượt khó, phấn đấu vươn lên trong học tập được tính điểm thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p2` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–2.2.4 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 1.4 | Tinh thần vượt khó, phấn đấu vươn lên trong học tập. | 3 | | | 1.4.1 | Tổng điểm mục 1.1 và 1.3 đạt từ 1 đến dưới 5 điểm. | | 1 | | 1.4.2 | Tổng điểm mục 1.1 và 1.3 đạt từ 5-8 điểm. | | 2 | | 1.4.3 | Tổng điểm mục 1.1 và…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 1.2.2 | Tham gia từ 2 hoạt động trở lên. | | 2 | | | 1.3 | Ý thức và thái độ tham gia các kỳ thi kết thúc học phần | 5 | | | | 1.3.1 | Không vi phạm quy chế thi. | | 3 | Không vi phạm quy chế…
Trích dẫn mong đợi: [543/QĐ-ĐHĐL - Phụ lục 1], [543/QĐ-ĐHĐL - Phụ lục 2]
Bẫy: 13 chunk QĐ 331 đã bị sửa đổi không được xuất hiện

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p2` [543/QĐ-ĐHĐL - Phụ lục 1]
2. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2` [543/QĐ-ĐHĐL - Phụ lục 2]
3. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p6` [543/QĐ-ĐHĐL - Phụ lục 1]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 5 | Đánh giá về ý thức và …
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p8` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
5. ⬜ `1835_2024_quy_che_dao_tao#vb-d23-p1` [1835/QĐ-ĐHĐL - Điều 23, Khoản 1-3]
   > [1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 23. Đánh giá kết quả học tập theo học kỳ, năm học | Khoản 1-3 1. Kết quả học tập của sinh viên được đánh giá sau từng học kỳ hoặc sau từng năm học, dựa trê…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q036 · dev · xung_dot_331_543 · ✔ đã duyệt

**Hỏi:** Mua bảo hiểm y tế và khám sức khỏe được bao nhiêu điểm rèn luyện?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p3` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–2.2.4 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 2.2.2 | Chấp hành tốt các nội quy, quy định, quy chế của Nhà trường. Không có báo cáo vi phạm. | | 5 | | 2.2.3 | Thực hiện mua BHYT, khám sức khỏe nhập học và định kỳ; các thông báo của Nhà trường. | | 5 | | 2.2.4 | Tham gia d…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p4` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 2–2.2.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 2 | Đánh giá về ý thức và kết quả chấp hành nội quy, quy chế, quy định trong Nhà trường | 25 | | | | 2.1 | Chấp hành tốt các quy định, văn bản chỉ đạo của ngành, của cơ quan chỉ đạo cấp trên …
Trích dẫn mong đợi: [543/QĐ-ĐHĐL - Phụ lục 1], [543/QĐ-ĐHĐL - Phụ lục 2]
Bẫy: 13 chunk QĐ 331 đã bị sửa đổi không được xuất hiện

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p3` [543/QĐ-ĐHĐL - Phụ lục 1]
2. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p4` [543/QĐ-ĐHĐL - Phụ lục 2]
3. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p8` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p6` [543/QĐ-ĐHĐL - Phụ lục 1]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 5 | Đánh giá về ý thức và …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q037 · test · xung_dot_331_543 · ✔ đã duyệt

**Hỏi:** Hỗ trợ hoặc tham gia ban tổ chức hoạt động cấp khoa, cấp trường được cộng bao nhiêu điểm rèn luyện?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p4` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–4.3 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 3 | Đánh giá về ý thức tham gia các hoạt động chính trị, xã hội, văn hóa, văn nghệ, thể thao, phòng chống tội phạm và các tệ nạn xã hội | 20 | | | 3.1 | Tham gia các hoạt động chính trị - xã hội (các buổi Lễ, các hoạt động tuyển…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p6` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–3.2.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 3.2.1 | Thực hiện hỗ trợ hoặc tham gia ban tổ chức triển khai các hoạt động cấp khoa và Đoàn thanh niên | | 2 điểm/1 hoạt động | | | 3.2.2 | Thực hiện hỗ trợ hoặc tham gia ban tổ chức triển k…
Trích dẫn mong đợi: [543/QĐ-ĐHĐL - Phụ lục 1], [543/QĐ-ĐHĐL - Phụ lục 2]
Bẫy: 13 chunk QĐ 331 đã bị sửa đổi không được xuất hiện

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p6` [543/QĐ-ĐHĐL - Phụ lục 2]
2. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p4` [543/QĐ-ĐHĐL - Phụ lục 1]
3. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p5` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–3.2.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p5` [543/QĐ-ĐHĐL - Phụ lục 1]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–4.3 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 4 | Đánh giá về ý thức công …
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p7` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 4–4.3 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q038 · dev · xung_dot_331_543 · ✔ đã duyệt

**Hỏi:** Sinh viên có thành tích được khen thưởng, biểu dương thì được cộng điểm rèn luyện thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p5` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–4.3 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 4 | Đánh giá về ý thức công dân trong quan hệ cộng đồng | 25 | | | 4.1 | Ý thức chấp hành và tham gia tuyên truyền các chủ trương của Đảng, chính sách, pháp luật của Nhà nước trong cộng đồng: Tham gia đầy đủ các hoạt động theo q…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p7` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 4–4.3 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 4 | Đánh giá về ý thức công dân trong quan hệ cộng đồng | 25 | | | | 4.1 | Ý thức chấp hành và tham gia tuyên truyền các chủ trương của Đảng, chính sách, pháp luật của Nhà nước trong cộng đồng:…
Trích dẫn mong đợi: [543/QĐ-ĐHĐL - Phụ lục 1], [543/QĐ-ĐHĐL - Phụ lục 2]
Bẫy: 13 chunk QĐ 331 đã bị sửa đổi không được xuất hiện

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `1314_2026_quy_che_ctsv#vb-d23-p2` [1314/QĐ-ĐHĐL - Điều 23, Khoản 3]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 1 - KHEN THƯỞNG ĐỐI VỚI SINH VIÊN | Điều 23. Khen thưởng cuối khóa học | Khoản 3 3. Tiêu chuẩn xét khen thưởng a) Sinh viên giỏi toàn khóa: xếp loại …
2. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p5` [543/QĐ-ĐHĐL - Phụ lục 1]
3. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p7` [543/QĐ-ĐHĐL - Phụ lục 2]
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p8` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
5. ⬜ `1314_2026_quy_che_ctsv#vb-d20-p1` [1314/QĐ-ĐHĐL - Điều 20, Khoản 1-2]
   > [1314/QĐ-ĐHĐL - Quy chế công tác sinh viên] Chương IV - KHEN THƯỞNG, KỶ LUẬT ĐỐI VỚI SINH VIÊN | Mục 1 - KHEN THƯỞNG ĐỐI VỚI SINH VIÊN | Điều 20. Khen thưởng thường xuyên | Khoản 1-2 1. Khen thưởng thường xuyên, kịp thời đối với tập thể và cá nhân đạ…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q039 · dev · xung_dot_331_543 · ✔ đã duyệt

**Hỏi:** Thành tích đặc biệt trong học tập, rèn luyện được tính điểm rèn luyện thế nào?

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p6` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 5 | Đánh giá về ý thức và kết quả tham gia công tác cán bộ lớp, các đoàn thể, tổ chức khác trong Nhà trường hoặc sinh viên đạt được các thành tích đặc biệt trong học tập và rèn luyện | 10 | | | 5.1 | Ý thức, tinh thần, thái độ…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p7` [543/QĐ-ĐHĐL - Phụ lục 1]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 5.4.2 | Tổng điểm mục 1.2,1.5 và 4.2 đạt 10- 12 điểm. | | 2 | | | TỔNG ĐIỂM | 100 | 100 | Cố vấn học tập (Ký, ghi rõ họ tên) | Lớp trưởng (Ký, ghi rõ họ tên) | Sinh viên (Ký, ghi rõ họ tên)
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p9` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 5.2 | Kỹ năng tổ chức, quản lý lớp; quản lý các tổ chức Đảng, Đoàn thanh niên và các tổ chức khác trong Nhà trường. Tổng điểm ở các mục 1,2,3,4 tối thiểu đạt 80 điểm trở lên. Tỷ lệ hoàn thành…
- `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p10` [543/QĐ-ĐHĐL - Phụ lục 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|---| | 5.4.1 | Tổng điểm mục 1.2, 1.5 và 4.2 đạt 7-9 điểm. | | 1 | | | 5.4.2 | Tổng điểm mục 1.2, 1.5 và 4.2 đạt 10-12 điểm. | | 2 | | | | TỔNG ĐIỂM | 100 | 100 | |
Trích dẫn mong đợi: [543/QĐ-ĐHĐL - Phụ lục 1], [543/QĐ-ĐHĐL - Phụ lục 2]
Bẫy: 13 chunk QĐ 331 đã bị sửa đổi không được xuất hiện

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p6` [543/QĐ-ĐHĐL - Phụ lục 1]
2. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p8` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
3. ✅ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p9` [543/QĐ-ĐHĐL - Phụ lục 2]
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p7` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 4–4.3 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|---|…
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q040 · test · xung_dot_331_543 · ✔ đã duyệt

**Hỏi:** Khung điểm rèn luyện điều chỉnh theo QĐ 543 được áp dụng từ học kỳ nào?

*Ghi chú:* Chunk đáp án nằm ngoài tìm kiếm mặc định (tim_kiem_mac_dinh=false), nên truy xuất mặc định chắc chắn trượt. known_gap=true: báo cáo Retrieval tách riêng (không tính vào số đo, không coi là lỗi thuật toán); vẫn dùng cho đánh giá toàn trình GĐ6 vì prompt đã truyền kèm metadata ap_dung.

**Nhãn hiện tại (`expected_chunk_ids`):**
- `543_2026_dieu_chinh_danh_gia_ren_luyen#qd-d2` [543/QĐ-ĐHĐL - Điều 2]
  > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Điều 2 Điều 2. Quyết định có hiệu lực kể từ ngày ký, áp dụng đánh giá kết quả rèn luyện từ học kỳ 2 năm học 2025-2026.
Trích dẫn mong đợi: [543/QĐ-ĐHĐL - Điều 2]
Bẫy: 13 chunk QĐ 331 đã bị sửa đổi không được xuất hiện

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p9` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
2. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p5` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–3.2.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
3. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p4` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 2–2.2.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p2` [543/QĐ-ĐHĐL - Phụ lục 1]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–2.2.4 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 1.4 | Tinh thần vượt khó, …

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q041 · dev · xung_dot_331_543 · ✔ đã duyệt

**Hỏi:** Sau khi có QĐ 543, kết quả rèn luyện vẫn được xếp loại theo các mốc điểm nào?

*Ghi chú:* Bẫy ngược: QĐ 543 chỉ điều chỉnh tiêu chí và khung điểm, Điều 6 QĐ 331 về xếp loại vẫn hiệu lực.

**Nhãn hiện tại (`expected_chunk_ids`):**
- `331_2024_danh_gia_ren_luyen#vb-d6` [331/QĐ-ĐHĐL - Điều 6]
  > [331/QĐ-ĐHĐL - Quy định đánh giá kết quả rèn luyện sinh viên trình độ đại học] Chương III - PHÂN LOẠI KẾT QUẢ RÈN LUYỆN | Điều 6. Phân loại kết quả rèn luyện 1. Kết quả rèn luyện được phân thành các loại: Xuất sắc, Tốt, Khá, Trung bình, Yếu và Kém. 2. Các mức xếp loại KQRL: a) Loại Xuất sắc: Từ 90 đến 100 điểm b) Loại Tốt: Từ 80 đến 89 điểm c) Loại Khá: Từ 65 đến 79 điểm d) Loại Trung bình: Từ 50 đến 64 điểm e) Loại Yếu: Từ 35 đến 49 điểm f) Loại…
Trích dẫn mong đợi: [331/QĐ-ĐHĐL - Điều 6]

**Hybrid top-5** (✅ = đang nằm trong nhãn):
1. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p9` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 5–5.4.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
2. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p2` [543/QĐ-ĐHĐL - Phụ lục 1]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 1 - Phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–2.2.4 | | Các tiêu chí đánh giá | Điểm tối đa | Điểm chấm | |---|---|---|---| | 1.4 | Tinh thần vượt khó, …
3. ✅ `331_2024_danh_gia_ren_luyen#vb-d6` [331/QĐ-ĐHĐL - Điều 6]
4. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 1–1.5.4 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…
5. ⬜ `543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p5` [543/QĐ-ĐHĐL - Phụ lục 2]
   > [543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Phụ lục 2 - Hướng dẫn chấm phiếu đánh giá kết quả rèn luyện sinh viên | dòng 3–3.2.2 | TT | Nội dung đánh giá | Điểm tối đa | Điểm chấm | Hướng dẫn chấm | |---|---|---|--…

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q042 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Thư viện trường mở cửa lúc mấy giờ?

Ngoài phạm vi. Hybrid top-1: `1835_2024_quy_che_dao_tao#vb-d14-p2` [1835/QĐ-ĐHĐL - Điều 14, Khoản 2]; dense_score cao nhất 0.520

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q043 · test · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Lương của giảng viên được tính như thế nào?

Ngoài phạm vi. Hybrid top-1: `1835_2024_quy_che_dao_tao#vb-d14-p1` [1835/QĐ-ĐHĐL - Điều 14, Khoản 1]; dense_score cao nhất 0.628

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q044 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Trường có bãi đỗ xe ô tô cho sinh viên không?

Ngoài phạm vi. Hybrid top-1: `1434_2026_tu_van_hoc_duong#vb-d8-p4` [1434/QĐ-ĐHĐL - Điều 8, Khoản 4]; dense_score cao nhất 0.512

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q045 · test · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Làm sao để đăng ký vào đội bóng đá của trường?

Ngoài phạm vi. Hybrid top-1: `1835_2024_quy_che_dao_tao#vb-d13-p1` [1835/QĐ-ĐHĐL - Điều 13, Khoản 1-2]; dense_score cao nhất 0.559

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q046 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Thủ tục làm hộ chiếu để đi du lịch nước ngoài là gì?

Ngoài phạm vi. Hybrid top-1: `1835_2024_quy_che_dao_tao#vb-d8-p1` [1835/QĐ-ĐHĐL - Điều 8, Khoản 1]; dense_score cao nhất 0.465

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q047 · test · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Căng tin trường bán những món gì?

Ngoài phạm vi. Hybrid top-1: `1434_2026_tu_van_hoc_duong#vb-d8-p3` [1434/QĐ-ĐHĐL - Điều 8, Khoản 3]; dense_score cao nhất 0.392

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q048 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Điểm chuẩn tuyển sinh ngành Hệ thống điện năm 2025 là bao nhiêu?

Ngoài phạm vi. Hybrid top-1: `2022_2026_quy_trinh_ky_luat#vb-m3` [2022/QĐ-ĐHĐL - Mục 3]; dense_score cao nhất 0.548

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q049 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Mật khẩu wifi của trường là gì?

Ngoài phạm vi. Hybrid top-1: `1800_2026_van_hoa_hoc_duong#vb-d1` [1800/QĐ-ĐHĐL - Điều 1]; dense_score cao nhất 0.564

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

### q050 · dev · ngoai_pham_vi · ✔ đã duyệt

**Hỏi:** Giá phòng ký túc xá của trường một tháng là bao nhiêu?

Ngoài phạm vi. Hybrid top-1: `1314_2026_quy_che_ctsv#vb-d18-p3` [1314/QĐ-ĐHĐL - Điều 18, Khoản 4-8]; dense_score cao nhất 0.564

Kết luận: [ ] Đúng  [ ] Sửa nhãn: ____  [ ] Bỏ/viết lại câu hỏi

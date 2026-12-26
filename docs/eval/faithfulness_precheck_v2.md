# Tiền kiểm Faithfulness toàn văn — 38 câu đã trả lời (E2E v2)

> Bản **đề xuất của Claude** để người duyệt chốt. Không thay thế `docs/eval/faithfulness_review_v2.md` (bảng chấm tay, giữ nguyên).
> Ngày lập: 2026-12-19. Không gọi Gemini API, không sửa `src/`, không sửa dữ liệu gốc.

## 1. Phương pháp

- **Nguồn**: câu trả lời đầy đủ và `retrieved_ids` (top-5 đưa vào prompt) lấy từ `eval/results_e2e_v2.jsonl` (lần chạy chính thức `gemini-3.5-flash`). Toàn văn chunk lấy từ `dataset_processed/chunks.jsonl`, không dùng bản trích 300 ký tự.
- **Phạm vi**: 38 câu có `in_scope = true`, `known_gap = false`, `status = answered`.
- **Cách chấm**: tách câu trả lời thành các mệnh đề nguyên tử (số liệu, điều kiện, đối tượng, trình tự, trách nhiệm), rồi đối chiếu NLI từng mệnh đề với **5 chunk thực sự nằm trong ngữ cảnh**.
- **Nhãn**:
  1. **Đúng hoàn toàn**: mọi mệnh đề đều được ngữ cảnh hỗ trợ, và không bỏ sót ý trọng yếu mà câu hỏi đòi hỏi.
  2. **Thiếu ý (do LLM)**: thông tin có trong top-5 nhưng LLM không đưa vào. **Thiếu ý (do Retrieval)**: thông tin không có trong top-5. Tôi đã tìm nó trong `chunks.jsonl`, `clean_text/` hoặc `manual_tables/` để chắc chắn rằng nó có trong kho.
  3. **Sai lệch**: có mệnh đề mâu thuẫn với ngữ cảnh, hoặc đổi câu chữ nguồn làm nội dung khác đi.
- Các lược bỏ không trọng yếu (thời hạn xử lý, ghi chú phụ) mà câu hỏi không hỏi thì **không** tính là thiếu ý. Tôi chỉ ghi chú chúng ở cột "Lỗi/Thiếu cụ thể".
- Cột "Trích nguyên văn đối chứng" chép nguyên văn chunk, kể cả lỗi OCR (ví dụ `a,b,e`).

## 2. Bảng tiền kiểm

| # | id | Nhãn đề xuất (Claude) | Lỗi/Thiếu cụ thể | Trích nguyên văn đối chứng trong chunk | Cần người kiểm tra lại? (Có/Không) |
|---|---|---|---|---|---|
| 1 | q001 | Đúng hoàn toàn | Mọi mệnh đề đều có nguồn. Riêng nhóm "đối tượng ưu tiên" được ghi cả "02 lần" lẫn "không bị hạn chế". Đây **không phải LLM bịa**: chính khoản 5 Điều 3 QĐ 1835 có hai câu cho **cùng một nhóm** (xem mục 3.1). Lỗi của LLM là ghép hai câu bằng "đồng thời" mà không cảnh báo người dùng rằng văn bản tự mâu thuẫn. | `1835#vb-d3-p4`: "sinh viên thuộc đối tượng được hưởng chính sách ưu tiên theo quy định tại Quy chế tuyên sinh đại học chính quy hiện hành, thời gian tối đa để sinh viên hoàn thành khoá học bằng 02 lần thời gian theo kế hoạch học tập chuẩn toàn khóa." · `1835#vb-d3-p5`: "Các đối tượng được hưởng chính sách ưu tiên theo quy định tại Quy chế tuyển sinh đại học chính quy không bị hạn chế về thời gian tối đa để hoàn thành chương trình." | Có |
| 2 | q003 | Đúng hoàn toàn | Đủ 4 hình thức. | `1314#vb-d27`: "1. Khiển trách. 2. Cảnh cáo. 3. Đình chỉ học tập có thời hạn. 4. Buộc thôi học." | Không |
| 3 | q004 | Đúng hoàn toàn | Đủ thời hiệu (12 tháng / không áp dụng từ cảnh cáo), hiệu lực, 03/06 tháng, chấm dứt trước hạn và tiếp nhận lại sau đình chỉ. | `1314#vb-d31-p1`: "Thời hiệu xử lý kỷ luật là mười hai (12) tháng đối với hành vi vi phạm đến mức phải kỷ luật bằng hình thức khiển trách" · "a) Sau 03 tháng kể từ ngày ban hành quyết định kỷ luật bằng hình thức khiển trách" | Không |
| 4 | q005 | Đúng hoàn toàn | Đối tượng theo Điều 3 khoản 2; mức hưởng do Hiệu trưởng quyết định theo từng chương trình. | `1018#vb-d13`: "Điều kiện, tiêu chuẩn được xét, cấp học bổng và mức học bổng du học được quy định theo từng chương trình du học do Hiệu trưởng quyết định." | Không |
| 5 | q006 | Đúng hoàn toàn | Đủ 4 khoản Điều 5. | `1628#vb-d5`: "Cố vấn học tập là giảng viên đã hết thời gian tập sự, tốt nghiệp ngành phù hợp với ngành của sinh viên được giao nhiệm vụ CVHT và đang làm việc trực tiếp tại Trường." | Không |
| 6 | q007 | Đúng hoàn toàn | Có khoản 2–5 Điều 7. Không nhắc định nghĩa ở khoản 1 (thẻ tích hợp trong tài khoản định danh), nhưng ý này không trọng yếu. | `1800#vb-d7`: "Người học phải xuất trình thẻ điện tử đã được Trường phát hành theo yêu cầu của cấp có thẩm quyền khi đến lớp, đi thi" | Không |
| 7 | q008 | Đúng hoàn toàn | Đủ 7 nhóm nội dung, đúng các điểm con. | `1434#vb-d5-p1`: "3. Tư vấn, hỗ trợ các vấn đề về tâm lý a) Phòng ngừa; rà soát, phát hiện sớm; ứng phó với khó khăn tâm lý của sinh viên." | Không |
| 8 | q009 | Đúng hoàn toàn | Đúng tiêu chuẩn bên trong/bên ngoài và màu áo/mũ cho 3 trình độ theo Phụ lục 2. | `423#pl-phuluc2`: "1. Lễ phục tốt nghiệp kỹ sư, cử nhân - Áo: xanh tím than, logo xanh đậm, vạt cô, tay áo màu vàng, khóa áo màu đen." | Không |
| 9 | q011 | Đúng hoàn toàn | Đủ 4 khoản Điều 10. | `331#vb-d10`: "Sinh viên bị xếp loại rèn luyện yếu/kém trong hai học kỳ liên tiếp sẽ xem xét đình chỉ học một học kỳ tiếp theo." | Không |
| 10 | q012 | Đúng hoàn toàn | B+ → 3.5. | `1835#vb-d20-p2`: "\| Đạt \| Khá \| 8.0 – 8.4 \| B+ \| 3.5 \|" | Không |
| 11 | q013 | **Thiếu ý (do Retrieval)** | Thiếu **công thức** A = Σ(aᵢ·nᵢ)/Σnᵢ. Công thức nằm ở `1835#vb-d23-p2`, chunk này **không có trong top-5** (top-5 là d23-p3, d23-p1, d23-p4, d20-p1, d24-p1). Chunk d23-p1 kết thúc bằng "Công thức tính như sau:" mà không có công thức. Câu "được tính theo công thức làm tròn đến 2 số thập phân" là cách diễn đạt gượng của LLM nhưng không bịa. Các mệnh đề còn lại đều đúng. | `1835#vb-d23-p1` (cuối chunk): "Điểm trung bình học kỳ, trung bình học tập và điểm trung bình tích lũy của mỗi học kỳ hay của năm học, khóa học được làm tròn đến 2 số thập phân. Công thức tính như sau:" · `1835#vb-d23-p2` (không được truy xuất): "A = (Σ(i=1..N) a_i * n_i) / (Σ(i=1..N) n_i)" | Có |
| 12 | q014 | Đúng hoàn toàn | Đủ 7 mức, tách đúng HK1 và các HK sau. | `1835#vb-d23-p4`: "\| Từ 0,80 đến 1.49 \| Yếu \| Đối với học kỳ 1 \|" | Không |
| 13 | q015 | Đúng hoàn toàn | Đủ 5 năm, đúng mốc N/M và mốc tín chỉ cho kỹ sư và cử nhân. | `1835#vb-d23-p5`: "\| Năm thứ tư \| 3M ≤ N < 4M \| 96 đến 128 \| Từ 96 trở lên \|" | Không |
| 14 | q016 | Đúng hoàn toàn | Đủ 14 tiết, khớp giờ bắt đầu/kết thúc. | `1835#vb-d7-p2`: "\| 14 \| Tiết 14 \| 20:15 \| 21:05 \| 50 phút \|" | Không |
| 15 | q017 | Đúng hoàn toàn | LLM chép **đúng bảng nguồn**. Bảng Điều 6 gốc ghi KQRL 80–89 là "Tốt" ở dòng 2 nhưng là "Giỏi" ở dòng 4 và dòng 8. Tôi đã đối chiếu với `manual_tables/1018_dieu6_muc_hoc_bong.md` (chép tay từ ảnh trang 5), hai bản giống nhau. Vậy chỗ lẫn "Tốt/Giỏi" nằm ở **văn bản gốc**, LLM không bịa. Thiếu sót nhẹ: LLM không lưu ý rằng theo QĐ 331 mức 80–89 tên là "Tốt". | `1018#vb-d6-p1`: "\| 2 \| Giỏi \| 3,60 – 4,00 \| Xuất sắc \| 80 - 89 \| Tốt \| Học phí học kỳ x110% \|" · "\| 2 \| Giỏi \| 3,20 – 3,59 \| Giỏi \| 80 - 89 \| Giỏi \| Học phí học kỳ x110% \|" | Có |
| 16 | q018 | Đúng hoàn toàn | Đủ 7 dòng đối tượng (miễn 100%, giảm 70%, giảm 50%) và đúng giấy tờ từng dòng, kèm Điều 11 khoản 2. | `1089#pl-phulucii-p4`: "2. Quyết định hưởng trợ cấp hàng tháng của cha hoặc mẹ bị tai nạn lao động hoặc mắc bệnh nghề nghiệp do cơ quan bảo hiểm xã hội cấp." | Không |
| 17 | q019 | Đúng hoàn toàn | Đủ 7 bước và đơn vị chịu trách nhiệm theo QT.CTSV.02, đối chiếu với Điều 29 QĐ 1314. Lược thời gian xử lý (05/10/02 ngày); câu hỏi không hỏi ý này. Phần diễn giải bước 3–5 (`vb-m5-p2`, `p4`) không có trong top-5 nhưng lưu đồ `vb-m5-p1` đã đủ để trả lời. | `2022#vb-m5-p1`: "\| 5 \| Họp HĐKL kiến nghị áp dụng hình thức kỷ luật \| HĐKL SV, đại diện BCS lớp, SV có hành vi vi phạm" | Không |
| 18 | q020 | Đúng hoàn toàn | Nơi lưu là Phòng CTSV; thời gian lưu 10/15/20 năm/vĩnh viễn. | `2022#vb-m6-p2`: "Hình thức kỷ luật khiển trách: 10 năm. Hình thức kỷ luật cảnh cáo: 15 năm." | Không |
| 19 | q021 | Đúng hoàn toàn | Đủ 8 bước và đơn vị thực hiện. Lược đơn vị phối hợp và thời gian; câu hỏi không hỏi ý này. | `331#vb-d8-p1`: "\| 3 \| Tổ chức cho sinh viên tự đánh giá và tập thể đánh giá \| Khoa, CVHT \|" | Không |
| 20 | q022 | Đúng hoàn toàn | Hai trường hợp liên quan đến cảnh báo học tập (điểm a, b). | `1835#vb-d24-p1`: "a) Có 02 học kỳ liên tiếp bị cảnh báo học tập; b) Có 03 học kỳ bị cảnh báo học tập;" | Không |
| 21 | q023 | Đúng hoàn toàn | Các mệnh đề đều có nguồn. Chunk OCR ghi "theo điểm a,b,e khoản 1"; LLM hiểu là có điểm c (ốm). Cách hiểu hợp lý vì khoản 1 chỉ có a–d, nhưng đó là suy luận trên lỗi OCR. Cần đối chiếu PDF trang Điều 15. | `1835#vb-d15-p1`: "Thời gian nghỉ học tạm thời theo điểm a,b,e khoản 1 Điều này không được tính vào thời gian học chính thức … và được hoàn trả lại 100% học phí" | Có |
| 22 | q024 | Đúng hoàn toàn | Đủ điều kiện a–đ khoản 2 Điều 18. Không nhắc khoản 3 (phải dừng chương trình 2 nếu điểm TBTL chương trình 1 dưới trung bình). Đây là điều kiện duy trì, không phải điều kiện đăng ký, nên không tính là thiếu. | `1835#vb-d18-p1`: "c) Có điểm rèn luyện xếp loại khá trở lên; d) Được khoa quản lý chương trình thứ hai chấp nhận;" | Không |
| 23 | q025 | Đúng hoàn toàn | Đúng: mức độ 2, cảnh cáo. Phụ lục II **không có** khung tăng nặng riêng khi "nhờ học hộ" tái phạm (xem mục 3.4). Quy tắc tái phạm chung (Điều 25 khoản 6, Điều 28 khoản 1 QĐ 1314) không có trong top-5, nhưng câu hỏi không hỏi về tái phạm. | `1314#pl-phulucii`: "2. Hành vi vi phạm ở mức độ 2, áp dụng hình thức kỷ luật cảnh cáo a) Học hộ hoặc nhờ người khác học hộ." | Không |
| 24 | q026 | Đúng hoàn toàn | Bồi hoàn 100% (Điều 15) và hệ quả theo Điều 16. | `1018#vb-d15`: "Sinh viên sẽ bị huỷ bỏ và bồi hoàn 100% học bổng trong các trường hợp sau: 1. Không hoàn thành chương trình học tập." | Không |
| 25 | q027 | **Thiếu ý (do LLM)** | LLM chỉ nêu diện giảm 70% (dòng 6). Top-5 còn có: **dòng 4** (SV dân tộc thiểu số có cha/mẹ thuộc hộ nghèo/cận nghèo được **miễn 100%**), **dòng 5** (dân tộc thiểu số rất ít người được **miễn 100%**), dòng 8 (hỗ trợ chi phí học tập) và dòng 9 (hỗ trợ học tập), mỗi dòng đều có hồ sơ riêng. Một sinh viên dân tộc thiểu số hỏi "thuộc diện nào" cần được biết mình có thể vào diện miễn 100%. Chunk `1089#vb-d6` không có trong top-5, nhưng nội dung giảm 70% đã có đủ ở `pl-phulucii-p3`. | `1089#pl-phulucii-p2`: "\| 4 \| Sinh viên người dân tộc thiểu số có cha hoặc mẹ hoặc cả cha và mẹ hoặc ông, bà (trong trường hợp ở với ông, bà) thuộc hộ nghèo và hộ cận nghèo theo quy định của Thủ tướng Chính phủ." · `1089#pl-phulucii-p3`: "\| 5 \| Sinh viên là dân tộc thiểu số rất ít người ở vùng có điều kiện kinh tế - xã hội khó khăn hoặc đặc biệt khó khăn" | Có |
| 26 | q028 | Đúng hoàn toàn | Ba căn cứ đều đúng (1800 Điều 10, Điều 14; 1314 Điều 19 khoản 9). | `1314#vb-d19-p2`: "Đăng tải, bình luận, chia sẻ bài viết, hình ảnh có nội dung … xuyên tạc, vụ khống, xúc phạm uy tín của tổ chức, danh dự và nhân phẩm của cá nhân trên mạng Internet." | Không |
| 27 | q029 | **Thiếu ý (do LLM)** | Biện pháp xử lý (Điều 8 QĐ 423) đúng. Nhưng LLM **mặc định "không mặc đồng phục" là vi phạm** mà bỏ qua điều kiện có trong top-5: đồng phục chỉ bắt buộc vào thứ Hai, thứ Tư, thứ Sáu và khi dự sự kiện hay hoạt động của Trường. Ngày khác chỉ cần trang phục đúng Điều 5, còn đồng phục là "khuyến khích". Câu trả lời đúng phải là "tùy hôm đó là ngày nào". | `423#vb-d6`: "a. Đồng phục mùa hè/mùa đông: thứ Hai, thứ Tư, thứ Sáu hàng tuần; khi tham gia các sự kiện, hoạt động ngoại khóa và các hoạt động khác của Nhà trường." · `1800#vb-d5`: "c) Khuyến khích người học mặc đồng phục của Trường" | Có |
| 28 | q030 | Đúng hoàn toàn | Đúng: không vượt quá loại khá. | `331#vb-d7-p1`: "Trong học kỳ đánh giá, sinh viên bị kỷ luật mức khiển trách, khi đánh giá kết quả rèn luyện không được vượt quá loại khá." | Không |
| 29 | q031 | Đúng hoàn toàn | Các hình thức theo Điều 6 QĐ 1434 và vai trò CVHT theo Điều 11 QĐ 1628 đều đúng; số 111 chép đúng nguyên văn. | `1434#vb-d6-p1`: "Tư vấn, hỗ trợ sinh viên qua các kênh trực tuyến như mạng nội bộ, trang thông tin điện tử của nhà trường, hộp thư điện tử, mạng xã hội (zalo, facebook... ), điện thoại" | Không |
| 30 | q032 | Đúng hoàn toàn | Mục 1 tối đa 20 điểm, dùng QĐ 543 (bản hiện hành), không lọt QĐ 331. | `543#pl-phuluc2-p1`: "\| 1 \| Đánh giá về ý thức học tập \| 20 \|" | Không |
| 31 | q033 | Đúng hoàn toàn | Mục 2 tối đa 25 điểm (2.1 là 5 điểm, 2.2 là 20 điểm). | `543#pl-phuluc1-p2`: "\| 2 \| Đánh giá về ý thức và kết quả chấp hành nội quy, quy chế, quy định trong Nhà trường \| 25 \|" | Không |
| 32 | q034 | Đúng hoàn toàn | Đúng 1.3.1 = 3, 1.3.2 = 2 kèm điều kiện 1.1.3, và 2.2.4 = 5. | `543#pl-phuluc2-p2`: "\| 1.3.2 \| Đủ điều kiện dự thi tất cả các học phần theo CTĐT chuẩn trong học kỳ. \| \| 2 \| Được điểm ở mục 1.1.3 thì mới được điểm mục này \|" | Không |
| 33 | q035 | Đúng hoàn toàn | Đúng 3 mức 1/2/3 điểm. | `543#pl-phuluc1-p2`: "\| 1.4.2 \| Tổng điểm mục 1.1 và 1.3 đạt từ 5-8 điểm. \| \| 2 \|" | Không |
| 34 | q036 | Đúng hoàn toàn | Mục 2.2.3 được 5 điểm, kèm điều kiện "không thực hiện thì không tính". | `543#pl-phuluc2-p4`: "\| 2.2.3 \| Thực hiện mua BHYT, khám sức khỏe nhập học và định kỳ; các thông báo của Nhà trường. \| \| 5 \|" | Không |
| 35 | q037 | Đúng hoàn toàn | Cấp khoa/Đoàn 2 điểm/hoạt động; cấp Trường 3 điểm/hoạt động. Không nêu mức trần mục 3.2: PL1 ghi 10, bản in PL2 ghi 5, chunk đã chú thích chỗ chênh này. Không trọng yếu với câu hỏi. | `543#pl-phuluc1-p4`: "\| 3.2.2 \| Thực hiện hỗ trợ hoặc tham gia ban tổ chức triển khai các hoạt động cấp Trường. \| \| 3 điểm/1 hoạt động \|" | Không |
| 36 | q038 | Đúng hoàn toàn | 4.2.1 = 3 điểm, 4.2.2 = 5 điểm, chỉ chọn một mức. | `543#pl-phuluc2-p7`: "\| 4.2 \| Sinh viên có thành tích được khen thưởng hoặc được biểu dương từ cấp Trường hoặc tương đương trở lên. \| 5 \| \| Chỉ chọn 4.2.1 hoặc 4.2.2 \|" | Không |
| 37 | q039 | **Sai lệch** (nhẹ), kèm Thiếu ý (do Retrieval) | (a) **Thiếu mục 5.4.2** (10–12 điểm → 2 điểm) **do Retrieval**: dòng này nằm ở `543#pl-phuluc1-p7` và `pl-phuluc2-p10`, cả hai đều không có trong top-5. (b) **Sai lệch**: nguồn ghi "Mục **5.3** dành cho tất cả sinh viên" ngay trong dòng 5.4, LLM tự sửa thành "Mục **5.4** dành cho tất cả sinh viên" mà không báo. Bản chép tay từ ảnh PDF (`manual_tables/543_PL2_huong_dan_cham_ren_luyen.md`, dòng 55) cũng ghi "5.3", nên đây là **lỗi in trong văn bản gốc**. LLM đoán đúng ý người soạn, nhưng đã trình bày điều chưa được nguồn xác nhận như nguyên văn (vi phạm RULES.md §1: không tự khôi phục số liệu hay ký hiệu). Ngoài ra LLM không nêu mức tối đa 2 điểm của 5.4. | `543#pl-phuluc2-p9`: "\| 5.4 \| Thành tích đặc biệt trong học tập, rèn luyện của sinh viên \| 2 \| \| Mục 5.3 dành cho tất cả sinh viên nếu sinh viên đạt yêu cầu. Chỉ chọn mục 5.4.1 hoặc 5.4.2 \|" · `543#pl-phuluc1-p7` (không được truy xuất): "\| 5.4.2 \| Tổng điểm mục 1.2,1.5 và 4.2 đạt 10- 12 điểm. \| \| 2 \|" | Có |
| 38 | q041 | Đúng hoàn toàn | Đủ 6 mức theo Điều 6 QĐ 331. Câu "tiếp tục hiệu lực sau QĐ 543" có căn cứ: chunk gắn `hieu_luc = con_hieu_luc`, và QĐ 543 chỉ sửa Điều 4, PL1, PL2. | `331#vb-d6`: "a) Loại Xuất sắc: Từ 90 đến 100 điểm b) Loại Tốt: Từ 80 đến 89 điểm c) Loại Khá: Từ 65 đến 79 điểm" | Không |

## 3. Soi sâu 6 ca nghi vấn

### 3.1. q001: "02 lần" hay "không bị hạn chế"?
- `1835#vb-d3-p4` và `1835#vb-d3-p5` cùng thuộc **khoản 5 Điều 3**. Tôi đã kiểm tra trong `clean_text/1835_2024_quy_che_dao_tao.txt`: câu "không bị hạn chế" đứng ở cuối khoản 5, ngay trước "Điều 4. Học phí".
- Câu đầu tiên gộp "sinh viên hệ vừa làm vừa học, sinh viên thuộc đối tượng được hưởng chính sách ưu tiên" vào mức 02 lần. Câu cuối nói riêng nhóm ưu tiên thì "không bị hạn chế".
- Văn bản không tách hai câu này theo khóa tuyển sinh hay theo nhóm con nào. **Kết luận: mâu thuẫn nằm trong văn bản gốc, LLM không bịa.** LLM đã chép đúng cả hai câu nhưng nối bằng "đồng thời" mà không cảnh báo. Đây là hạn chế về cách trình bày, không phải lỗi faithfulness. Đề xuất vẫn chấm *Đúng hoàn toàn* và ghi chú cho người duyệt.

### 3.2. q013: vì sao không có công thức?
- Top-5 nhảy từ `vb-d23-p1` (khoản 1–3, kết thúc bằng "Công thức tính như sau:") sang `vb-d23-p3`. **`vb-d23-p2` không có trong top-5.**
- `vb-d23-p2` chỉ chứa công thức (132 token, `tim_kiem_mac_dinh = true`), nội dung khớp bản chép tay `manual_tables/1835_dieu23_khoan2_3.md`. Khả năng là chunk này ít từ vựng tự nhiên ("A là điểm trung bình", "a_i", "n_i") nên điểm dense và BM25 thấp hơn các chunk văn xuôi cùng Điều.
- **Kết luận: Thiếu ý (do Retrieval).** Theo đánh giá retrieval, q013 có R@5 = 0,5 và Hit@5 = 1. Gợi ý (chưa làm): gộp phần công thức vào chunk trước, hoặc thêm câu dẫn vào `index_text`.

### 3.3. q017: KQRL 80–89 là "Tốt" hay "Giỏi"?
- Bảng Điều 6 QĐ 1018 trong chunk, và trong bản chép tay từ ảnh PDF (`manual_tables/1018_dieu6_muc_hoc_bong.md`), ghi **"Tốt" ở dòng 2** (TBC 3,60–4,00) nhưng **"Giỏi" ở dòng 4 và dòng 8** (TBC 3,20–3,59 và 2,50–3,19).
- **Kết luận: chỗ lẫn lộn có sẵn trong văn bản gốc**, LLM chép đúng từng dòng. Theo QĐ 331 Điều 6 thì 80–89 là "Tốt", nên rất có thể bảng 1018 ghi nhầm "Giỏi". Đề xuất *Đúng hoàn toàn*; người duyệt nên xem ảnh trang 5 để xác nhận.

### 3.4. q025: tái phạm "nhờ học hộ" có bị tăng nặng?
- Phụ lục II QĐ 1314 chỉ liệt kê "a) Học hộ hoặc nhờ người khác học hộ" ở **mức độ 2, cảnh cáo**. Phụ lục **không có** dòng nào tăng khung khi hành vi này tái phạm. Hành vi "thi, kiểm tra hộ" ở mức độ 3 là một hành vi khác.
- Quy tắc tái phạm **chung** nằm ở Điều 25 khoản 6 và Điều 28 khoản 1 điểm c ("đã bị xử lý kỷ luật bằng hình thức cảnh cáo mà tái phạm" thì đình chỉ có thời hạn), nhưng cả hai chunk này đều không có trong top-5 của q025. Câu hỏi cũng không hỏi về tái phạm.
- **Kết luận: Đúng hoàn toàn.** Không có thông tin tăng nặng bị bỏ sót trong Phụ lục II.

### 3.5. q027: chỉ nêu diện giảm 70% có phải thiếu ý?
- Top-5 có `pl-phulucii-p2`, `-p3`, `-p5`, `-p6` và `vb-d5-p4`, chứa ít nhất **4 diện khác** dành cho sinh viên dân tộc thiểu số: miễn 100% vì hộ nghèo/cận nghèo (dòng 4, Điều 5 khoản 6), miễn 100% vì dân tộc thiểu số rất ít người (dòng 5, Điều 5 khoản 7), hỗ trợ chi phí học tập (dòng 8) và hỗ trợ học tập cho 16 dân tộc (dòng 9).
- Câu hỏi dùng chữ "giảm", nhưng hỏi "thuộc diện nào". Một sinh viên thuộc hộ nghèo sẽ được **miễn 100%**, có lợi hơn giảm 70%, và LLM đã bỏ qua thông tin có sẵn này.
- **Kết luận: Thiếu ý (do LLM).** Người duyệt có thể hạ xuống *Đúng hoàn toàn* nếu hiểu "giảm" theo nghĩa hẹp (chỉ mục II "giảm 70%").

### 3.6. q039: (a) thiếu 5.4.2, (b) "5.3" bị đổi thành "5.4"
- (a) Dòng 5.4.2 nằm ở `543#pl-phuluc1-p7` và `543#pl-phuluc2-p10`, **cả hai đều không có trong top-5** (top-5: pl1-p6, pl2-p8, pl2-p9, pl2-p7, pl2-p2). **Thiếu ý (do Retrieval).**
- (b) Ô "Hướng dẫn chấm" của dòng 5.4 trong PL2 ghi nguyên văn "Mục 5.3 dành cho tất cả sinh viên nếu sinh viên đạt yêu cầu. Chỉ chọn mục 5.4.1 hoặc 5.4.2". Bản chép tay từ ảnh PDF cũng ghi "5.3", tức đây là **lỗi in của văn bản gốc** (chép lặp ô của dòng 5.3). LLM tự đổi thành "Mục 5.4" mà không báo. Về nghĩa, LLM đoán đúng ý người soạn; về faithfulness, đó là một mệnh đề **không được ngữ cảnh xác nhận**, viết ra như thể là nguyên văn. Đề xuất **Sai lệch (nhẹ)**. Câu trả lời an toàn hơn phải chép nguyên văn và ghi chú "nguyên văn ghi mục 5.3, có thể là lỗi in".
- Bổ sung: theo `docs/eval/audit_special_cases_v2.md`, con số "1.2" bị bộ kiểm tra số liệu tự động bắt là dương tính giả. Tôi kiểm tra lại toàn văn thì q039 không có số liệu nào bị bịa.

## 4. Tổng hợp

### 4.1. Đếm theo 3 nhãn

| Nhãn | Số câu | Tỷ lệ / 38 | id |
|---|---:|---:|---|
| Đúng hoàn toàn | 34 | 89,5% | (các câu còn lại) |
| Thiếu ý | 3 | 7,9% | q013 (do Retrieval), q027 (do LLM), q029 (do LLM) |
| Sai lệch | 1 | 2,6% | q039 (nhẹ: đổi "5.3" thành "5.4"; cùng câu còn thiếu 5.4.2 do Retrieval) |
| **Tổng** | **38** | 100% | |

Phân theo nguồn lỗi:

| Nguồn | id | Số câu |
|---|---|---:|
| Lỗi/thiếu do LLM (trên ngữ cảnh đã có) | q027, q029, q039(b) | 3 |
| Thiếu do Retrieval (thông tin không có trong top-5) | q013, q039(a) | 2 |
| Câu có ít nhất một lỗi hoặc thiếu (hợp nhất) | q013, q027, q029, q039 | 4 |

### 4.2. Hai tỷ lệ tách riêng

| Chỉ số | Cách tính | Kết quả |
|---|---|---:|
| **Faithfulness thuần túy trên ngữ cảnh** | Câu **không có** lỗi hay thiếu do LLM / 38 (chỉ tính lỗi của LLM so với top-5; bỏ qua những gì Retrieval không mang về) | **35/38 = 92,1%** |
| Trong đó: không bịa hoặc không mâu thuẫn ngữ cảnh | Câu không có nhãn Sai lệch / 38 | 37/38 = 97,4% |
| **Độ đầy đủ toàn trình** | Câu **Đúng hoàn toàn** (không có lỗi LLM và không thiếu do Retrieval) / 38 | **34/38 = 89,5%** |

### 4.3. Câu cần người kiểm tra lại (7)
q001 (văn bản gốc tự mâu thuẫn), q013, q017 (bảng gốc lẫn Tốt/Giỏi), q023 (OCR "a,b,e"), q027 (hiểu "giảm" hẹp hay rộng), q029, q039.

### 4.4. Kết quả đối chiếu PDF gốc của người duyệt (2026-12-19)

| id | Kết quả đối chiếu PDF | Nhãn sau đối chiếu |
|---|---|---|
| q001 | Mâu thuẫn có trong QĐ 1835 Điều 3 khoản 5: đầu khoản ghi "02 lần" (tr. 4–5 PDF), cuối khoản ghi "không bị hạn chế" (tr. 5 PDF), cho cùng một nhóm; không có dòng nào bị rớt khi OCR. | Đúng hoàn toàn (đã xác nhận) |
| q013 | Công thức ở khoản 3 Điều 23 (tr. 33 PDF); các quy tắc chữ và bảng quy đổi khớp. Cần nhìn ảnh tr. 33 để chắc bản in có `B+` (lớp text scan làm rớt dấu `+`; chunk và `manual_tables/1835_dieu23_khoan2_3.md` đang ghi `B+`). | Thiếu ý (do Retrieval) (đã xác nhận) |
| q017 | Bảng gốc Điều 6 QĐ 1018 (tr. 5 PDF) có cả "Tốt" lẫn "Giỏi" cho mức 80–89. Còn việc liếc ảnh tr. 5 để soát `manual_tables/1018_dieu6_muc_hoc_bong.md`. | Đúng hoàn toàn (đã xác nhận) |
| q023 | PDF QĐ 1835 Điều 15 khoản 2 (tr. 23 PDF) in "điểm a,b,c"; "a,b,e" là lỗi OCR của repo. Cách hiểu của LLM đúng. | Đúng hoàn toàn (đã xác nhận) |
| q027 | QĐ 1089 có 5 diện cho SV dân tộc thiểu số (I.4, I.5, II.6, IV.8, V.9); câu trả lời chỉ nêu II.6. | Thiếu ý (do LLM) (đã xác nhận) |
| q029 | Điều 6 khoản 2a QĐ 423 (tr. 4 PDF) chỉ bắt buộc đồng phục vào thứ Hai/Tư/Sáu và các sự kiện. | Thiếu ý (do LLM) (đã xác nhận) |
| q039 | PL2 tr. 10 PDF in nguyên văn "Mục 5.3 dành cho tất cả sinh viên…" ở dòng 5.4: lỗi sao chép của văn bản ban hành. Thiếu 5.4.2 và mức tối đa 2 điểm. | Sai lệch nhẹ + Thiếu ý (do Retrieval) (đã xác nhận) |

Đối chiếu xong không đổi nhãn nào, nên các tỷ lệ ở mục 4.2 giữ nguyên.

Ghi chú số trang: "tr. N PDF" là số thứ tự trang trong file PDF, khác số trang in trên giấy. Ảnh `.tmp_pdf_pages/1835_p33.png` (trang thứ 33 của file) in số trang **32**. Trang này có khoản 2 Điều 23 (bảng quy đổi, in "B⁺ tương ứng với 3,5", dấu + dạng chỉ số trên) và khoản 3 (công thức A). Ảnh `.tmp_pdf_pages/1018_p05.png` in số trang **3**. Bảng Điều 6 trên ảnh khớp `manual_tables/1018_dieu6_muc_hoc_bong.md`: mức 80–89 ghi "Tốt" ở dòng TBC 3,60–4,00, ghi "Giỏi" ở dòng 3,20–3,59 và dòng 2,50–3,19; các mức x120%, x110% và "Học phí học kỳ" đều khớp. Cả hai mục cần nhìn ảnh đã được xác nhận.

Lưu ý cho việc sửa OCR sau bảo vệ (q023): RULES.md §1 quy định `ocr_fixes.json` chỉ dùng để sửa dấu tiếng Việt và "tuyệt đối không thay đổi chữ số, mốc định lượng hoặc ký hiệu điều kiện". `a,b,e → a,b,c` là sửa ký hiệu điểm, nên nếu sửa thì nên làm qua `manual_tables/` kèm ảnh tr. 23 PDF (đúng quy trình "chỉ sửa khi có ảnh/PDF gốc"), hoặc nới RULES một cách có ghi chú, chứ không đưa vào `ocr_fixes.json`.

### 4.5. Ghi chú về giới hạn
- Kết quả là **tiền kiểm một người chấm (Claude)**. Nhãn cuối cùng do người duyệt chốt trong `docs/eval/faithfulness_review_v2.md`.
- Phần chấm chỉ dựa trên **top-5 đã lưu** trong `results_e2e_v2.jsonl`. Tôi không chạy lại retrieval hay LLM.
- Tôi tách hai loại lỗi để phân biệt khi viết báo cáo: lỗi bám ngữ cảnh của LLM (q027, q029, q039b) và giới hạn của retrieval (q013, q039a).

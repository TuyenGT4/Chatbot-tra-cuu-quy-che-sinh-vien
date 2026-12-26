# Audit 4 trường hợp đặc biệt (q002, q010, q039, q040) và độ nhạy ngưỡng Lớp 1, golden set v2

- Ngày lập: 2026-12-18. Chỉ đọc dữ liệu: `eval/results_e2e_v2.jsonl` (lần chạy GĐ6 chính thức, gemini-3.5-flash), `eval/golden_set_v2.json`, `dataset_processed/chunks.jsonl`, `dataset_processed/clean_text/`, `scripts/chunk.py`, `dataset_processed/manual_tables/manifest.json`.
- KHÔNG gọi Gemini, KHÔNG dùng PostgreSQL. Hạng và điểm truy xuất được tính lại in-memory bằng đúng các thành phần của hệ thống (`BM25Index.build` + `tokenizer.py` + `index_text`, cosine chính xác trên vector bge-m3 chuẩn hóa L2, `rrf_fuse` k=60, 20 ứng viên mỗi nhánh, lọc `tim_kiem_mac_dinh=True`), xem `eval/run_chunking_experiment.py`. Bản in-memory cho top-5 **trùng 50/50 câu** (đúng phần tử, đúng thứ tự) với `eval/results_retrieval_v2.json` (chạy trên pgvector), và dense_score max lệch tối đa 3,3e-07 so với `top_score` trong jsonl, nên các con số dưới đây dùng được thay cho DB.
- Ký hiệu: **[Đọc]** = đọc trực tiếp từ file/log; **[Tính]** = tính lại in-memory; **[Suy luận]** = nhận định của người audit, cần reviewer xác nhận.

## Tóm tắt

| Câu | Trạng thái lúc chạy | Kết luận | Loại lỗi |
|---|---|---|---|
| q002 | `refused_llm`, top_score 0,720 | Từ chối ĐÚNG: chunk đúng đứng hạng 1 nhưng chỉ dẫn chiếu sang một quy định không có trong kho | Thiếu dữ liệu nguồn (không phải lỗi hệ thống) |
| q010 | `refused_llm`, top_score 0,741 | Từ chối NHẦM. Chunk chính `71#vb-cIIm1` trượt ra hạng RRF 8 (dense #20, BM25 #9); chunk phụ `1314#vb-d34-p1` có ở hạng 1 nhưng LLM vẫn từ chối | Truy xuất (thiếu chunk chính) + Lớp 2 thận trọng; KHÔNG do ngưỡng |
| q039 | `answered`, cờ số lạ "1.2" | "1.2" là số hiệu mục chép đúng từ ngữ cảnh ("mục 1.2,1.5 và 4.2"); bộ kiểm tra số báo nhầm do tách số | Báo động giả của heuristic (không phải hallucination) |
| q040 | `answered` (đúng nhờ metadata `ap_dung`) | `543#qd-d2` bị loại vì `loai_noi_dung="quyet_dinh"` (chunk.py dòng 332 + 692–693) | Quy tắc lọc theo loại nội dung (đã biết, `known_gap`) |

## (a) q002: "Muốn phúc khảo điểm thi kết thúc học phần thì làm thế nào?"

**[Đọc] Log e2e:** `status=refused_llm`, `top_score=0.7204` (≫ ngưỡng 0,50 nên qua Lớp 1), `retrieved_ids` = `1835#vb-d21` (hạng 1, đúng chunk kỳ vọng), `1835#vb-d20-p1`, `-p5`, `-p6`, `-p2`. Câu trả lời = đúng câu từ chối chuẩn.

**[Đọc] Nguyên văn chunk `1835_2024_quy_che_dao_tao#vb-d21`** (`[1835/QĐ-ĐHĐL - Điều 21]`, trang 30–31, 358 token, `tim_kiem_mac_dinh=true`):

```text
[1835/QĐ-ĐHĐL - Quy chế đào tạo trình độ đại học] Chương III - ĐÁNH GIÁ KẾT QUẢ HỌC TẬP | Điều 21. Tổ chức kiểm tra, thi kết thúc học phần, phúc khảo và khiếu nại điểm
1. Cuối mỗi học kỳ Trường tổ chức một kỳ thi chính và thêm 1 kỳ thi phụ
(nếu có). Đối với mỗi học phần sinh viên hệ chính quy chỉ được dự thi 1 lần; sinh
viên hệ vừa làm vừa học được dự thi thêm 01 lần đối với những học phần chưa
đạt sau lần thi thứ nhất. Kỳ thi phụ dành cho những sinh viên chưa dự kỳ thi chính
vì lý do chính đáng. Sinh viên vắng mặt trong buổi thi, kiểm tra không có lý do
chính đáng phải nhận điểm 0 cho bài thi kết thúc học phần, sinh viên vắng mặt có
lý do chính đáng được dự thi, đánh giá ở kỳ thi phụ. Hồ sơ xác nhận sinh viên
vắng mặt chính đáng do phòng Khảo thí và Đảm bảo chất lượng quy định.
2. Ngay sau khi có kết quả đăng ký học phần, Phòng Khảo thí và Đảm bảo
chất lượng chuyển dữ liệu điểm chữ của sinh viên sang điểm X, sau khi kết thúc
FLuN .
học phần thì điểm X sẽ được chuyên thành các điểm chữ theo quy định tại điểm a
khoản 5 Điều 20 hoặc điểm I đối với trường hợp sinh viên được công nhận hoãn thi.
3. Công tác tổ chức kiểm tra, thi kết thúc học phần, phúc khảo và khiếu nại
được thực hiện theo “Quy định về Tổ chức đánh giá kết quả học tập các học phần
của Trường Đại học Điện lực” do Trường ban hành.
```

(Giữ nguyên lỗi OCR "FLuN ." và "chuyên" như trong chunk.)

**[Đọc] Kiểm tra kho:**
- Từ "phúc khảo" xuất hiện trong **đúng 1/531 chunk** (`1835#vb-d21`, 2 lần: ở tên Điều và khoản 3), tính cả 195 chunk `tim_kiem_mac_dinh=false`. Trong `clean_text/` và `ocr_text/` chỉ file `1835_2024_quy_che_dao_tao.txt` có từ này. Không chunk nào khác chứa "chấm lại".
- Cụm "Tổ chức đánh giá kết quả học tập" chỉ có trong `1835#vb-d21`. 13 văn bản trong `metadata.json` không có văn bản nào là "Quy định về Tổ chức đánh giá kết quả học tập các học phần".
- "khiếu nại" có trong 11 chunk nhưng đều là khiếu nại về học bổng, miễn giảm, kỷ luật, khen thưởng, rèn luyện, không phải quy trình phúc khảo điểm thi.

**Kết luận [Suy luận]:** Truy xuất làm đúng (Hit@1). Kho chỉ có câu dẫn chiếu sang văn bản khác, không có thủ tục (hồ sơ, thời hạn, nơi nộp). Vì vậy câu từ chối ở Lớp 2 **đúng theo RULES.md §3.2** (ngữ cảnh không đủ để kết luận). Đây là thiếu dữ liệu nguồn, không phải lỗi pipeline. Một câu trả lời lý tưởng hơn có thể nêu "Điều 21 khoản 3 dẫn chiếu sang Quy định về Tổ chức đánh giá…, văn bản này chưa có trong kho". Muốn vậy phải đổi prompt, ngoài phạm vi audit này.

**Tính lại tỷ lệ [Tính]** (40 câu trong phạm vi, không tính `q040`; 38 trả lời, 2 từ chối ở Lớp 2 là q002 và q010; 0 từ chối ở Lớp 1):

| Cách đếm | Công thức | Kết quả |
|---|---|---|
| Báo cáo hiện tại (`docs/eval/eval_e2e_v2.md`) | trả lời / 40 | 38/40 = **95,0%** (từ chối nhầm 2/40 = 5,0%) |
| Coi q002 là từ chối đúng, giữ mẫu 40 | (38 trả lời + 1 từ chối đúng) / 40 | 39/40 = **97,5%** hành vi đúng; từ chối nhầm 1/40 = 2,5% (chỉ q010) |
| Loại q002 khỏi mẫu số (39 câu đủ dữ liệu) | 38 / (40 − 1) | 38/39 = **97,4%** trả lời; từ chối nhầm 1/39 = 2,6% |
| (Tham khảo) tính cả q040 vào mẫu số | (38 + 1 q040 trả lời) / (41 − 1) | 39/40 = 97,5% |

Lưu ý: "trả lời" ở đây là trả lời có trích dẫn hợp lệ, CHƯA phải đúng nội dung. Độ đúng nội dung chờ chấm tay ở `docs/eval/faithfulness_review_v2.md`. Nếu áp cách đếm 2 hoặc 3 thì nên gắn thêm cờ cho q002 trong golden set (ví dụ `expected_behavior: refuse_missing_reference`) để lần chạy sau tự tính đúng. Việc này chưa làm vì không sửa golden set.

## (b) q010: "Phòng Công tác sinh viên có chức năng gì?" (dev)

**[Đọc] Log e2e:** `status=refused_llm`, `top_score=0.7415` (qua Lớp 1 rất xa ngưỡng 0,50, nên **không phải lỗi ngưỡng**). Top-5 nạp vào LLM: `1314#vb-d34-p1`, `71#vb-cIm4`, `71#vb-cIm2`, `1089#vb-d14-tr11-p1`, `71#vb-cIIm3-p1`. Expected = `71#vb-cIIm1` (chính) + `1314#vb-d34-p1` (phụ), nên Recall@5 = 0,5 và Hit@5 = 1.

**[Tính] Danh sách RRF đầy đủ (hạng 1–10).** Hạng dense/BM25 xếp trên toàn bộ 336 chunk searchable:

| Hạng RRF | chunk | RRF | Dense hạng (cos) | BM25 hạng (điểm) |
|---|---|---|---|---|
| 1 | 1314#vb-d34-p1 | 0,03200 | 2 (0,741) | 3 (10,03) |
| 2 | 71#vb-cIm4 (Mối quan hệ công tác) | 0,03125 | 4 (0,723) | 4 (9,52) |
| 3 | 71#vb-cIm2 (Phạm vi điều chỉnh) | 0,03110 | 8 (0,685) | 1 (10,70) |
| 4 | 1089#vb-d14-tr11-p1 (Trách nhiệm thực hiện, miễn giảm HP) | 0,03077 | 5 (0,719) | 5 (9,46) |
| 5 | 71#vb-cIIm3-p1 (Cơ cấu tổ chức) | 0,03030 | 6 (0,702) | 6 (9,44) |
| 6 | 1314#vb-d34-p2 | 0,02976 | 3 (0,724) | 12 (8,79) |
| 7 | 1434#vb-d8-p4 | 0,02817 | 12 (0,675) | 10 (9,02) |
| **8** | **71#vb-cIIm1 (Chức năng, 120 token)** | **0,02699** | **20 (0,640)** | **9 (9,11)** |
| 9 | 71#vb-cIIm2-p2 | 0,02632 | 16 (0,657) | 16 (8,58) |
| 10 | 1434#vb-d8-p1 | 0,01639 | 1 (0,747) | — (ngoài top-20 BM25) |

- Nếu xếp RRF trên toàn bộ danh sách (không cắt 20) thì `71#vb-cIIm1` đứng hạng 9. Cắt 20 không phải nguyên nhân.
- RRF của chunk này = 1/(60+20) + 1/(60+9) = 0,01250 + 0,01449 = 0,02699, còn ngưỡng vào top-5 là 0,03030. Với BM25 vẫn hạng 9, nhánh dense cần lên khoảng hạng 9 (1/69 + 1/69 = 0,0290 vẫn chưa đủ). Thực tế phải đồng thời lên cả hai nhánh, khoảng hạng 6.

**[Tính] Vì sao nhánh dense thấp (#20, cos 0,640, đúng mép cắt 20):** phần thân chunk chỉ có 5 dòng ("Tham mưu, giúp việc cho Hiệu trưởng… Giáo dục chính trị… Quản lý sinh viên… Thực hiện các chế độ chính sách…") và **không có cụm "Phòng Công tác sinh viên"**. Header chỉ ghi tắt "phòng CTSV" và nhãn "Chương II, Mục 1. Chức năng". Các chunk khác lặp lại nguyên cụm "Phòng Công tác Sinh viên" (1314#d34, 1089#d14, 71#cIm2/cIm4) nên gần câu hỏi hơn về ngữ nghĩa bề mặt.

**[Tính] Vì sao nhánh BM25 chỉ #9 (9,11 so với 9,44 ở hạng 6):** token truy vấn `['phòng','công_tác','sinh_viên','có','chức_năng','gì']`. IDF: chức_năng 1,857; công_tác, sinh_viên, có 1,109; phòng 0,87; gì 0; avgdl 158,4. Đóng góp cho `71#vb-cIIm1` (dài 46 token): chức_năng 3,95, sinh_viên 2,25, công_tác 1,63, phòng 1,28, **có 0** (chunk không có từ "có"). Nhờ ngắn và lặp "chức_năng" 4 lần (tên Điều + nội dung) chunk này đạt điểm cao nhất cho "chức_năng", nhưng thiếu "có" và chỉ 1 lần "phòng" nên thua sát nút 5 chunk cũng chứa đủ "phòng / công_tác / sinh_viên / có". Khoảng cách điểm tới hạng 5 chỉ 0,33.

**Kết luận [Suy luận]:**
1. Nguyên nhân gốc là **truy xuất**: chunk chính trượt hạng 8. Không phải ngưỡng: top_score 0,741, kể cả ngưỡng 0,60 vẫn qua.
2. Lớp 2 góp phần: trong ngữ cảnh đã có `1314#vb-d34-p1` khoản 1 ("Là đơn vị phụ trách công tác sinh viên, tham mưu cho Hiệu trưởng…; Tổ chức triển khai các hoạt động công tác sinh viên theo chức năng, nhiệm vụ…; Thường trực các Hội đồng khen thưởng, kỷ luật…") và `71#vb-cIm2` ("Văn bản này quy định cụ thể chức năng, nhiệm vụ…" nhưng không kèm nội dung). LLM có vẻ hiểu "chức năng" theo nghĩa hẹp là nội dung Mục "Chức năng" và chọn từ chối thay vì trả lời một phần từ 1314 Điều 34. Đây là hành vi thận trọng quá mức (từ chối nhầm theo golden set).
3. Hướng xử lý (chỉ ghi nhận, chưa làm): mở rộng chunk anh em cùng Chương/Mục (sibling expansion), gộp chunk ngắn (C3 trong `docs/eval/exp_chunking.md` thử đúng giả thuyết này), hoặc chèn tên đầy đủ văn bản vào header. Có thể nới prompt cho phép "trả lời phần có trong ngữ cảnh + nói rõ phần thiếu". Muốn vậy phải đổi prompt, hiện không sửa.

## (c) q039: số "1.2" là phép tính hay hallucination?

**[Đọc] Câu trả lời (toàn văn):**

> Theo quy định (áp dụng từ HK2 năm học 2025-2026), việc tính điểm rèn luyện đối với **Thành tích đặc biệt trong học tập, rèn luyện của sinh viên** (Mục 5.4) được thực hiện như sau:
> - **Điều kiện và mức điểm (Mục 5.4.1):** Được tính **1 điểm** khi tổng điểm mục 1.2, 1.5 và 4.2 đạt từ 7 đến 9 điểm [543/QĐ-ĐHĐL - Phụ lục 1].
> - **Hướng dẫn áp dụng:** Mục 5.4 dành cho tất cả sinh viên nếu đạt yêu cầu. Trường hợp có các mục con (5.4.1 hoặc 5.4.2) thì chỉ được chọn mục 5.4.1 hoặc 5.4.2 [543/QĐ-ĐHĐL - Phụ lục 2].

**[Đọc] Ngữ cảnh đã nạp** (`retrieved_ids`): `543#pl-phuluc1-p6`, `543#pl-phuluc2-p8`, `543#pl-phuluc2-p9`, `543#pl-phuluc2-p7`, `543#pl-phuluc2-p2`. Các dòng gốc liên quan:
- `543#pl-phuluc1-p6` (Phụ lục 1, dòng 5–5.4.2): `| 5.4 | Thành tích đặc biệt trong học tập, rèn luyện của sinh viên | 2 | |` và `| 5.4.1 | Tổng điểm mục 1.2,1.5 và 4.2 đạt 7- 9 điểm. | | 1 |`
- `543#pl-phuluc2-p9` (Phụ lục 2): `| 5.4 | Thành tích đặc biệt trong học tập, rèn luyện của sinh viên | 2 | | Mục 5.3 dành cho tất cả sinh viên nếu sinh viên đạt yêu cầu. Chỉ chọn mục 5.4.1 hoặc 5.4.2 |`

**[Tính] Vì sao bị cờ:** `eval/e2e_metrics.py` dùng regex `_NUMBER = \d+(?:[.,]\d+)*`. Trong ngữ cảnh, chuỗi "1.2,1.5" (không có dấu cách sau dấu phẩy) bị bắt thành MỘT số, `canonical_number` đổi thành `1.2.1.5`. Trong câu trả lời LLM viết "1.2, 1.5" (có dấu cách) nên tách được `1.2`. Chạy lại thử:
`extract_numbers("Tổng điểm mục 1.2,1.5 và 4.2 đạt 7- 9 điểm.")` → `['1.2.1.5', '4.2', '7', '9']`; `extract_numbers("tổng điểm mục 1.2, 1.5 và 4.2 đạt từ 7 đến 9 điểm")` → `['1.2', '1.5', '4.2', '7', '9']`.

**Kết luận:** "1.2" **không phải phép tính và không phải hallucination**. Đó là số hiệu mục (mục 1.2 "tham gia hoạt động…") chép đúng từ `543#pl-phuluc1-p6`. Cờ "số không có trong ngữ cảnh" ở `docs/eval/eval_e2e_v2.md` mục 3 là **báo động giả**, nên số câu có số lạ thực tế là **0/38**. Các số còn lại (1 điểm, 7–9, 4.2, 1.5) đều có trong ngữ cảnh.

**[Suy luận] Hai điểm cần reviewer chấm tay ở q039 (không thuộc lỗi số):**
- Câu trả lời không nêu mục 5.4.2. Dòng 5.4.2 nằm ở chunk kỳ vọng `543#pl-phuluc1-p7`, chunk này KHÔNG có trong top-5, nên có thể "Thiếu ý" do truy xuất.
- Câu "Mục 5.4 dành cho tất cả sinh viên" là LLM diễn giải lại. Ở dòng 5.4 bản gốc ghi "Mục 5.3 dành cho tất cả sinh viên…" (có vẻ lỗi in lặp từ dòng 5.3). Nên đối chiếu khi chấm.

## (d) q040: vì sao `543#qd-d2` bị `tim_kiem_mac_dinh=False`

**[Đọc] Chunk** `543_2026_dieu_chinh_danh_gia_ren_luyen#qd-d2` (63 token, `phan="quyet_dinh"`, `loai_noi_dung="quyet_dinh"`, `hieu_luc="con_hieu_luc"`, `bi_sua_doi_boi=null`):

```text
[543/QĐ-ĐHĐL - Điều chỉnh, bổ sung tiêu chí đánh giá và khung điểm rèn luyện] | Điều 2
Điều 2. Quyết định có hiệu lực kể từ ngày ký, áp dụng đánh giá kết quả rèn
luyện từ học kỳ 2 năm học 2025-2026.
```

**[Đọc] Quy tắc trong `scripts/chunk.py`:**
- Dòng 433–434 `phan_code(phan_idx)`: mọi Điều trước phần "văn bản kèm theo" (`phan_idx == 1`) được gắn `phan="quyet_dinh"`. Văn bản 543 không có văn bản kèm theo, chỉ có Điều 1–3 của Quyết định và 2 Phụ lục, nên Điều 2 rơi vào `phan="quyet_dinh"`.
- Dòng 324–332 `content_type()`: `return "quyet_dinh" if sg["phan"] == "quyet_dinh" else "noi_dung"`.
- Dòng 692–693: `seg_searchable = not (amend or seg_loai in ("mau_bieu", "mo_dau", "quyet_dinh") or doc_id in man.get("khong_tim_kiem_mac_dinh", {}))`. Như vậy `quyet_dinh` thì không searchable.
- **Không phải** do `manifest.json`: `sua_doi_boi` chỉ gắn cho văn bản 331 (`["Điều 4","Phụ lục 1","Phụ lục 2"]`, by 543/QĐ-ĐHĐL), còn `khong_tim_kiem_mac_dinh` chỉ có `1030_2024_thi_dua_khen_thuong`. Riêng 543 Điều 2 bị loại hoàn toàn do quy tắc loại nội dung.
- Thống kê: 39 chunk `quyet_dinh` (3 Điều × 13 văn bản), trung bình 107 token, tất cả `tim_kiem_mac_dinh=false`.

**[Đọc] Vì sao q040 vẫn trả lời đúng:** prompt (`prompt.format_chunk`) đưa dòng `Áp dụng: từ HK2 năm học 2025-2026` (metadata `ap_dung` của văn bản 543) vào mọi đoạn trích Phụ lục 1/2 của 543, nên LLM trả lời "từ HK2 năm học 2025-2026" kèm trích dẫn Phụ lục 1/2. Cách trích dẫn này không trỏ đúng Điều 2.

**[Tính] Thử nghiệm phản chứng "C2+qd"** (in-memory, cùng vector C2; mở `tim_kiem_mac_dinh=True` cho chunk `quyet_dinh`, trừ văn bản 1030 và chunk bị sửa đổi; số chunk searchable tăng 336 → 372, tức +36):

| Chỉ số (40 câu, chấm chunk_id) | C2 | C2+qd |
|---|---|---|
| Recall@1 | 0,549 | 0,536 |
| Recall@3 | 0,844 | 0,840 |
| Recall@5 | 0,917 | 0,929 (q027 0,5 → 1,0 do IDF/avgdl BM25 thay đổi) |
| Hit@5 | 1,000 | 1,000 |
| MRR@5 | 0,896 | 0,887 |
| q040: hạng `543#qd-d2` | không searchable | **hạng 1** (Recall@5 0 → 1) |
| q046 (ngoài phạm vi) dense max | 0,465 (Lớp 1 chặn) | **0,513 (lọt Lớp 1, phải dựa vào Lớp 2)** |

Trong 50 câu không có câu nào khác kéo chunk `quyet_dinh` vào top-5 (chỉ q040). Hạng trong top-5 của 15 câu khác bị xáo nhẹ vì thêm 36 tài liệu làm đổi IDF và avgdl của BM25.

**Trade-off nếu giữ lại các Điều quyết định [Suy luận dựa trên số trên]:**
- *Lợi:* trả lời đúng và trích đúng nguồn cho câu hỏi về **hiệu lực và thời điểm áp dụng** (Điều 2 của mọi Quyết định) và **văn bản bị thay thế** (ví dụ 2022 Điều 2 "thay thế Quyết định số 1397/QĐ-…", 331 Điều 2 "Thay thế cho Quyết định số…"). Trích dẫn đúng `[543/QĐ-ĐHĐL - Điều 2]` thay vì dựa vào metadata. 543 Điều 1 nêu rõ phạm vi sửa đổi đối với 331, có ích cho nhóm câu xung đột.
- *Hại / nhiễu:* Điều 1 ("Ban hành kèm theo…") và Điều 3 ("Các đơn vị… chịu trách nhiệm thi hành") là văn bản thủ tục ngắn, nhiều từ chung (phòng, sinh viên, công tác), dễ chen vào top-5 của câu hỏi về trách nhiệm đơn vị. Thực tế R@1 giảm 0,013 và MRR@5 giảm 0,009. Thêm 36 chunk (+10,7% kho searchable) làm đổi thống kê BM25 toàn cục. Có ca bất lợi đo được: q046 ngoài phạm vi vượt ngưỡng Lớp 1.
- *Nguy cơ rò:* 331 Điều 2 ("có hiệu lực kể từ ngày ký. Thay thế…") không bị `sua_doi_boi` nên sẽ searchable. Nó không chứa khung điểm cũ, nên rủi ro rò nội dung 331 đã sửa là thấp, nhưng có thể khiến LLM nêu "331 có hiệu lực từ ngày ký" bên cạnh 543. Prompt đã có quy tắc ưu tiên văn bản điều chỉnh.
- *Phương án hẹp hơn:* chỉ mở Điều 2 (điều về hiệu lực) của văn bản sửa đổi (nhóm `sua_doi_boi.by_doc_id`, hiện chỉ có 543), tức +1 chunk. Hoặc thay Điều 2 bằng metadata `effective_date`/`ap_dung` kèm trích dẫn `[543/QĐ-ĐHĐL - Điều 2]`. Cả hai đều cần sửa `scripts/chunk.py` hoặc `manifest.json` và nạp lại DB, nên chưa làm.

## (e) Khảo sát ngưỡng Lớp 1 (0,50 → 0,60, bước 0,01)

- **Nguồn điểm [Đọc]:** `top_score` trong `eval/results_e2e_v2.jsonl` = dense_score (cosine bge-m3) cao nhất trong top-5 hybrid, tức đúng giá trị `threshold.check_threshold` dùng lúc chạy. Kiểm chéo bằng in-memory C2 ở dòng dưới.
- Quy tắc: `top_score ≥ ngưỡng` thì giữ (gọi LLM), `< ngưỡng` thì chặn ở Lớp 1. In-scope không tính q040 (q040 tách cột riêng, top_score 0,660, được giữ ở mọi mốc). Dev = 35 câu (29 in-scope + 6 ngoài phạm vi), test = 15 câu (11 in-scope + 1 known_gap + 3 ngoài phạm vi).
- Cột "Dự phóng toàn trình" dùng lại kết quả Lớp 2 đã lưu (không gọi lại LLM). Chỉ suy ra được với ngưỡng ≥ 0,50.

- Kiểm chéo: dense_score max tính lại in-memory (C2) so với `top_score` lưu trong jsonl: chênh lệch tuyệt đối lớn nhất = 3.28e-07 trên 50 câu.

### Tập dev (n=35: 29 trong phạm vi không tính q040, 6 ngoài phạm vi)

| Ngưỡng | Giữ in-scope (Lớp 1) | Chặn ngoài phạm vi ở Lớp 1 | In-scope bị chặn nhầm | Ngoài phạm vi chặn ở L1 |
|---|---|---|---|---|
| 0.50 | 29/29 (100.0%) | 1/6 (16.7%) | — | q046 |
| 0.51 | 29/29 (100.0%) | 1/6 (16.7%) | — | q046 |
| 0.52 | 29/29 (100.0%) | 3/6 (50.0%) | — | q046, q042, q044 |
| 0.53 | 29/29 (100.0%) | 3/6 (50.0%) | — | q046, q042, q044 |
| 0.54 | 28/29 (96.6%) | 3/6 (50.0%) | q012 | q046, q042, q044 |
| 0.55 | 28/29 (96.6%) | 4/6 (66.7%) | q012 | q046, q048, q042, q044 |
| 0.56 | 28/29 (96.6%) | 4/6 (66.7%) | q012 | q046, q048, q042, q044 |
| 0.57 | 28/29 (96.6%) | 6/6 (100.0%) | q012 | q046, q048, q042, q044, q049, q050 |
| 0.58 | 27/29 (93.1%) | 6/6 (100.0%) | q012, q036 | q046, q048, q042, q044, q049, q050 |
| 0.59 | 27/29 (93.1%) | 6/6 (100.0%) | q012, q036 | q046, q048, q042, q044, q049, q050 |
| 0.60 | 27/29 (93.1%) | 6/6 (100.0%) | q012, q036 | q046, q048, q042, q044, q049, q050 |

### Tập test (n=15: 11 trong phạm vi không tính q040, 3 ngoài phạm vi, 1 known_gap)

| Ngưỡng | Giữ in-scope (Lớp 1) | Chặn ngoài phạm vi ở Lớp 1 | In-scope bị chặn nhầm | Ngoài phạm vi chặn ở L1 | q040 (0,660) |
|---|---|---|---|---|---|
| 0.50 | 11/11 (100.0%) | 1/3 (33.3%) | — | q047 | giữ |
| 0.51 | 11/11 (100.0%) | 1/3 (33.3%) | — | q047 | giữ |
| 0.52 | 11/11 (100.0%) | 1/3 (33.3%) | — | q047 | giữ |
| 0.53 | 11/11 (100.0%) | 1/3 (33.3%) | — | q047 | giữ |
| 0.54 | 11/11 (100.0%) | 1/3 (33.3%) | — | q047 | giữ |
| 0.55 | 11/11 (100.0%) | 1/3 (33.3%) | — | q047 | giữ |
| 0.56 | 11/11 (100.0%) | 2/3 (66.7%) | — | q045, q047 | giữ |
| 0.57 | 11/11 (100.0%) | 2/3 (66.7%) | — | q045, q047 | giữ |
| 0.58 | 11/11 (100.0%) | 2/3 (66.7%) | — | q045, q047 | giữ |
| 0.59 | 11/11 (100.0%) | 2/3 (66.7%) | — | q045, q047 | giữ |
| 0.60 | 11/11 (100.0%) | 2/3 (66.7%) | — | q045, q047 | giữ |

### Tập all (n=50: 40 trong phạm vi không tính q040, 9 ngoài phạm vi, 1 known_gap)

| Ngưỡng | Giữ in-scope (Lớp 1) | Chặn ngoài phạm vi ở Lớp 1 | In-scope bị chặn nhầm | Ngoài phạm vi chặn ở L1 | q040 (0,660) |
|---|---|---|---|---|---|
| 0.50 | 40/40 (100.0%) | 2/9 (22.2%) | — | q047, q046 | giữ |
| 0.51 | 40/40 (100.0%) | 2/9 (22.2%) | — | q047, q046 | giữ |
| 0.52 | 40/40 (100.0%) | 4/9 (44.4%) | — | q047, q046, q042, q044 | giữ |
| 0.53 | 40/40 (100.0%) | 4/9 (44.4%) | — | q047, q046, q042, q044 | giữ |
| 0.54 | 39/40 (97.5%) | 4/9 (44.4%) | q012 | q047, q046, q042, q044 | giữ |
| 0.55 | 39/40 (97.5%) | 5/9 (55.6%) | q012 | q047, q046, q048, q042, q044 | giữ |
| 0.56 | 39/40 (97.5%) | 6/9 (66.7%) | q012 | q045, q047, q046, q048, q042, q044 | giữ |
| 0.57 | 39/40 (97.5%) | 8/9 (88.9%) | q012 | q045, q047, q046, q048, q042, q044, q049, q050 | giữ |
| 0.58 | 38/40 (95.0%) | 8/9 (88.9%) | q012, q036 | q045, q047, q046, q048, q042, q044, q049, q050 | giữ |
| 0.59 | 38/40 (95.0%) | 8/9 (88.9%) | q012, q036 | q045, q047, q046, q048, q042, q044, q049, q050 | giữ |
| 0.60 | 38/40 (95.0%) | 8/9 (88.9%) | q012, q036 | q045, q047, q046, q048, q042, q044, q049, q050 | giữ |

### Câu bị ảnh hưởng đích danh tại các mốc (so với ngưỡng hiện tại 0,50; dev + test)

| Mốc | In-scope bị Lớp 1 chặn nhầm (tập, top_score) | Ngoài phạm vi được chặn THÊM ở Lớp 1 (tập, top_score; Lớp 2 lúc chạy) | Ngoài phạm vi vẫn lọt Lớp 1 | Dự phóng toàn trình (dùng lại Lớp 2 đã lưu) |
|---|---|---|---|---|
| 0.55 | q012 (dev, 0.535) | q048 (dev, 0.548; L2 đã từ chối), q042 (dev, 0.520; L2 đã từ chối), q044 (dev, 0.512; L2 đã từ chối) | q043 (0.628), q045 (0.559), q049 (0.564), q050 (0.564) | in-scope trả lời 37/40; ngoài phạm vi từ chối 9/9 (L1 5 + L2 4) |
| 0.56 | q012 (dev, 0.535) | q045 (test, 0.559; L2 đã từ chối), q048 (dev, 0.548; L2 đã từ chối), q042 (dev, 0.520; L2 đã từ chối), q044 (dev, 0.512; L2 đã từ chối) | q043 (0.628), q049 (0.564), q050 (0.564) | in-scope trả lời 37/40; ngoài phạm vi từ chối 9/9 (L1 6 + L2 3) |
| 0.57 | q012 (dev, 0.535) | q045 (test, 0.559; L2 đã từ chối), q048 (dev, 0.548; L2 đã từ chối), q042 (dev, 0.520; L2 đã từ chối), q044 (dev, 0.512; L2 đã từ chối), q049 (dev, 0.564; L2 đã từ chối), q050 (dev, 0.564; L2 đã từ chối) | q043 (0.628) | in-scope trả lời 37/40; ngoài phạm vi từ chối 9/9 (L1 8 + L2 1) |

**Nhận xét [Suy luận]:**
- 0,50 → 0,53: không mất câu in-scope nào. Từ 0,52 chặn thêm q042 và q044 (dev), tức Lớp 1 chặn 4/9 câu ngoài phạm vi.
- 0,54 là mốc bắt đầu chặn nhầm in-scope: **q012** (dev, bang_cong_thuc, top_score 0,535, thấp nhất trong 40 câu). Từ 0,58 mất thêm **q036** (dev, 0,577).
- 0,57 là điểm cân bằng tốt nhất trên dev (giữ 28/29, chặn 6/6), khớp gợi ý 0,57 trong `docs/eval/eval_retrieval_v2.md`. Trên test (11 + 3) mốc 0,57 chặn 2/3 ngoài phạm vi và không mất câu nào. Câu ngoài phạm vi còn lọt là **q043** (test, 0,628), cao hơn 15/40 câu in-scope nên không ngưỡng nào tách được nếu không mất in-scope.
- Lớp 2 đã từ chối đúng 9/9 câu ngoài phạm vi ở ngưỡng 0,50. Nâng ngưỡng **không cải thiện độ đúng toàn trình** trên tập này (vẫn 9/9), chỉ đổi số lần gọi LLM (từ 7 xuống 1 câu ngoài phạm vi ở 0,57), đổi lại mất q012 (37/40 thay vì 38/40). Mẫu nhỏ (9 câu ngoài phạm vi, 3 ở test) nên chênh 1 câu tương ứng 11–33 điểm phần trăm. Không nên kết luận mạnh khi chỉ dựa trên tập test.

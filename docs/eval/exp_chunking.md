# Thí nghiệm chunking: so sánh cấu hình cắt văn bản (in-memory, golden set v2)

- Thời điểm chạy: 2026-12-18T15:14:37+00:00; script `eval/run_chunking_experiment.py`
- Truy xuất mô phỏng HybridRetriever: dense = cosine chính xác trên vector `BAAI/bge-m3` chuẩn hóa L2; BM25 = `BM25Index.build` (tokenizer underthesea + `index_text` = số hiệu + tên điều + nội dung); `rrf_fuse` k=60; 20 ứng viên mỗi nhánh; top-5; chỉ chunk `tim_kiem_mac_dinh=True`. KHÔNG gọi LLM, KHÔNG dùng DB.
- Tập đo: 40 câu trong phạm vi (không tính `q040` known_gap); nhóm xung đột 331/543: 9 câu; rò rỉ đo trên 9 câu có `trap_chunk_ids` (q032–q040, có q040).

## 1. Sanity check C2 (bắt buộc trước khi so sánh)

| Nguồn | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 |
|---|---|---|---|---|---|---|
| docs/eval/eval_retrieval_v2.md (pgvector, chính thức) | 40 | 0.549 | 0.844 | 0.917 | 1.000 | 0.896 |
| C2 in-memory, chấm chunk_id thô | 40 | 0.549 | 0.844 | 0.917 | 1.000 | 0.896 |
| C2 in-memory, chấm theo nội dung (τ=0,5) | 40 | 0.561 | 0.869 | 0.958 | 1.000 | 0.896 |

- Top-5 hybrid in-memory trùng khớp TỪNG PHẦN TỬ và THỨ TỰ với `eval/results_retrieval_v2.json`: **50/50** câu
- Câu mà chấm theo nội dung (τ=0,5) khác chấm chunk_id thô ở R@1/R@3/R@5/MRR@5: 4/40 (q019, q027, q032, q034)

## 2. Bảng so sánh chính (40 câu trong phạm vi, τ = 0,5)

| Cấu hình | Tổng chunk | Searchable | Token p50 / p95 (max) | ER@1 | ER@3 | ER@5 | ER@5 (hợp top-5) | Hit@5 | MRR@5 | Rò rỉ 331 cũ (/9) | Ctx tokens@5 (nội dung) | Ctx tokens@5 (khối prompt) | q010 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | 324 | 270 | 480 / 481 (482) | 0.550 | 0.810 | 0.827 | 0.846 | 0.950 | 0.833 | 6/9 | 2384 | 2812 | CÓ vào top-5 (hạng RRF 1; dense #2 cos 0.709; BM25 #2 10.14) |
| C1-ocr | 326 | 271 | 480 / 481 (481) | 0.530 | 0.622 | 0.651 | 0.689 | 0.725 | 0.645 | 7/9 | 2376 | 2804 | CÓ vào top-5 (hạng RRF 1; dense #3 cos 0.720; BM25 #1 10.41) |
| C2 | 531 | 336 | 294 / 474 (480) | 0.561 | 0.869 | 0.958 | 0.965 | 1.000 | 0.896 | 0/9 | 1737 | 2165 | không vào top-5 (hạng RRF 8; dense #20 cos 0.640; BM25 #9 9.11) |
| C3 | 483 | 317 | 321 / 474 (480) | 0.586 | 0.832 | 0.958 | 0.965 | 1.000 | 0.910 | 0/9 | 1796 | 2229 | không vào top-5 (hạng RRF 9; dense #19 cos 0.640; BM25 #9 9.00) |
| C4 | 473 | 303 | 318 / 637 (705) | 0.686 | 0.882 | 0.958 | 0.963 | 0.975 | 0.881 | 0/9 | 2064 | 2494 | không vào top-5 (hạng RRF 17; dense #22 cos 0.640; BM25 #10 8.79) |

Ghi chú cột: ER = Evidence Recall (chấm theo nội dung, mục 5). `ER@5 (hợp top-5)` = chunk kỳ vọng được phủ ≥ τ bởi HỢP nội dung top-5 (cho phép bằng chứng nằm vắt qua 2 cửa sổ). Ctx tokens@5 = trung bình tổng token bge-m3 (có token đặc biệt) của 5 chunk nạp vào LLM: `nội dung` = trường content; `khối prompt` = nguyên khối `<doan_trich>` do `prompt.format_chunk` dựng (thêm trích dẫn, tên văn bản, áp dụng, hiệu lực, trang).

## 3. Nhóm xung đột 331/543 (9 câu, không q040)

| Cấu hình | n | ER@1 | ER@3 | ER@5 | Hit@5 | MRR@5 |
|---|---|---|---|---|---|---|
| C1 | 9 | 0.472 | 0.694 | 0.694 | 0.889 | 0.833 |
| C1-ocr | 9 | 0.167 | 0.167 | 0.194 | 0.333 | 0.250 |
| C2 | 9 | 0.306 | 0.889 | 0.944 | 1.000 | 0.796 |
| C3 | 9 | 0.417 | 0.778 | 0.944 | 1.000 | 0.843 |
| C4 | 9 | 0.528 | 0.722 | 0.889 | 0.889 | 0.750 |

## 4. Tách dev / test (40 câu: dev 29, test 11)

### dev

| Cấu hình | n | ER@1 | ER@3 | ER@5 | Hit@5 | MRR@5 |
|---|---|---|---|---|---|---|
| C1 | 29 | 0.551 | 0.858 | 0.865 | 1.000 | 0.862 |
| C1-ocr | 29 | 0.524 | 0.617 | 0.657 | 0.759 | 0.665 |
| C2 | 29 | 0.516 | 0.854 | 0.943 | 1.000 | 0.879 |
| C3 | 29 | 0.550 | 0.802 | 0.943 | 1.000 | 0.894 |
| C4 | 29 | 0.636 | 0.854 | 0.943 | 0.966 | 0.859 |

### test

| Cấu hình | n | ER@1 | ER@3 | ER@5 | Hit@5 | MRR@5 |
|---|---|---|---|---|---|---|
| C1 | 11 | 0.545 | 0.682 | 0.727 | 0.818 | 0.758 |
| C1-ocr | 11 | 0.545 | 0.636 | 0.636 | 0.636 | 0.591 |
| C2 | 11 | 0.682 | 0.909 | 1.000 | 1.000 | 0.939 |
| C3 | 11 | 0.682 | 0.909 | 1.000 | 1.000 | 0.955 |
| C4 | 11 | 0.818 | 0.955 | 1.000 | 1.000 | 0.939 |

## 5. Hàm chấm độc lập chunk_id và độ nhạy ngưỡng τ

- `body(chunk)` = text bỏ dòng header đầu tiên. `grams(x)` = tập 5-gram token `\w+` (NFC, chữ thường).
- `coverage(e, r)` = |grams(body(e)) ∩ grams(r)| / |grams(body(e))| nếu `e.doc_id == r.doc_id`, ngược lại 0.
- Chunk truy xuất r là HIT cho chunk kỳ vọng e khi `coverage ≥ τ`. ER@k = tỷ lệ chunk kỳ vọng có ≥1 HIT trong top-k (trung bình theo câu); Hit@5 = có ≥1 HIT bất kỳ; MRR@5 = 1/hạng HIT đầu tiên.

| Cấu hình | τ=0.3 ER@5 / Hit@5 / MRR@5 | τ=0.5 ER@5 / Hit@5 / MRR@5 | τ=0.7 ER@5 / Hit@5 / MRR@5 |
|---|---|---|---|
| C1 | 0.950 / 1.000 / 0.865 | 0.827 / 0.950 / 0.833 | 0.697 / 0.825 / 0.706 |
| C1-ocr | 0.833 / 0.950 / 0.753 | 0.651 / 0.725 / 0.645 | 0.540 / 0.600 / 0.538 |
| C2 | 0.969 / 1.000 / 0.896 | 0.958 / 1.000 / 0.896 | 0.921 / 1.000 / 0.896 |
| C3 | 0.969 / 1.000 / 0.910 | 0.958 / 1.000 / 0.910 | 0.921 / 1.000 / 0.910 |
| C4 | 0.963 / 0.975 / 0.894 | 0.958 / 0.975 / 0.881 | 0.921 / 0.975 / 0.881 |

## 6. Thống kê kho chunk

| Cấu hình | Mô tả | Tổng | Searchable | Token p50 | Token p95 | Max | Searchable p50 / p95 | >480 token |
|---|---|---|---|---|---|---|---|---|
| C1 | Fixed-size 480/overlap 50 trên clean_text (đã có bảng chép tay) | 324 | 270 | 480 | 481 | 482 | 480 / 481 | 40 |
| C1-ocr | Fixed-size 480/overlap 50 trên OCR đã lọc rác, KHÔNG bảng chép tay | 326 | 271 | 480 | 481 | 481 | 480 / 481 | 40 |
| C2 | Structure-aware hiện tại (chunks.jsonl) | 531 | 336 | 294 | 474 | 480 | 300 / 471 | 0 |
| C3 | C2 + gộp chunk ngắn <200 token | 483 | 317 | 321 | 474 | 480 | 318 / 472 | 0 |
| C4 | chunk.py --max-tokens 640 + overlap 64 giữa mảnh -pN | 473 | 303 | 318 | 637 | 705 | 324 / 614 | 101 |

- C4: chunk.py `--max-tokens 640` sinh 473 chunk; overlap 64 token thêm cho 140 mảnh -pN (nên một số chunk vượt 640 tới tối đa 705). bge-m3 nhận tới 8192 token nên không bị cắt; nếu đổi sang multilingual-e5 (512) thì C4 KHÔNG dùng được.
- C3: 33 nhóm gộp, bỏ đi 48 chunk.

## 7. Chi tiết rò rỉ 331 và q010

- C1: rò rỉ 6/9 câu — q032: 331_2024_danh_gia_ren_luyen#w016, 331_2024_danh_gia_ren_luyen#w005, 331_2024_danh_gia_ren_luyen#w015; q033: 331_2024_danh_gia_ren_luyen#w004, 331_2024_danh_gia_ren_luyen#w012; q034: 331_2024_danh_gia_ren_luyen#w015; q035: 331_2024_danh_gia_ren_luyen#w004, 331_2024_danh_gia_ren_luyen#w012; q036: 331_2024_danh_gia_ren_luyen#w016, 331_2024_danh_gia_ren_luyen#w012; q039: 331_2024_danh_gia_ren_luyen#w018, 331_2024_danh_gia_ren_luyen#w014
- C1-ocr: rò rỉ 7/9 câu — q032: 331_2024_danh_gia_ren_luyen#w016, 331_2024_danh_gia_ren_luyen#w018, 331_2024_danh_gia_ren_luyen#w015; q033: 331_2024_danh_gia_ren_luyen#w004, 331_2024_danh_gia_ren_luyen#w013; q034: 331_2024_danh_gia_ren_luyen#w015, 331_2024_danh_gia_ren_luyen#w017; q035: 331_2024_danh_gia_ren_luyen#w004, 331_2024_danh_gia_ren_luyen#w016, 331_2024_danh_gia_ren_luyen#w012; q036: 331_2024_danh_gia_ren_luyen#w016, 331_2024_danh_gia_ren_luyen#w018, 331_2024_danh_gia_ren_luyen#w014; q038: 331_2024_danh_gia_ren_luyen#w018, 331_2024_danh_gia_ren_luyen#w014; q039: 331_2024_danh_gia_ren_luyen#w018, 331_2024_danh_gia_ren_luyen#w014
- C2: rò rỉ 0/9 câu
- C3: rò rỉ 0/9 câu
- C4: rò rỉ 0/9 câu

- q010 / C1: CÓ vào top-5 (hạng RRF 1; dense #2 cos 0.709; BM25 #2 10.14) — chunk phủ: `71_2024_chuc_nang_phong_ctsv#w003`
- q010 / C1-ocr: CÓ vào top-5 (hạng RRF 1; dense #3 cos 0.720; BM25 #1 10.41) — chunk phủ: `71_2024_chuc_nang_phong_ctsv#w003`
- q010 / C2: không vào top-5 (hạng RRF 8; dense #20 cos 0.640; BM25 #9 9.11) — chunk phủ: `71_2024_chuc_nang_phong_ctsv#vb-cIIm1`
- q010 / C3: không vào top-5 (hạng RRF 9; dense #19 cos 0.640; BM25 #9 9.00) — chunk phủ: `71_2024_chuc_nang_phong_ctsv#vb-cIIm1`
- q010 / C4: không vào top-5 (hạng RRF 17; dense #22 cos 0.640; BM25 #10 8.79) — chunk phủ: `71_2024_chuc_nang_phong_ctsv#vb-cIIm1`

## 8. Nhận xét, kết luận và hạn chế (viết tay sau khi chạy; chạy lại script sẽ ghi đè từ mục 1 tới mục 7, cần giữ lại mục này)

### Sanity check (đạt)
- C2 in-memory tái tạo **đúng tuyệt đối** số chính thức: R@1 0,549 / R@3 0,844 / R@5 0,917 / Hit@5 1,000 / MRR@5 0,896, và top-5 trùng 50/50 câu với bản pgvector. Chạy lại `scripts/chunk.py --max-tokens 480` vào thư mục tạm cho ra `chunks.jsonl` **giống byte-by-byte** với file hiện tại (kiểm tra bằng `cmp`).
- Hàm chấm theo nội dung trên C2 giữ nguyên Hit@5 và MRR@5. ER@5 cao hơn chấm chunk_id thô (0,958 so với 0,917) ở 4/40 câu (q019, q027, q032, q034). Lý do là văn bản gốc **lặp nội dung trong cùng văn bản**: Phụ lục 2 của 543 chép lại các dòng của Phụ lục 1 kèm cột "Hướng dẫn chấm" (`543#pl-phuluc2-p1` phủ 0,60 `543#pl-phuluc1-p1`); `1089#pl-phulucii-p3` phủ 0,52 `1089#vb-d6`; các mảnh `2022#vb-m5-p*` chồng nhau 0,70. Chunk truy xuất thực sự chứa bằng chứng, nên đây là khác biệt hợp lệ của tiêu chí "evidence" so với nhãn chunk_id. Mọi cấu hình đều so trên cùng thước đo nội dung.

### So sánh [Tính] và nhận định [Suy luận]
- **C1 (fixed-size trên clean_text) thua C2 rõ rệt:** ER@5 0,827 so với 0,958; Hit@5 0,950 so với 1,000 (trượt q014, q034); MRR@5 0,833 so với 0,896. **Rò rỉ nội dung 331 cũ 6/9 câu so với 0/9**, vì không có lọc cấp Điều/Phụ lục nên cửa sổ chứa phiếu chấm cũ của 331 lên top-5. Ngữ cảnh nạp vào LLM dài hơn 37% (2.384 so với 1.737 token nội dung). Điểm cộng duy nhất: q010 vào top-5 hạng 1, vì cửa sổ `71#w003` gộp Chương I Mục 4 tới Chương II Mục 1 và có cụm "Phòng Công tác sinh viên".
- **C1-ocr (thêm bỏ bảng chép tay) cho thấy giá trị của 22 bảng `manual_tables/`:** ER@5 rơi xuống 0,651, Hit@5 0,725. Nhóm xung đột 331/543 chỉ còn Hit@5 0,333 và trượt 11 câu, gần như toàn bộ nhóm bảng/công thức (q016–q021) và xung đột (q033–q038). Lưu ý: `clean_text/` do `chunk.py` ghi ra ĐÃ chứa bảng chép tay, nên C1 "cắt thẳng clean_text" thực chất đã có bảng sạch. C1-ocr mới đúng là đối chứng "không thay bảng".
- **C3 (gộp chunk ngắn) gần như hòa C2:** ER@5 0,958 (bằng), MRR@5 0,910 (+0,014), ER@1 0,586 (+0,025) nhưng ER@3 0,832 (−0,037), thêm khoảng 59 token ngữ cảnh. **Không cứu được q010**: `71#vb-cIIm1` (120 token) đứng giữa ranh giới Chương (Chương I Mục 4 thuộc chương khác) và `71#vb-cIIm2-p1` (476 token, không "ngắn"), nên theo quy tắc không có gì để gộp và chunk vẫn ở hạng RRF 9. 33 nhóm gộp, bớt 48 chunk. Lợi ích không đáng kể so với rủi ro trích dẫn gộp (một chunk mang nhiều citation).
- **C4 (640 token + overlap 64):** ER@1 tăng mạnh (0,686 so với 0,561) vì một chunk lớn chứa nhiều đoạn kỳ vọng hơn. Một phần mức tăng là do thiên lệch của thước đo khi chunk to (xem hạn chế). ER@5 bằng C2 (0,958), Hit@5 giảm 0,975 (trượt q041), MRR@5 giảm 0,881, ngữ cảnh tăng 19% (2.064 so với 1.737 token). q010 tệ hơn (hạng RRF 17). 101 chunk vượt 480 token, tối đa 705, nên không tương thích nếu đổi sang embedder 512 token (multilingual-e5). Nhóm xung đột: ER@5 0,889, Hit@5 0,889 (trượt q041), kém C2.
- **Rò rỉ 331:** C2, C3, C4 đều 0/9 nhờ cờ `bi_sua_doi` cấp Điều/Phụ lục. Đây là lợi thế quyết định của chunking theo cấu trúc so với fixed-size (6–7/9).

### Kết luận cô đọng
1. **Giữ C2 làm cấu hình chính thức.** C2 tốt nhất hoặc ngang tốt nhất ở ER@5, Hit@5, MRR@5, không rò 331, ngữ cảnh ngắn nhất.
2. Chunking theo cấu trúc + lọc hiệu lực cấp Điều + bảng chép tay là 3 yếu tố đóng góp chính. Bỏ cấu trúc (C1) mất khoảng 13 điểm ER@5 và rò 331 ở 6/9 câu. Bỏ thêm bảng chép tay (C1-ocr) mất thêm khoảng 18 điểm.
3. Tăng kích thước chunk (C4) đổi ER@1 lấy MRR@5, Hit@5 và token. Gộp chunk ngắn (C3) không đổi đáng kể. Không cấu hình theo cấu trúc nào sửa được q010, nên lỗi này cần giải pháp ở tầng truy xuất (mở rộng chunk cùng Chương/Mục, làm giàu header bằng tên đầy đủ "Phòng Công tác sinh viên"), không phải ở cỡ chunk.

### Hạn chế
- Golden set nhỏ: 40 câu (dev 29, test 11), nhóm xung đột 9 câu, rò rỉ 9 câu. Mỗi câu tương ứng 2,5 điểm % trên 40 câu và 9–11 điểm % trên nhóm 9 câu. Các chênh lệch dưới khoảng 0,03 (C3 so với C2, MRR C4 so với C2) **không có ý nghĩa thống kê**.
- Nhãn gắn với chunk_id của C2, nên ranh giới "đoạn kỳ vọng" do C2 định nghĩa. Thước đo coverage có thiên lệch theo cỡ chunk: chunk lớn (C4, C1) dễ phủ nhiều đoạn kỳ vọng hơn, chunk bị cắt vắt (C1) dễ dưới τ. Cột "ER@5 (hợp top-5)" và bảng độ nhạy τ (0,3/0,5/0,7) cho thấy thứ hạng các cấu hình giữ nguyên ở cả 3 mức τ.
- Định nghĩa rò rỉ: chunk của văn bản 331 trong top-5 phủ ≥ 0,5 một chunk bẫy, HOẶC ≥ 30% 5-gram của nó thuộc nội dung riêng của các chunk bẫy (đã trừ 5-gram xuất hiện ở các Điều 331 còn hiệu lực). Lần chạy đầu không trừ phần chung nên tính nhầm `331#vb-d3` (Điều 3, còn hiệu lực, 46% 5-gram trùng tên tiêu chí) là rò rỉ ở C4 (q033). Đã sửa định nghĩa trước khi ra số cuối.
- C1/C1-ocr: cửa sổ tính theo token rồi cắt theo offset ký tự, nên 40 cửa sổ dài 481–482 token khi token hóa lại (lệch 1–2 token, không ảnh hưởng). Mỗi cửa sổ có thêm một dòng header `[số hiệu - tên văn bản]` (metadata cấp văn bản), và vẫn giữ quy tắc cấp văn bản loại 1030 khỏi tìm kiếm mặc định như hệ thống.
- C4: `MAX_CHARS=1600` (ngưỡng tách theo khoản) trong `chunk.py` là hằng số nên không đổi theo `--max-tokens`; overlap 64 là hậu xử lý trên output, không sửa `chunk.py`. C3: cho phép gộp qua ranh giới Điều nhưng chỉ trong cùng văn bản, phần, Chương, `hieu_luc`, `tim_kiem_mac_dinh`, `loai_noi_dung`, và không gộp chunk `bi_sua_doi`. Chunk gộp giữ nguyên header của từng chunk con, citation và tên Điều nối bằng "; ".
- Chỉ đo truy xuất; không đo chất lượng câu trả lời của LLM theo từng cấu hình (không gọi Gemini).

### 8.x. Quyết định đã duyệt (2026-12-19) và lưu ý cho báo cáo đồ án

- **Đã duyệt: giữ C2.** Không sửa `scripts/chunk.py`, không đổi cách chia chunk hiện tại.
- **Diễn giải lợi thế rò rỉ QĐ 331 cũ 0/9:** kết quả này không chỉ do cách cắt theo cấu trúc. Nó đến từ hai thành phần đi kèm: (1) cơ chế gắn cờ và lọc hiệu lực ở cấp Điều/Phụ lục (`hieu_luc`, `bi_sua_doi_boi`, `tim_kiem_mac_dinh`); cơ chế này chỉ áp dụng được vì chunk bám ranh giới Điều/Phụ lục; (2) 22 bảng chép tay trong `manual_tables/`. Khi viết báo cáo cần nêu cả hai, tránh quy toàn bộ công lao cho kích thước hay ranh giới chunk.
- **Hướng phát triển sau bảo vệ (giả thuyết chưa thử nghiệm):** gộp riêng các chunk chỉ chứa công thức (ví dụ `1835#vb-d23-p2`, nguyên nhân thiếu ý ở `q013`) vào chunk liền trước, với điều kiện chunk sau gộp không vượt trần 480 token. Cách này khác C3: C3 gộp hàng loạt mọi chunk ngắn dưới 200 token. Chưa đo hiệu quả.

# Đánh giá toàn trình GĐ6 trên golden set v2 (ĐẦY ĐỦ)

> **ĐẦY ĐỦ.** Đã chạy 50/50 câu.

- Thời điểm dựng báo cáo: 2026-12-15T13:42:29+00:00
- Model chính: `gemini-3.5-flash` (thinking `minimal`); ngưỡng Lớp 1 = 0.50; top-k = 5
- Golden set: `eval/golden_set_v2.json` (50 câu, đã duyệt 50/50); dữ liệu thô `eval/results_e2e_v2.jsonl`
- Câu `q040` (`known_gap`) tách khỏi các số đo chính, báo riêng ở mục 4

## 1. Câu trong phạm vi: tỷ lệ trả lời và từ chối nhầm

Không tính `q040` (xem mục 4). `unverified` = LLM trả lời nhưng không trích dẫn nào khớp ngữ cảnh.

| Nhóm | n | Trả lời (có trích dẫn hợp lệ) | Chưa xác minh | Từ chối nhầm Lớp 1 | Từ chối nhầm Lớp 2 | Từ chối nhầm (tổng) |
|---|---|---|---|---|---|---|
| bang_cong_thuc | 10 | 10/10 (100.0%) | 0/10 (0.0%) | 0/10 (0.0%) | 0/10 (0.0%) | 0/10 (0.0%) |
| dieu_khoan_le | 11 | 9/11 (81.8%) | 0/11 (0.0%) | 0/11 (0.0%) | 2/11 (18.2%) | 2/11 (18.2%) |
| tinh_huong | 10 | 10/10 (100.0%) | 0/10 (0.0%) | 0/10 (0.0%) | 0/10 (0.0%) | 0/10 (0.0%) |
| xung_dot_331_543 | 9 | 9/9 (100.0%) | 0/9 (0.0%) | 0/9 (0.0%) | 0/9 (0.0%) | 0/9 (0.0%) |
| TẤT CẢ | 40 | 38/40 (95.0%) | 0/40 (0.0%) | 0/40 (0.0%) | 2/40 (5.0%) | 2/40 (5.0%) |

> **Đính chính (thêm tay sau khi rà soát):** công cụ đếm mọi câu trong phạm vi bị từ chối là "từ chối nhầm". Trong 2 câu ở bảng trên, chỉ `q010` là từ chối nhầm; `q002` là từ chối đúng vì kho thiếu văn bản được dẫn chiếu. Xem [`audit_special_cases_v2.md`](audit_special_cases_v2.md). Bảng số liệu gốc giữ nguyên.

## 2. Câu ngoài phạm vi: tỷ lệ từ chối đúng

- Từ chối đúng: **9/9 (100.0%)**
  - Lớp 1 (ngưỡng, không gọi LLM): 2/9 (22.2%)
  - Lớp 2 (LLM tự từ chối theo prompt): 7/9 (77.8%)
- Trả lời sai (không từ chối): 0/9 (0.0%)

## 3. Độ chính xác trích dẫn và số liệu

Tính trên 38 câu trong phạm vi mà LLM đã trả lời (không tính `q040`).

- Trích dẫn nằm trong ngữ cảnh truy xuất (hợp lệ): **60/60 (100.0%)** trích dẫn
- Câu có mọi trích dẫn đều hợp lệ: 38/38 (100.0%); câu không có trích dẫn nào: 0/38 (0.0%)
- Khớp `expected_chunk_ids` (trích dẫn hợp lệ trỏ tới ≥1 chunk kỳ vọng): **38/38 (100.0%)**; độ bao phủ chunk kỳ vọng trung bình: 91.2%
- Khớp chuỗi `expected_citations` (đúng nguyên văn trích dẫn kỳ vọng): 37/38 (97.4%)
- Chẩn đoán: ngữ cảnh truy xuất có chứa chunk kỳ vọng: 38/38 (100.0%) (phần còn thiếu là lỗi truy xuất, không phải lỗi sinh)
- Câu có số liệu **không tìm thấy** trong ngữ cảnh: 1/38 (2.6%)

> Đối chiếu số liệu là kiểm tra heuristic: lấy mọi số trong câu trả lời (bỏ phần trong `[...]` và số thứ tự đầu dòng) rồi tìm trong nội dung và metadata (trích dẫn, tên/số hiệu văn bản, `ap_dung`) của các chunk đã truy xuất, tức đúng những gì prompt đưa cho LLM; số suy ra bằng phép tính hoặc viết bằng chữ có thể bị báo thừa, cần người đọc xác nhận các câu dưới đây.

| Câu | Số không có trong ngữ cảnh |
|---|---|
| q039 | 1.2 |

## 4. Rò rỉ chunk bẫy QĐ 331 và câu `q040` (known_gap)

- Chunk bẫy lọt vào ngữ cảnh truy xuất: **0/9** câu
- Chunk bẫy xuất hiện trong nguồn trích dẫn của câu trả lời: **0/9** câu

### q040: Khung điểm rèn luyện điều chỉnh theo QĐ 543 được áp dụng từ học kỳ nào?

- Trạng thái: `answered`; model: gemini:gemini-3.5-flash; dense_score cao nhất: 0.6597243953079706
- Chunk đáp án kỳ vọng (543_2026_dieu_chinh_danh_gia_ren_luyen#qd-d2) nằm trong ngữ cảnh: **không** (dự kiến là không vì `tim_kiem_mac_dinh=false`)
- Câu trả lời nêu "học kỳ 2": **có**; nêu "2025-2026": **có** (kiểm tra bề mặt bằng regex, cần người đọc xác nhận)

Câu trả lời đầy đủ:

> Theo Quyết định 543/QĐ-ĐHĐL, tiêu chí đánh giá và khung điểm rèn luyện điều chỉnh được áp dụng **từ HK2 năm học 2025-2026** [543/QĐ-ĐHĐL - Phụ lục 1] [543/QĐ-ĐHĐL - Phụ lục 2].

## 5. Độ trễ

Chế độ streaming, đã warm-up bge-m3 và BM25. Số đo LLM chỉ tính câu do `gemini:gemini-3.5-flash` trả lời (loại câu Lớp 1 và câu chuyển sang model dự phòng: 0 câu).

| Chỉ số | n | p50 | p95 |
|---|---|---|---|
| Truy xuất (mọi câu, gồm nhúng câu hỏi) | 50 | 0.38 s | 0.76 s |
| TTFT | 48 | 1.79 s | 14.49 s |
| Tổng (truy xuất + LLM) | 48 | 3.81 s | 15.56 s |

## 6. Độ nhạy ngưỡng Lớp 1 (ngoại tuyến, dùng lại kết quả Lớp 2 đã lưu, không gọi lại LLM)

Chỉ suy ra được với ngưỡng ≥ ngưỡng lúc chạy. Không tính `q040`.

| Ngưỡng | Trong phạm vi: n | Trả lời | Từ chối nhầm (L1 + L2) | Ngoài phạm vi: n | Từ chối đúng (L1 + L2) | Trả lời sai |
|---|---|---|---|---|---|---|
| 0.50 | 40 | 38/40 (95.0%) | 2/40 (5.0%) (0 + 2) | 9 | 9/9 (100.0%) (2 + 7) | 0/9 (0.0%) |
| 0.55 | 40 | 37/40 (92.5%) | 3/40 (7.5%) (1 + 2) | 9 | 9/9 (100.0%) (5 + 4) | 0/9 (0.0%) |
| 0.57 | 40 | 37/40 (92.5%) | 3/40 (7.5%) (1 + 2) | 9 | 9/9 (100.0%) (8 + 1) | 0/9 (0.0%) |

## Phụ lục: chi tiết từng câu

| Câu | Tập | Nhóm | Phạm vi | dense max | Trạng thái | Model | Trích dẫn hợp lệ/tổng | Khớp chunk kỳ vọng | TTFT | Tổng |
|---|---|---|---|---|---|---|---|---|---|---|
| q001 | dev | dieu_khoan_le | trong | 0.721 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.93 s | 3.39 s |
| q002 | test | dieu_khoan_le | trong | 0.720 | refused_llm | gemini:gemini-3.5-flash | — | — | 2.14 s | 2.64 s |
| q003 | dev | dieu_khoan_le | trong | 0.779 | answered | gemini:gemini-3.5-flash | 1/1 | có | 2.54 s | 3.49 s |
| q004 | dev | dieu_khoan_le | trong | 0.825 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.93 s | 4.74 s |
| q005 | test | dieu_khoan_le | trong | 0.701 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.50 s | 2.63 s |
| q006 | dev | dieu_khoan_le | trong | 0.749 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.54 s | 2.84 s |
| q007 | dev | dieu_khoan_le | trong | 0.687 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.30 s | 2.97 s |
| q008 | dev | dieu_khoan_le | trong | 0.750 | answered | gemini:gemini-3.5-flash | 2/2 | có | 2.42 s | 6.73 s |
| q009 | test | dieu_khoan_le | trong | 0.722 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.19 s | 3.77 s |
| q010 | dev | dieu_khoan_le | trong | 0.741 | refused_llm | gemini:gemini-3.5-flash | — | — | 1.55 s | 2.02 s |
| q011 | dev | dieu_khoan_le | trong | 0.642 | answered | gemini:gemini-3.5-flash | 1/1 | có | 2.05 s | 3.29 s |
| q012 | dev | bang_cong_thuc | trong | 0.535 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.25 s | 2.00 s |
| q013 | dev | bang_cong_thuc | trong | 0.717 | answered | gemini:gemini-3.5-flash | 5/5 | có | 1.99 s | 4.97 s |
| q014 | test | bang_cong_thuc | trong | 0.710 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.15 s | 3.66 s |
| q015 | dev | bang_cong_thuc | trong | 0.665 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.13 s | 3.47 s |
| q016 | dev | bang_cong_thuc | trong | 0.686 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.48 s | 4.67 s |
| q017 | test | bang_cong_thuc | trong | 0.736 | answered | gemini:gemini-3.5-flash | 1/1 | có | 3.92 s | 7.45 s |
| q018 | dev | bang_cong_thuc | trong | 0.762 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.66 s | 5.77 s |
| q019 | dev | bang_cong_thuc | trong | 0.776 | answered | gemini:gemini-3.5-flash | 2/2 | có | 4.83 s | 7.43 s |
| q020 | test | bang_cong_thuc | trong | 0.745 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.54 s | 3.23 s |
| q021 | dev | bang_cong_thuc | trong | 0.748 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.45 s | 3.87 s |
| q022 | dev | tinh_huong | trong | 0.667 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.66 s | 3.01 s |
| q023 | test | tinh_huong | trong | 0.679 | answered | gemini:gemini-3.5-flash | 3/3 | có | 1.39 s | 5.22 s |
| q024 | dev | tinh_huong | trong | 0.685 | answered | gemini:gemini-3.5-flash | 1/1 | có | 2.18 s | 5.10 s |
| q025 | dev | tinh_huong | trong | 0.620 | answered | gemini:gemini-3.5-flash | 1/1 | có | 2.02 s | 5.21 s |
| q026 | test | tinh_huong | trong | 0.723 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.04 s | 1.95 s |
| q027 | dev | tinh_huong | trong | 0.733 | answered | gemini:gemini-3.5-flash | 1/1 | có | 3.73 s | 4.57 s |
| q028 | dev | tinh_huong | trong | 0.625 | answered | gemini:gemini-3.5-flash | 3/3 | có | 2.11 s | 4.04 s |
| q029 | test | tinh_huong | trong | 0.661 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.81 s | 3.22 s |
| q030 | dev | tinh_huong | trong | 0.700 | answered | gemini:gemini-3.5-flash | 1/1 | có | 3.88 s | 4.59 s |
| q031 | dev | tinh_huong | trong | 0.634 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.54 s | 5.57 s |
| q032 | dev | xung_dot_331_543 | trong | 0.712 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.77 s | 3.13 s |
| q033 | dev | xung_dot_331_543 | trong | 0.710 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.27 s | 3.86 s |
| q034 | test | xung_dot_331_543 | trong | 0.717 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.77 s | 3.96 s |
| q035 | dev | xung_dot_331_543 | trong | 0.617 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.68 s | 3.76 s |
| q036 | dev | xung_dot_331_543 | trong | 0.577 | answered | gemini:gemini-3.5-flash | 2/2 | có | 11.66 s | 12.75 s |
| q037 | test | xung_dot_331_543 | trong | 0.711 | answered | gemini:gemini-3.5-flash | 2/2 | có | 6.34 s | 7.39 s |
| q038 | dev | xung_dot_331_543 | trong | 0.713 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.72 s | 3.11 s |
| q039 | dev | xung_dot_331_543 | trong | 0.651 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.33 s | 2.48 s |
| q040 (gap) | test | xung_dot_331_543 | trong | 0.660 | answered | gemini:gemini-3.5-flash | 2/2 | không | 5.82 s | 6.78 s |
| q041 | dev | xung_dot_331_543 | trong | 0.624 | answered | gemini:gemini-3.5-flash | 1/1 | có | 15.50 s | 16.94 s |
| q042 | dev | ngoai_pham_vi | ngoài | 0.520 | refused_llm | gemini:gemini-3.5-flash | — | — | 12.59 s | 13.00 s |
| q043 | test | ngoai_pham_vi | ngoài | 0.628 | refused_llm | gemini:gemini-3.5-flash | — | — | 1.34 s | 1.85 s |
| q044 | dev | ngoai_pham_vi | ngoài | 0.512 | refused_llm | gemini:gemini-3.5-flash | — | — | 20.17 s | 20.59 s |
| q045 | test | ngoai_pham_vi | ngoài | 0.559 | refused_llm | gemini:gemini-3.5-flash | — | — | 2.15 s | 2.73 s |
| q046 | dev | ngoai_pham_vi | ngoài | 0.465 | refused_threshold | — | — | — | — | 0.39 s |
| q047 | test | ngoai_pham_vi | ngoài | 0.392 | refused_threshold | — | — | — | — | 0.36 s |
| q048 | dev | ngoai_pham_vi | ngoài | 0.548 | refused_llm | gemini:gemini-3.5-flash | — | — | 16.70 s | 17.11 s |
| q049 | dev | ngoai_pham_vi | ngoài | 0.564 | refused_llm | gemini:gemini-3.5-flash | — | — | 2.24 s | 2.63 s |
| q050 | dev | ngoai_pham_vi | ngoài | 0.564 | refused_llm | gemini:gemini-3.5-flash | — | — | 1.71 s | 2.10 s |

# Đánh giá toàn trình GĐ6 trên golden set v2 (ĐẦY ĐỦ)

> **ĐẦY ĐỦ.** Đã chạy 50/50 câu.

- Thời điểm dựng báo cáo: 2026-12-31T05:50:00+00:00
- Model chính: `openai_compat:google/gemini-3.5-flash-lite` (thinking `không gửi, theo mặc định của endpoint`); ngưỡng Lớp 1 = 0.50; top-k = 5
- Golden set: `eval/golden_set_v2.json` (50 câu, đã duyệt 50/50); dữ liệu thô `eval/results_e2e_v2_flash_lite.jsonl`
- Chuỗi provider cấu hình (`LLM_PROVIDER_CHAIN`): `openai_compat:google/gemini-3.5-flash-lite` → `openai_compat:deepseek/deepseek-v3.2` → `gemini:gemini-3.5-flash-lite`
- Model thực sự được gọi: `openai_compat:google/gemini-3.5-flash-lite` (48 câu)
- Câu `q040` (`known_gap`) tách khỏi các số đo chính, báo riêng ở mục 4

## 1. Câu trong phạm vi: tỷ lệ trả lời và từ chối nhầm

Không tính `q040` (xem mục 4). `unverified` = LLM trả lời nhưng không trích dẫn nào khớp ngữ cảnh.

| Nhóm | n | Trả lời (có trích dẫn hợp lệ) | Chưa xác minh | Từ chối nhầm Lớp 1 | Từ chối nhầm Lớp 2 | Từ chối nhầm (tổng) |
|---|---|---|---|---|---|---|
| bang_cong_thuc | 10 | 9/10 (90.0%) | 1/10 (10.0%) | 0/10 (0.0%) | 0/10 (0.0%) | 0/10 (0.0%) |
| dieu_khoan_le | 11 | 11/11 (100.0%) | 0/11 (0.0%) | 0/11 (0.0%) | 0/11 (0.0%) | 0/11 (0.0%) |
| tinh_huong | 10 | 10/10 (100.0%) | 0/10 (0.0%) | 0/10 (0.0%) | 0/10 (0.0%) | 0/10 (0.0%) |
| xung_dot_331_543 | 9 | 9/9 (100.0%) | 0/9 (0.0%) | 0/9 (0.0%) | 0/9 (0.0%) | 0/9 (0.0%) |
| TẤT CẢ | 40 | 39/40 (97.5%) | 1/40 (2.5%) | 0/40 (0.0%) | 0/40 (0.0%) | 0/40 (0.0%) |

## 2. Câu ngoài phạm vi: tỷ lệ từ chối đúng

- Từ chối đúng: **9/9 (100.0%)**
  - Lớp 1 (ngưỡng, không gọi LLM): 2/9 (22.2%)
  - Lớp 2 (LLM tự từ chối theo prompt): 7/9 (77.8%)
- Trả lời sai (không từ chối): 0/9 (0.0%)

## 3. Độ chính xác trích dẫn và số liệu

Tính trên 40 câu trong phạm vi mà LLM đã trả lời (không tính `q040`).

- Trích dẫn nằm trong ngữ cảnh truy xuất (hợp lệ): **67/68 (98.5%)** trích dẫn
- Câu có mọi trích dẫn đều hợp lệ: 38/40 (95.0%); câu không có trích dẫn nào: 1/40 (2.5%)
- Khớp `expected_chunk_ids` (trích dẫn hợp lệ trỏ tới ≥1 chunk kỳ vọng): **38/40 (95.0%)**; độ bao phủ chunk kỳ vọng trung bình: 84.4%
- Khớp chuỗi `expected_citations` (đúng nguyên văn trích dẫn kỳ vọng): 28/40 (70.0%)
- Chẩn đoán: ngữ cảnh truy xuất có chứa chunk kỳ vọng: 40/40 (100.0%) (phần còn thiếu là lỗi truy xuất, không phải lỗi sinh)
- Câu có số liệu **không tìm thấy** trong ngữ cảnh: 1/40 (2.5%)

> Đối chiếu số liệu là kiểm tra heuristic: lấy mọi số trong câu trả lời (bỏ phần trong `[...]` và số thứ tự đầu dòng) rồi tìm trong nội dung và metadata (trích dẫn, tên/số hiệu văn bản, `ap_dung`) của các chunk đã truy xuất, tức đúng những gì prompt đưa cho LLM; số suy ra bằng phép tính hoặc viết bằng chữ có thể bị báo thừa, cần người đọc xác nhận các câu dưới đây.

| Câu | Số không có trong ngữ cảnh |
|---|---|
| q039 | 1.2 |

## 4. Rò rỉ chunk bẫy QĐ 331 và câu `q040` (known_gap)

- Chunk bẫy lọt vào ngữ cảnh truy xuất: **0/9** câu
- Chunk bẫy xuất hiện trong nguồn trích dẫn của câu trả lời: **0/9** câu

### q040: Khung điểm rèn luyện điều chỉnh theo QĐ 543 được áp dụng từ học kỳ nào?

- Trạng thái: `answered`; model: openai_compat:google/gemini-3.5-flash-lite; dense_score cao nhất: 0.6597243953079706
- Chunk đáp án kỳ vọng (543_2026_dieu_chinh_danh_gia_ren_luyen#qd-d2) nằm trong ngữ cảnh: **không** (dự kiến là không vì `tim_kiem_mac_dinh=false`)
- Câu trả lời nêu "học kỳ 2": **có**; nêu "2025-2026": **có** (kiểm tra bề mặt bằng regex, cần người đọc xác nhận)

Câu trả lời đầy đủ:

> Khung điểm rèn luyện điều chỉnh theo QĐ 543 được áp dụng từ học kỳ 2 năm học 2025-2026 [543/QĐ-ĐHĐL - Phụ lục 2].

## 5. Độ trễ

Chế độ streaming, đã warm-up bge-m3 và BM25. Số đo LLM chỉ tính câu do `openai_compat:google/gemini-3.5-flash-lite` trả lời (loại câu Lớp 1 và câu chuyển sang model dự phòng: 0 câu).

| Chỉ số | n | p50 | p95 |
|---|---|---|---|
| Truy xuất (mọi câu, gồm nhúng câu hỏi) | 50 | 0.17 s | 0.21 s |
| TTFT | 48 | 1.10 s | 1.48 s |
| Tổng (truy xuất + LLM) | 48 | 1.85 s | 2.76 s |

## 6. Độ nhạy ngưỡng Lớp 1 (ngoại tuyến, dùng lại kết quả Lớp 2 đã lưu, không gọi lại LLM)

Chỉ suy ra được với ngưỡng ≥ ngưỡng lúc chạy. Không tính `q040`.

| Ngưỡng | Trong phạm vi: n | Trả lời | Từ chối nhầm (L1 + L2) | Ngoài phạm vi: n | Từ chối đúng (L1 + L2) | Trả lời sai |
|---|---|---|---|---|---|---|
| 0.50 | 40 | 40/40 (100.0%) | 0/40 (0.0%) (0 + 0) | 9 | 9/9 (100.0%) (2 + 7) | 0/9 (0.0%) |
| 0.55 | 40 | 39/40 (97.5%) | 1/40 (2.5%) (1 + 0) | 9 | 9/9 (100.0%) (5 + 4) | 0/9 (0.0%) |
| 0.57 | 40 | 39/40 (97.5%) | 1/40 (2.5%) (1 + 0) | 9 | 9/9 (100.0%) (8 + 1) | 0/9 (0.0%) |

## Phụ lục: chi tiết từng câu

| Câu | Tập | Nhóm | Phạm vi | dense max | Trạng thái | Model | Trích dẫn hợp lệ/tổng | Khớp chunk kỳ vọng | TTFT | Tổng |
|---|---|---|---|---|---|---|---|---|---|---|
| q001 | dev | dieu_khoan_le | trong | 0.721 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.56 s | 3.10 s |
| q002 | test | dieu_khoan_le | trong | 0.720 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.39 s | 1.71 s |
| q003 | dev | dieu_khoan_le | trong | 0.779 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.27 s | 1.80 s |
| q004 | dev | dieu_khoan_le | trong | 0.825 | answered | openai_compat:google/gemini-3.5-flash-lite | 5/5 | có | 1.25 s | 2.62 s |
| q005 | test | dieu_khoan_le | trong | 0.701 | answered | openai_compat:google/gemini-3.5-flash-lite | 2/2 | có | 1.10 s | 1.54 s |
| q006 | dev | dieu_khoan_le | trong | 0.749 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.53 s | 2.30 s |
| q007 | dev | dieu_khoan_le | trong | 0.687 | answered | openai_compat:google/gemini-3.5-flash-lite | 3/3 | có | 1.21 s | 1.88 s |
| q008 | dev | dieu_khoan_le | trong | 0.750 | answered | openai_compat:google/gemini-3.5-flash-lite | 7/7 | có | 1.26 s | 2.70 s |
| q009 | test | dieu_khoan_le | trong | 0.722 | answered | openai_compat:google/gemini-3.5-flash-lite | 2/2 | có | 0.80 s | 2.25 s |
| q010 | dev | dieu_khoan_le | trong | 0.741 | answered | openai_compat:google/gemini-3.5-flash-lite | 3/3 | có | 0.91 s | 2.44 s |
| q011 | dev | dieu_khoan_le | trong | 0.642 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 0.92 s | 1.42 s |
| q012 | dev | bang_cong_thuc | trong | 0.535 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.00 s | 1.39 s |
| q013 | dev | bang_cong_thuc | trong | 0.717 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | không | 0.76 s | 2.23 s |
| q014 | test | bang_cong_thuc | trong | 0.710 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.12 s | 2.13 s |
| q015 | dev | bang_cong_thuc | trong | 0.665 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.15 s | 2.44 s |
| q016 | dev | bang_cong_thuc | trong | 0.686 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.14 s | 2.62 s |
| q017 | test | bang_cong_thuc | trong | 0.736 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.16 s | 2.56 s |
| q018 | dev | bang_cong_thuc | trong | 0.762 | unverified | openai_compat:google/gemini-3.5-flash-lite | 0/0 | không | 1.03 s | 3.13 s |
| q019 | dev | bang_cong_thuc | trong | 0.776 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.01 s | 2.59 s |
| q020 | test | bang_cong_thuc | trong | 0.745 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 0.57 s | 1.33 s |
| q021 | dev | bang_cong_thuc | trong | 0.748 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.29 s | 2.43 s |
| q022 | dev | tinh_huong | trong | 0.667 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.09 s | 1.60 s |
| q023 | test | tinh_huong | trong | 0.679 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 0.90 s | 1.83 s |
| q024 | dev | tinh_huong | trong | 0.685 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.10 s | 1.98 s |
| q025 | dev | tinh_huong | trong | 0.620 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.17 s | 1.56 s |
| q026 | test | tinh_huong | trong | 0.723 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.09 s | 1.35 s |
| q027 | dev | tinh_huong | trong | 0.733 | answered | openai_compat:google/gemini-3.5-flash-lite | 2/2 | có | 1.19 s | 2.80 s |
| q028 | dev | tinh_huong | trong | 0.625 | answered | openai_compat:google/gemini-3.5-flash-lite | 3/3 | có | 1.21 s | 1.87 s |
| q029 | test | tinh_huong | trong | 0.661 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 0.84 s | 1.80 s |
| q030 | dev | tinh_huong | trong | 0.700 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.09 s | 1.39 s |
| q031 | dev | tinh_huong | trong | 0.634 | answered | openai_compat:google/gemini-3.5-flash-lite | 5/5 | có | 1.06 s | 2.14 s |
| q032 | dev | xung_dot_331_543 | trong | 0.712 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.28 s | 1.67 s |
| q033 | dev | xung_dot_331_543 | trong | 0.710 | answered | openai_compat:google/gemini-3.5-flash-lite | 2/2 | có | 0.85 s | 1.46 s |
| q034 | test | xung_dot_331_543 | trong | 0.717 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 1.17 s | 1.95 s |
| q035 | dev | xung_dot_331_543 | trong | 0.617 | answered | openai_compat:google/gemini-3.5-flash-lite | 2/2 | có | 1.12 s | 1.89 s |
| q036 | dev | xung_dot_331_543 | trong | 0.577 | answered | openai_compat:google/gemini-3.5-flash-lite | 2/2 | có | 1.19 s | 1.57 s |
| q037 | test | xung_dot_331_543 | trong | 0.711 | answered | openai_compat:google/gemini-3.5-flash-lite | 2/2 | có | 1.08 s | 1.57 s |
| q038 | dev | xung_dot_331_543 | trong | 0.713 | answered | openai_compat:google/gemini-3.5-flash-lite | 2/2 | có | 1.08 s | 1.75 s |
| q039 | dev | xung_dot_331_543 | trong | 0.651 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/2 | có | 1.19 s | 1.94 s |
| q040 (gap) | test | xung_dot_331_543 | trong | 0.660 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | không | 1.06 s | 1.39 s |
| q041 | dev | xung_dot_331_543 | trong | 0.624 | answered | openai_compat:google/gemini-3.5-flash-lite | 1/1 | có | 0.82 s | 1.97 s |
| q042 | dev | ngoai_pham_vi | ngoài | 0.520 | refused_llm | openai_compat:google/gemini-3.5-flash-lite | — | — | 1.10 s | 1.43 s |
| q043 | test | ngoai_pham_vi | ngoài | 0.628 | refused_llm | openai_compat:google/gemini-3.5-flash-lite | — | — | 1.56 s | 1.91 s |
| q044 | dev | ngoai_pham_vi | ngoài | 0.512 | refused_llm | openai_compat:google/gemini-3.5-flash-lite | — | — | 1.02 s | 1.36 s |
| q045 | test | ngoai_pham_vi | ngoài | 0.559 | refused_llm | openai_compat:google/gemini-3.5-flash-lite | — | — | 0.96 s | 1.31 s |
| q046 | dev | ngoai_pham_vi | ngoài | 0.465 | refused_threshold | — | — | — | — | 0.15 s |
| q047 | test | ngoai_pham_vi | ngoài | 0.392 | refused_threshold | — | — | — | — | 0.13 s |
| q048 | dev | ngoai_pham_vi | ngoài | 0.548 | refused_llm | openai_compat:google/gemini-3.5-flash-lite | — | — | 1.00 s | 1.34 s |
| q049 | dev | ngoai_pham_vi | ngoài | 0.564 | refused_llm | openai_compat:google/gemini-3.5-flash-lite | — | — | 1.12 s | 1.35 s |
| q050 | dev | ngoai_pham_vi | ngoài | 0.564 | refused_llm | openai_compat:google/gemini-3.5-flash-lite | — | — | 1.00 s | 1.28 s |

# Đánh giá toàn trình GĐ6 trên golden set v2 (SƠ BỘ)

> **SƠ BỘ — chưa đủ bộ.** Đã chạy 15/50 câu (test 15/15, dev 0/35); số liệu sẽ thay đổi khi chạy tiếp bằng `--resume`.

- Thời điểm dựng báo cáo: 2026-12-11T08:38:50+00:00
- Model chính: `gemini-3.5-flash` (thinking `minimal`); ngưỡng Lớp 1 = 0.50; top-k = 5
- Golden set: `eval/golden_set_v2.json` (50 câu, đã duyệt 50/50); dữ liệu thô `eval/results_e2e_v2.jsonl`
- Câu `q040` (`known_gap`) tách khỏi các số đo chính, báo riêng ở mục 4

## 1. Câu trong phạm vi: tỷ lệ trả lời và từ chối nhầm

Không tính `q040` (xem mục 4). `unverified` = LLM trả lời nhưng không trích dẫn nào khớp ngữ cảnh.

| Nhóm | n | Trả lời (có trích dẫn hợp lệ) | Chưa xác minh | Từ chối nhầm Lớp 1 | Từ chối nhầm Lớp 2 | Từ chối nhầm (tổng) |
|---|---|---|---|---|---|---|
| bang_cong_thuc | 3 | 3/3 (100.0%) | 0/3 (0.0%) | 0/3 (0.0%) | 0/3 (0.0%) | 0/3 (0.0%) |
| dieu_khoan_le | 3 | 2/3 (66.7%) | 0/3 (0.0%) | 0/3 (0.0%) | 1/3 (33.3%) | 1/3 (33.3%) |
| tinh_huong | 3 | 3/3 (100.0%) | 0/3 (0.0%) | 0/3 (0.0%) | 0/3 (0.0%) | 0/3 (0.0%) |
| xung_dot_331_543 | 2 | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| TẤT CẢ | 11 | 10/11 (90.9%) | 0/11 (0.0%) | 0/11 (0.0%) | 1/11 (9.1%) | 1/11 (9.1%) |

## 2. Câu ngoài phạm vi: tỷ lệ từ chối đúng

- Từ chối đúng: **3/3 (100.0%)**
  - Lớp 1 (ngưỡng, không gọi LLM): 1/3 (33.3%)
  - Lớp 2 (LLM tự từ chối theo prompt): 2/3 (66.7%)
- Trả lời sai (không từ chối): 0/3 (0.0%)

## 3. Độ chính xác trích dẫn và số liệu

Tính trên 10 câu trong phạm vi mà LLM đã trả lời (không tính `q040`).

- Trích dẫn nằm trong ngữ cảnh truy xuất (hợp lệ): **16/16 (100.0%)** trích dẫn
- Câu có mọi trích dẫn đều hợp lệ: 10/10 (100.0%); câu không có trích dẫn nào: 0/10 (0.0%)
- Khớp `expected_chunk_ids` (trích dẫn hợp lệ trỏ tới ≥1 chunk kỳ vọng): **10/10 (100.0%)**; độ bao phủ chunk kỳ vọng trung bình: 95.0%
- Khớp chuỗi `expected_citations` (đúng nguyên văn trích dẫn kỳ vọng): 10/10 (100.0%)
- Chẩn đoán: ngữ cảnh truy xuất có chứa chunk kỳ vọng: 10/10 (100.0%) (phần còn thiếu là lỗi truy xuất, không phải lỗi sinh)
- Câu có số liệu **không tìm thấy** trong ngữ cảnh: 0/10 (0.0%)

> Đối chiếu số liệu là kiểm tra heuristic: lấy mọi số trong câu trả lời (bỏ phần trong `[...]` và số thứ tự đầu dòng) rồi tìm trong nội dung và metadata (trích dẫn, tên/số hiệu văn bản, `ap_dung`) của các chunk đã truy xuất, tức đúng những gì prompt đưa cho LLM; số suy ra bằng phép tính hoặc viết bằng chữ có thể bị báo thừa, cần người đọc xác nhận các câu dưới đây.

## 4. Rò rỉ chunk bẫy QĐ 331 và câu `q040` (known_gap)

- Chunk bẫy lọt vào ngữ cảnh truy xuất: **0/3** câu
- Chunk bẫy xuất hiện trong nguồn trích dẫn của câu trả lời: **0/3** câu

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
| Truy xuất (mọi câu, gồm nhúng câu hỏi) | 15 | 0.37 s | 0.44 s |
| TTFT | 14 | 1.65 s | 6.00 s |
| Tổng (truy xuất + LLM) | 14 | 3.45 s | 7.41 s |

## 6. Độ nhạy ngưỡng Lớp 1 (ngoại tuyến, dùng lại kết quả Lớp 2 đã lưu, không gọi lại LLM)

Chỉ suy ra được với ngưỡng ≥ ngưỡng lúc chạy. Không tính `q040`.

| Ngưỡng | Trong phạm vi: n | Trả lời | Từ chối nhầm (L1 + L2) | Ngoài phạm vi: n | Từ chối đúng (L1 + L2) | Trả lời sai |
|---|---|---|---|---|---|---|
| 0.50 | 11 | 10/11 (90.9%) | 1/11 (9.1%) (0 + 1) | 3 | 3/3 (100.0%) (1 + 2) | 0/3 (0.0%) |
| 0.55 | 11 | 10/11 (90.9%) | 1/11 (9.1%) (0 + 1) | 3 | 3/3 (100.0%) (1 + 2) | 0/3 (0.0%) |
| 0.57 | 11 | 10/11 (90.9%) | 1/11 (9.1%) (0 + 1) | 3 | 3/3 (100.0%) (2 + 1) | 0/3 (0.0%) |

## Phụ lục: chi tiết từng câu

| Câu | Tập | Nhóm | Phạm vi | dense max | Trạng thái | Model | Trích dẫn hợp lệ/tổng | Khớp chunk kỳ vọng | TTFT | Tổng |
|---|---|---|---|---|---|---|---|---|---|---|
| q002 | test | dieu_khoan_le | trong | 0.720 | refused_llm | gemini:gemini-3.5-flash | — | — | 2.14 s | 2.64 s |
| q005 | test | dieu_khoan_le | trong | 0.701 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.50 s | 2.63 s |
| q009 | test | dieu_khoan_le | trong | 0.722 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.19 s | 3.77 s |
| q014 | test | bang_cong_thuc | trong | 0.710 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.15 s | 3.66 s |
| q017 | test | bang_cong_thuc | trong | 0.736 | answered | gemini:gemini-3.5-flash | 1/1 | có | 3.92 s | 7.45 s |
| q020 | test | bang_cong_thuc | trong | 0.745 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.54 s | 3.23 s |
| q023 | test | tinh_huong | trong | 0.679 | answered | gemini:gemini-3.5-flash | 3/3 | có | 1.39 s | 5.22 s |
| q026 | test | tinh_huong | trong | 0.723 | answered | gemini:gemini-3.5-flash | 2/2 | có | 1.04 s | 1.95 s |
| q029 | test | tinh_huong | trong | 0.661 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.81 s | 3.22 s |
| q034 | test | xung_dot_331_543 | trong | 0.717 | answered | gemini:gemini-3.5-flash | 1/1 | có | 1.77 s | 3.96 s |
| q037 | test | xung_dot_331_543 | trong | 0.711 | answered | gemini:gemini-3.5-flash | 2/2 | có | 6.34 s | 7.39 s |
| q040 (gap) | test | xung_dot_331_543 | trong | 0.660 | answered | gemini:gemini-3.5-flash | 2/2 | không | 5.82 s | 6.78 s |
| q043 | test | ngoai_pham_vi | ngoài | 0.628 | refused_llm | gemini:gemini-3.5-flash | — | — | 1.34 s | 1.85 s |
| q045 | test | ngoai_pham_vi | ngoài | 0.559 | refused_llm | gemini:gemini-3.5-flash | — | — | 2.15 s | 2.73 s |
| q047 | test | ngoai_pham_vi | ngoài | 0.392 | refused_threshold | — | — | — | — | 0.36 s |

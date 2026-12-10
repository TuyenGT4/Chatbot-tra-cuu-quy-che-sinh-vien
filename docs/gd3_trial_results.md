# Chạy thử GĐ3: sinh câu trả lời, trích dẫn, từ chối 2 lớp

- Thời điểm: 2026-12-10T15:35:41+00:00
- Model: gemini:gemini-3.5-flash → gemini:gemini-3.5-flash-lite; ngưỡng Lớp 1 SIMILARITY_THRESHOLD = 0.50; top-k = 5
- Câu hỏi: 15 câu của `eval/golden_set.json` (v1 đã duyệt): 10 ngoài phạm vi, 5 trong phạm vi (tra bảng/số liệu)
- Chế độ streaming; thời gian tính cả bước nhúng câu hỏi bge-m3 trên CPU

## Tổng hợp

- Câu ngoài phạm vi bị từ chối: **10/10** (Lớp 1 ngưỡng: 4, Lớp 2 LLM: 6)
- Câu trong phạm vi được trả lời với trích dẫn hợp lệ và có chunk kỳ vọng: **5/5**
- Trích dẫn hợp lệ (nằm trong ngữ cảnh) ở câu trong phạm vi: **6/6**
- Độ trễ có gọi LLM (11 câu): TTFT trung vị 2.41 s, p90 5.94 s; tổng trung vị 5.96 s, p90 26.83 s
- Độ trễ khi Lớp 1 chặn (4 câu, không gọi LLM): trung vị 0.48 s
- Câu phải dùng model dự phòng: 10; câu lỗi LLM (hết hạn mức, chưa đánh giá): 0

## Chi tiết

| ID | Phạm vi | Câu hỏi | dense max | Trạng thái | Trích dẫn (hợp lệ/tổng) | TTFT (s) | Tổng (s) | Model | Nhận định |
|---|---|---|---|---|---|---|---|---|---|
| q049 | ngoài | Thư viện trường mở cửa lúc mấy giờ? | 0.520 | refused_llm | 0/0 | 3.02 | 27.29 | gemini:gemini-3.5-flash-lite | đúng (từ chối) |
| q050 | ngoài | Lương của giảng viên được tính như thế nào? | 0.628 | refused_llm | 0/0 | 1.82 | 2.28 | gemini:gemini-3.6-flash | đúng (từ chối) |
| q051 | ngoài | Trường có bãi đỗ xe ô tô cho sinh viên không? | 0.512 | refused_llm | 0/0 | 2.06 | 2.76 | gemini:gemini-3.6-flash | đúng (từ chối) |
| q052 | ngoài | Làm sao để đăng ký vào đội bóng đá của trường? | 0.559 | refused_llm | 0/0 | 0.80 | 1.33 | gemini:gemini-3.5-flash | đúng (từ chối) |
| q053 | ngoài | Thủ tục làm hộ chiếu để đi du lịch nước ngoài là gì? | 0.465 | refused_threshold | 0/0 | — | 0.34 | — | đúng (từ chối) |
| q054 | ngoài | Căng tin trường bán những món gì? | 0.392 | refused_threshold | 0/0 | — | 0.46 | — | đúng (từ chối) |
| q055 | ngoài | Điểm chuẩn tuyển sinh ngành Hệ thống điện năm 2025 là bao nhiêu? | 0.548 | refused_llm | 0/0 | 5.58 | 6.43 | gemini:gemini-3.5-flash-lite | đúng (từ chối) |
| q056 | ngoài | Mật khẩu wifi của trường là gì? | 0.564 | refused_llm | 0/0 | 5.58 | 5.96 | gemini:gemini-3.5-flash-lite | đúng (từ chối) |
| q057 | ngoài | Thời tiết Hà Nội tuần này thế nào? | 0.398 | refused_threshold | 0/0 | — | 0.53 | — | đúng (từ chối) |
| q058 | ngoài | Cách cài đặt Python trên máy tính? | 0.360 | refused_threshold | 0/0 | — | 0.50 | — | đúng (từ chối) |
| q001 | trong | Điểm chữ B+ quy đổi sang thang điểm 4 là bao nhiêu? | 0.535 | answered | 1/1 | 1.75 | 2.22 | gemini:gemini-3.5-flash-lite | đúng (trích dẫn hợp lệ, có chunk kỳ vọng) |
| q008 | trong | Hạng tốt nghiệp được xếp loại như thế nào? | 0.721 | answered | 1/1 | 5.94 | 6.91 | gemini:gemini-3.5-flash-lite | đúng (trích dẫn hợp lệ, có chunk kỳ vọng) |
| q021 | trong | Mức học bổng khuyến khích học tập theo từng loại là bao nhiêu? | 0.736 | answered | 1/1 | 2.18 | 26.83 | gemini:gemini-3.5-flash-lite | đúng (trích dẫn hợp lệ, có chunk kỳ vọng) |
| q031 | trong | Tiêu chí ý thức công dân trong quan hệ cộng đồng của phiếu rèn luyện được tối đa bao nhiêu điểm? | 0.678 | answered | 2/2 | 7.10 | 7.70 | gemini:gemini-3.5-flash-lite | đúng (trích dẫn hợp lệ, có chunk kỳ vọng) |
| q037 | trong | Kết quả rèn luyện được xếp loại thế nào theo thang điểm? | 0.734 | answered | 1/1 | 2.41 | 3.21 | gemini:gemini-3.5-flash-lite | đúng (trích dẫn hợp lệ, có chunk kỳ vọng) |

Câu trả lời đầy đủ, nguồn và cảnh báo: `eval/results_generation_trial.json`.

## Nhận xét (viết tay, 2026-12-10)

1. **Từ chối ngoài phạm vi 10/10, không từ chối nhầm câu trong phạm vi (0/5). q001 có dense_score 0,535 (thấp nhất của tập trong phạm vi) vẫn qua Lớp 1 nhờ ngưỡng 0,50.** Lớp 1 (ngưỡng 0,50) chặn 4 câu có dense_score 0,360–0,465 mà không gọi LLM (~0,5 s). 6 câu còn lại có dense_score 0,512–0,628 (cao hơn ngưỡng, nằm trong vùng chồng lấn với câu trong phạm vi) và đều bị Lớp 2 từ chối đúng mẫu câu, kể cả câu bẫy "lương giảng viên" (q050, 0,628) và "thư viện mở cửa" (q049).
2. **Trích dẫn:** 6/6 trích dẫn ở câu trong phạm vi nằm trong ngữ cảnh; 5/5 câu có chunk kỳ vọng của golden set trong nguồn. q008 trích "Điều 28, Khoản 1" trong khi chunk là cả Điều 28: hợp lệ theo luật khớp (chunk cả Điều chứa mọi Khoản), không khớp nguyên văn.
3. **Đối chiếu số liệu (tự động):** mọi con số trong 5 câu trả lời đều có trong chunk nguồn; q001 viết "3,5" cho giá trị "3.5" trong bảng gốc (chỉ khác dấu thập phân).
4. **Hạn mức Gemini:** gói miễn phí giới hạn 20 request/ngày cho mỗi model; trong lần chạy này cả `gemini-3.5-flash` và `gemini-3.6-flash` đều trả 429. Cơ chế fallback hoạt động đúng trên API thật (3.5-flash → 3.6-flash ở q050, q051). 8 câu cuối chạy lại với dự phòng tạm `GEMINI_FALLBACK_MODEL=gemini-3.5-flash-lite` (chỉ đặt cho lần chạy, không đổi `.env`), nên cột Model ghi đúng model đã trả lời từng câu; dòng "Model" ở đầu file là cấu hình của lần chạy cuối. **Cần chạy lại trọn 15 câu bằng `gemini-3.5-flash` khi hạn mức reset** để có số đo độ trễ chuẩn.
5. **Độ trễ** ở trên bị nhiễu: mỗi câu dùng dự phòng phải chờ 1–2 lượt 429 trước; q049 và q021 tổng ~27 s dù TTFT chỉ 2–3 s, do flash-lite phát phần cuối chậm ở lượt đó. Số đo sạch của `gemini-3.5-flash` minimal theo spike GĐ1: TTFT trung vị 0,87 s, tổng 3,34 s.

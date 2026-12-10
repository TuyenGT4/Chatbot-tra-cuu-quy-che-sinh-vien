# Spike Gemini: tổng hợp và đề xuất model (2026-12-10)

Prompt: 6 chunk thật (tim_kiem_mac_dinh, không ocr_noisy_table) + 1 câu hỏi, 2016 token đầu vào (count_tokens).
Mỗi cấu hình chạy 3 lần, streaming. Số liệu: giây, `trung vị (min–max)`. Chi tiết từng lần đo: `spike_gemini_results_run*.md`.

| Model | thinking | TTFT | Tổng | Ký tự ra | Chất lượng (1 câu hỏi mẫu) |
|---|---|---|---|---|---|
| gemini-2.5-flash (đang cấu hình) | — | — | — | — | **404, model không còn khả dụng** |
| gemini-3.5-flash-lite | mặc định | 1.52–2.14 | 1.69–2.24 | 66 | Từ chối sai ("Tôi không tìm thấy…") dù ngữ cảnh có đủ |
| gemini-3.5-flash-lite | minimal | 1.22 (1.09–3.38) | 1.31 | 66 | Từ chối sai |
| gemini-3.5-flash-lite | low | 4.71 (1.93–5.38) | 5.85 | 1105 | Có trả lời |
| gemini-3.5-flash | mặc định | 7.43–7.58 (một lần 94.7) | 9.35–9.73 | ~1260 | Tốt, trích dẫn đúng dạng |
| **gemini-3.5-flash** | **minimal** | **0.87 (0.81–0.93)** | **3.34 (2.40–3.73)** | 1385 | Tốt, trích dẫn đúng dạng |
| gemini-3.5-flash | low | 1.12 (0.94–3.26) | 3.00 (2.68–5.08) | 1125 | Tốt |
| gemini-3.6-flash | mặc định | 7.99–8.08 | 9.63–9.93 | ~1260 | Tốt |
| gemini-3.6-flash | minimal | 0.92 (0.79–1.13) | 2.68 (2.46–3.27) | 1228 | Tốt |
| gemini-3.6-flash | low | — | — | — | 429 (quota) |
| gemini-3.1-flash-lite, 3.7-flash, 3.8-flash | mặc định | — | — | — | 503 ở cả 2 lần thử |
| gemini-omni-flash-preview | mặc định | — | — | — | 429 |

## Đề xuất
- Model chính: `gemini-3.5-flash` + `thinking_level=minimal`: TTFT < 1 s, ổn định, không lỗi ở mọi lần chạy.
- Dự phòng: `gemini-3.6-flash` + `minimal` (nhanh tương đương, nhưng đã gặp 429).
- Không dùng `flash-lite` ở thinking minimal/mặc định vì từ chối sai.
- Phải đổi `GEMINI_MODEL` (đang là gemini-2.5-flash, trả 404). Thêm cấu hình thinking_level vào config ở GĐ3.
- Chất lượng mới thử trên 1 câu hỏi; cần kiểm lại bằng `eval/golden_set.json`.

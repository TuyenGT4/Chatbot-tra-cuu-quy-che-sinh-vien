# Spike Gemini: TTFT và tổng thời gian sinh

- Thời điểm: 2026-12-10T13:51:44+00:00
- Prompt: 6 chunk thật + 1 câu hỏi; ≈1574 token (ước lượng)
- Số lần chạy mỗi model: 3; streaming `generate_content_stream`
- thinking_level: minimal
- Số liệu: giây, dạng `trung vị (min–max)`

| Model | Token vào (API) | TTFT (s) | Tổng (s) | Ký tự ra (TB) | Ghi chú |
|---|---|---|---|---|---|
| `gemini-2.5-flash` | — | — | — | — | count_tokens lỗi: ClientError 404 |
| `gemini-3.5-flash-lite` | 2016 | 1.22 (1.09–3.38) | 1.31 (1.13–3.45) | 66 |  |
| `gemini-3.5-flash` | 2016 | 0.87 (0.81–0.93) | 3.34 (2.40–3.73) | 1385 |  |
| `gemini-3.6-flash` | 2016 | 0.92 (0.79–1.13) | 2.68 (2.46–3.27) | 1228 |  |

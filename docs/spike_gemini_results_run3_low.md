# Spike Gemini: TTFT và tổng thời gian sinh

- Thời điểm: 2026-12-10T13:52:21+00:00
- Prompt: 6 chunk thật + 1 câu hỏi; ≈1574 token (ước lượng)
- Số lần chạy mỗi model: 3; streaming `generate_content_stream`
- thinking_level: low
- Số liệu: giây, dạng `trung vị (min–max)`

| Model | Token vào (API) | TTFT (s) | Tổng (s) | Ký tự ra (TB) | Ghi chú |
|---|---|---|---|---|---|
| `gemini-2.5-flash` | — | — | — | — | count_tokens lỗi: ClientError 404 |
| `gemini-3.5-flash-lite` | 2016 | 4.71 (1.93–5.38) | 5.85 (2.42–6.29) | 1105 |  |
| `gemini-3.5-flash` | 2016 | 1.12 (0.94–3.26) | 3.00 (2.68–5.08) | 1125 |  |
| `gemini-3.6-flash` | 2016 | — | — | — | lần 1 lỗi: ClientError 429 |

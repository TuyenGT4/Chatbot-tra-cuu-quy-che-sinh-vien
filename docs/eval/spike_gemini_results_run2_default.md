# Spike Gemini: TTFT và tổng thời gian sinh

- Thời điểm: 2026-12-10T13:51:11+00:00
- Prompt: 6 chunk thật + 1 câu hỏi; ≈1574 token (ước lượng)
- Số lần chạy mỗi model: 3; streaming `generate_content_stream`
- thinking_level: mặc định
- Số liệu: giây, dạng `trung vị (min–max)`

| Model | Token vào (API) | TTFT (s) | Tổng (s) | Ký tự ra (TB) | Ghi chú |
|---|---|---|---|---|---|
| `gemini-2.5-flash` | — | — | — | — | count_tokens lỗi: ClientError 404 |
| `gemini-3.1-flash-lite` | 2016 | — | — | — | lần 1 lỗi: ServerError 503 |
| `gemini-3.5-flash-lite` | 2016 | 2.14 (1.43–2.97) | 2.24 (1.53–4.20) | 66 |  |
| `gemini-3.5-flash` | 2016 | 7.58 (6.04–8.20) | 9.73 (8.17–9.84) | 1253 |  |
| `gemini-3.6-flash` | 2016 | 8.08 (6.57–8.09) | 9.93 (8.72–10.64) | 1351 |  |
| `gemini-3.7-flash` | 2016 | — | — | — | lần 1 lỗi: ServerError 503 |
| `gemini-3.8-flash` | 2016 | — | — | — | lần 1 lỗi: ServerError 503 |

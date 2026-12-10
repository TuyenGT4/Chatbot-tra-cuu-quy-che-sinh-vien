# Spike Gemini: TTFT và tổng thời gian sinh

- Thời điểm: 2026-12-10T13:39:10+00:00
- Prompt: 6 chunk thật + 1 câu hỏi; ≈1574 token (ước lượng)
- Số lần chạy mỗi model: 3; streaming `generate_content_stream`
- Số liệu: giây, dạng `trung vị (min–max)`

| Model | Token vào (API) | TTFT (s) | Tổng (s) | Ký tự ra (TB) | Ghi chú |
|---|---|---|---|---|---|
| `gemini-2.5-flash` | — | — | — | — | count_tokens lỗi: ClientError 404 |
| `gemini-2.5-flash-lite` | — | — | — | — | count_tokens lỗi: ClientError 404 |
| `gemini-3.1-flash-lite` | 2016 | — | — | — | lần 1 lỗi: ServerError 503 |
| `gemini-3.5-flash` | 2016 | 7.43 (6.25–94.71) | 9.35 (7.78–97.07) | 1277 |  |
| `gemini-3.5-flash-lite` | 2016 | 1.52 (1.23–2.47) | 1.69 (1.32–2.48) | 66 |  |
| `gemini-3.6-flash` | 2016 | 7.99 (7.78–8.89) | 9.63 (9.45–10.94) | 1173 |  |
| `gemini-3.7-flash` | 2016 | — | — | — | lần 1 lỗi: ServerError 503 |
| `gemini-3.8-flash` | 2016 | — | — | — | lần 1 lỗi: ServerError 503 |
| `gemini-omni-flash-preview` | 2016 | — | — | — | lần 1 lỗi: ClientError 429 |

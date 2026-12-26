# Bản đồ tài liệu

Tài liệu kỹ thuật nằm ngay trong `docs/`, mọi báo cáo đo đạc nằm trong `docs/eval/`.

## 1. Tài liệu kỹ thuật & vận hành

| File | Nội dung |
|---|---|
| [embedding.md](embedding.md) | Nạp chunk và vector bge-m3 vào PostgreSQL + pgvector |
| [development.md](development.md) | Chạy từng dịch vụ, Docker Compose, tái tạo dữ liệu và số đo, CI, kịch bản demo |
| [db_operations.md](db_operations.md) | Migration, sao lưu, kiểm tra DB |
| [tien-do-du-an.md](tien-do-du-an.md) | Tiến độ theo từng giai đoạn |
| [P2_REVIEW_CHECKLIST.md](P2_REVIEW_CHECKLIST.md) | Phiếu đối chiếu bảng chép tay với ảnh gốc |

## 2. Bộ đánh giá chính thức (v2 & toàn trình)

| File | Nội dung |
|---|---|
| [eval_retrieval_v2.md](eval/eval_retrieval_v2.md) | Truy xuất trên golden set v2 (50 câu) |
| [eval_e2e_v2.md](eval/eval_e2e_v2.md) | Toàn trình trên golden set v2 |
| [exp_chunking.md](eval/exp_chunking.md) | Thực nghiệm so sánh cách cắt chunk |
| [audit_special_cases_v2.md](eval/audit_special_cases_v2.md) | Phân tích các câu đặc biệt của v2 |
| [eval_multiturn_api.md](eval/eval_multiturn_api.md) | Hội thoại nhiều lượt qua API. **Không chạy** `eval.run_multiturn_eval --report-only` khi thiếu `eval/results_multiturn.jsonl`: lệnh sẽ ghi đè mất kết quả 3/10 lượt |
| [faithfulness_review_v2.md](eval/faithfulness_review_v2.md) | Bảng chấm tay độ trung thực của câu trả lời |

## 3. Đối chứng lịch sử & phụ lục

| File | Nội dung |
|---|---|
| [eval_retrieval.md](eval/eval_retrieval.md) | Truy xuất trên golden set v1 (58 câu) |
| [spike_gemini_results.md](eval/spike_gemini_results.md) | Đo tốc độ để chọn model Gemini; từng lần đo: [run1](eval/spike_gemini_results_run1_default.md), [run2](eval/spike_gemini_results_run2_default.md), [run3 low](eval/spike_gemini_results_run3_low.md), [run3 minimal](eval/spike_gemini_results_run3_minimal.md) |
| [faithfulness_precheck_v2.md](eval/faithfulness_precheck_v2.md) | Tiền kiểm độ trung thực trước khi chấm tay |
| [gd3_trial_results.md](eval/gd3_trial_results.md) | Chạy thử 15 câu ở giai đoạn 3 |

Phiếu duyệt `eval/golden_set*_review.md` được sinh bằng `eval.build_review_sheet` và không đưa vào Git.

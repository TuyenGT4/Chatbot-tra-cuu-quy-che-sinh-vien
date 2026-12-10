# Đánh giá truy xuất GĐ2 (SƠ BỘ)

> **SƠ BỘ — chưa phải kết quả chính thức.** Golden set là bản NHÁP: 0/58 câu đã được người dùng xác nhận (`verified=true`). Nhãn `expected_chunk_ids` là ứng viên do Claude gợi ý; số liệu sẽ thay đổi sau khi đối chiếu văn bản gốc.

- Thời điểm: 2026-12-10T14:31:57+00:00
- Golden set: 58 câu (48 trong phạm vi, 10 ngoài phạm vi), chia dev/test
- top-k = 5; ứng viên mỗi nhánh = 20; RRF k = 60; pre-filter `tim_kiem_mac_dinh = TRUE`
- Độ trễ đo cả bước nhúng câu hỏi bằng bge-m3 trên CPU (trừ BM25 cũng nhúng để tính bù dense_score)

## Toàn bộ câu trong phạm vi

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 48 | 0.601 | 0.802 | 0.846 | 0.938 | 0.877 | 0.828 | 369 | 557 |
| bm25 | 48 | 0.466 | 0.689 | 0.795 | 0.875 | 0.736 | 0.718 | 374 | 559 |
| hybrid | 48 | 0.577 | 0.847 | 0.901 | 0.958 | 0.877 | 0.853 | 379 | 561 |

## Tập dev

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 28 | 0.503 | 0.749 | 0.825 | 0.929 | 0.824 | 0.785 | 362 | 524 |
| bm25 | 28 | 0.433 | 0.618 | 0.746 | 0.857 | 0.717 | 0.674 | 361 | 544 |
| hybrid | 28 | 0.516 | 0.854 | 0.893 | 0.964 | 0.869 | 0.842 | 364 | 552 |

## Tập test

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 20 | 0.738 | 0.875 | 0.875 | 0.950 | 0.950 | 0.889 | 387 | 558 |
| bm25 | 20 | 0.512 | 0.787 | 0.863 | 0.900 | 0.762 | 0.779 | 380 | 583 |
| hybrid | 20 | 0.662 | 0.838 | 0.912 | 0.950 | 0.887 | 0.868 | 399 | 572 |

## Phân bố dense_score cao nhất trong top-k (hybrid)

- Trong phạm vi: min 0.535 · p10 0.681 · trung vị 0.735 · p90 0.776 · max 0.825
- Ngoài phạm vi: min 0.360 · p10 0.389 · trung vị 0.516 · p90 0.570 · max 0.628

## Gợi ý ngưỡng SIMILARITY_THRESHOLD (chọn trên dev, kiểm trên test)

| Ngưỡng | Tập | Giữ câu trong phạm vi | Chặn câu ngoài phạm vi | Balanced acc. |
|---|---|---|---|---|
| 0.55 (gợi ý) | dev | 0.96 | 1.00 | 0.98 |
| 0.55 (gợi ý) | test | 1.00 | 0.40 | 0.70 |
| 0.45 (hiện tại) | test | 1.00 | 0.40 | 0.70 |
| 0.63 (tham khảo, chọn trên toàn bộ) | dev+test | 0.98 | 1.00 | 0.99 |

## Câu trong phạm vi hybrid trượt top-5 (cần xem lại nhãn hoặc truy xuất)

- q046 (dev): Phòng Công tác sinh viên có chức năng gì?
- q047 (test): Phòng Công tác sinh viên có những nhiệm vụ gì?

## Nhận xét (viết tay, 2026-12-10, trên nhãn nháp)

1. **Hybrid đạt tiêu chí GĐ2**: Recall@5 hybrid (0,90) cao hơn dense (0,85) và BM25 (0,80) trên toàn bộ câu trong phạm vi; Hit@5 0,96. Recall@1 hybrid thấp hơn dense một chút (0,58 so với 0,60): RRF đôi khi đẩy chunk khớp từ khóa lên hạng 1. GĐ3 vẫn đưa cả top-5 vào ngữ cảnh nên ảnh hưởng nhỏ; theo dõi lại sau khi nhãn được xác nhận.
2. **Hai câu trượt (q046, q047, về phòng CTSV)**: hybrid trả về `1314_2026_quy_che_ctsv#vb-d34-*` ("Các đơn vị, cá nhân phụ trách công tác sinh viên") và các mục khác của văn bản 71. Có thể đây là đáp án hợp lệ thay thế. **Cần người dùng đối chiếu** rồi bổ sung vào `expected_chunk_ids` nếu đúng.
3. **Ngưỡng dense_score chưa tách tốt câu ngoài phạm vi**: các câu "lương giảng viên" (0,63), "mật khẩu wifi" (0,56), "đội bóng đá" (0,56) vẫn có cosine cao vì gần chủ đề nhà trường. Câu trong phạm vi thấp nhất là 0,535, các câu còn lại ≥ 0,64.
   - Ngưỡng 0,45 hiện tại chỉ chặn 2/5 câu ngoài phạm vi ở tập test. Ngưỡng 0,63 tách gần hoàn hảo khi chọn trên toàn bộ dữ liệu, nhưng đó là khớp quá mức (overfit) trên 10 câu và sẽ chặn nhầm câu trong phạm vi thấp nhất (0,535).
   - Đề xuất GĐ3: nâng `SIMILARITY_THRESHOLD` lên khoảng 0,55–0,60 làm lớp chặn thứ nhất, và **bắt buộc** giữ lớp thứ hai là system prompt từ chối ("Tôi không tìm thấy thông tin này…") khi ngữ cảnh không chứa câu trả lời.
   - Chỉ có 10 câu ngoài phạm vi (5/tập), nên ước lượng ngưỡng còn rất dao động; cần thêm câu ngoài phạm vi "gần chủ đề" khi duyệt golden set.
4. **Độ trễ** khoảng 350 ms/câu, chủ yếu do nhúng câu hỏi bằng bge-m3 trên CPU; phần SQL và BM25 chỉ vài ms. Nếu cần nhanh hơn có thể cache embedding câu hỏi lặp lại (GĐ4).

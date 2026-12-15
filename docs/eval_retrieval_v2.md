# Đánh giá truy xuất GĐ2 (CHÍNH THỨC)

> **CHÍNH THỨC.** Golden set đã được người dùng đối chiếu văn bản gốc và duyệt 50/50 câu (`verified=true`).

- Thời điểm: 2026-12-11T07:29:35+00:00
- Golden set: 50 câu (41 trong phạm vi, 9 ngoài phạm vi), chia dev/test; 1 câu `known_gap` tách khỏi số đo
- top-k = 5; ứng viên mỗi nhánh = 20; RRF k = 60; pre-filter `tim_kiem_mac_dinh = TRUE`
- Độ trễ đo cả bước nhúng câu hỏi bằng bge-m3 trên CPU (trừ BM25 cũng nhúng để tính bù dense_score)

## Toàn bộ câu trong phạm vi

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 40 | 0.542 | 0.734 | 0.824 | 0.900 | 0.827 | 0.791 | 358 | 395 |
| bm25 | 40 | 0.473 | 0.683 | 0.720 | 0.900 | 0.776 | 0.691 | 350 | 412 |
| hybrid | 40 | 0.549 | 0.844 | 0.917 | 1.000 | 0.896 | 0.855 | 359 | 417 |

## Tập dev

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 29 | 0.490 | 0.667 | 0.775 | 0.862 | 0.779 | 0.745 | 358 | 395 |
| bm25 | 29 | 0.411 | 0.649 | 0.666 | 0.897 | 0.743 | 0.638 | 349 | 391 |
| hybrid | 29 | 0.498 | 0.820 | 0.902 | 1.000 | 0.879 | 0.838 | 359 | 414 |

## Tập test

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 11 | 0.682 | 0.909 | 0.955 | 1.000 | 0.955 | 0.913 | 356 | 390 |
| bm25 | 11 | 0.636 | 0.773 | 0.864 | 0.909 | 0.864 | 0.831 | 352 | 440 |
| hybrid | 11 | 0.682 | 0.909 | 0.955 | 1.000 | 0.939 | 0.901 | 354 | 400 |

## Hybrid theo nhóm câu hỏi

| Nhóm | n | Recall@5 | Hit@5 | MRR@5 |
|---|---|---|---|---|
| dieu_khoan_le | 11 | 0.955 | 1.000 | 0.955 |
| bang_cong_thuc | 10 | 0.917 | 1.000 | 0.950 |
| tinh_huong | 10 | 0.950 | 1.000 | 0.867 |
| xung_dot_331_543 | 9 | 0.833 | 1.000 | 0.796 |

## Chunk bẫy (QĐ 331 đã bị QĐ 543 sửa đổi) lọt vào top-5

- Số câu có bẫy: 9; số câu để lọt chunk bẫy: 0

## Câu kiểm thử lỗ hổng metadata (`known_gap`, KHÔNG tính vào số đo ở trên)

Chunk đáp án có `tim_kiem_mac_dinh = false` nên truy xuất mặc định trượt là điều dự kiến, không phải lỗi thuật toán; các câu này dùng cho đánh giá toàn trình.

- q040 (test): Khung điểm rèn luyện điều chỉnh theo QĐ 543 được áp dụng từ học kỳ nào? — Hit@5 = 0; top-5: 543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p9, 543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p5, 543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p2, 543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc2-p4, 543_2026_dieu_chinh_danh_gia_ren_luyen#pl-phuluc1-p2

## Phân bố dense_score cao nhất trong top-k (hybrid)

- Trong phạm vi: min 0.535 · p10 0.624 · trung vị 0.710 · p90 0.750 · max 0.825
- Ngoài phạm vi: min 0.392 · p10 0.451 · trung vị 0.548 · p90 0.576 · max 0.628

## Gợi ý ngưỡng SIMILARITY_THRESHOLD (chọn trên dev, kiểm trên test)

| Ngưỡng | Tập | Giữ câu trong phạm vi | Chặn câu ngoài phạm vi | Balanced acc. |
|---|---|---|---|---|
| 0.57 (gợi ý) | dev | 0.97 | 1.00 | 0.98 |
| 0.57 (gợi ý) | test | 1.00 | 0.67 | 0.83 |
| 0.50 (hiện tại) | test | 1.00 | 0.33 | 0.67 |
| 0.57 (tham khảo, chọn trên toàn bộ) | dev+test | 0.98 | 0.89 | 0.93 |

## Câu trong phạm vi hybrid trượt top-5 (cần xem lại nhãn hoặc truy xuất)

- (không có)

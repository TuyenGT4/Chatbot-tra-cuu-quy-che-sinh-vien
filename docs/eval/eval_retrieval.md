# Đánh giá truy xuất GĐ2 (CHÍNH THỨC)

> **CHÍNH THỨC.** Golden set đã được người dùng đối chiếu văn bản gốc và duyệt 58/58 câu (`verified=true`).

- Thời điểm: 2026-12-10T15:07:08+00:00
- Golden set: 58 câu (48 trong phạm vi, 10 ngoài phạm vi), chia dev/test
- top-k = 5; ứng viên mỗi nhánh = 20; RRF k = 60; pre-filter `tim_kiem_mac_dinh = TRUE`
- Độ trễ đo cả bước nhúng câu hỏi bằng bge-m3 trên CPU (trừ BM25 cũng nhúng để tính bù dense_score)

## Toàn bộ câu trong phạm vi

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 48 | 0.615 | 0.841 | 0.878 | 0.958 | 0.917 | 0.873 | 400 | 550 |
| bm25 | 48 | 0.441 | 0.722 | 0.817 | 0.938 | 0.739 | 0.727 | 419 | 558 |
| hybrid | 48 | 0.593 | 0.856 | 0.944 | 1.000 | 0.922 | 0.898 | 403 | 557 |

## Tập dev

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 28 | 0.525 | 0.801 | 0.865 | 0.929 | 0.875 | 0.848 | 403 | 563 |
| bm25 | 28 | 0.387 | 0.657 | 0.767 | 0.929 | 0.711 | 0.677 | 427 | 552 |
| hybrid | 28 | 0.531 | 0.852 | 0.949 | 1.000 | 0.911 | 0.900 | 401 | 560 |

## Tập test

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 20 | 0.742 | 0.896 | 0.896 | 1.000 | 0.975 | 0.908 | 394 | 544 |
| bm25 | 20 | 0.517 | 0.812 | 0.887 | 0.950 | 0.779 | 0.797 | 410 | 554 |
| hybrid | 20 | 0.679 | 0.863 | 0.938 | 1.000 | 0.938 | 0.896 | 422 | 553 |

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

- (không có)


## Nhận xét (viết tay, 2026-12-10, golden set v1 đã duyệt 58/58)

1. **Hybrid đạt tiêu chí GĐ2.** Recall@5: hybrid 0,944 > dense 0,878 > BM25 0,817. Hit@5 của hybrid là 1,000: cả 48 câu trong phạm vi đều có ít nhất một chunk đúng trong top-5. MRR@5 0,922, nDCG@5 0,898 cũng cao nhất. Recall@1 hybrid (0,593) vẫn thấp hơn dense (0,615) một chút; GĐ3 đưa cả top-5 vào ngữ cảnh nên ảnh hưởng nhỏ.
2. **Nhãn sau duyệt.** 12 câu được chỉnh (q001, q003, q007, q015, q019, q027, q032, q040, q043, q046, q047, q048). Mọi chunk_id thêm vào đều tồn tại và có `tim_kiem_mac_dinh = TRUE`. Hai câu trượt ở bản nháp (q046, q047) nay đã có nhãn `1314_2026_quy_che_ctsv#vb-d34-p1`.
3. **Phân bố dense_score cao nhất trong top-5 (hybrid):** trong phạm vi 0,535–0,825 (trung vị 0,735), ngoài phạm vi 0,360–0,628 (trung vị 0,516). Hai vùng chồng nhau ở khoảng 0,535–0,628. Việc chốt `SIMILARITY_THRESHOLD` để sang GĐ3; bảng gợi ý ở trên chỉ mang tính tham khảo, vì mới có 10 câu ngoài phạm vi.
4. **Độ trễ** khoảng 400 ms/câu (p95 ~ 555 ms), chủ yếu do nhúng câu hỏi bằng bge-m3 trên CPU.
5. **Golden set v2** (`eval/golden_set_v2.json`, 50 câu theo đặc tả Bước 2: 4 nhóm, có `expected_citations` và bẫy xung đột QĐ 331–543) **đã duyệt 50/50 (2026-12-11) và là bộ CHÍNH THỨC**, báo cáo riêng ở `docs/eval/eval_retrieval_v2.md`. Số đo v1 trong báo cáo này là đối chứng độ phủ. Phiếu duyệt v2: `docs/eval/golden_set_v2_review.md`.

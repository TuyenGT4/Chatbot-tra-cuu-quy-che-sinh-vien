# Đánh giá truy xuất GĐ2 (SƠ BỘ)

> **SƠ BỘ — chưa phải kết quả chính thức.** Golden set là bản NHÁP: 0/50 câu đã được người dùng xác nhận (`verified=true`). Nhãn `expected_chunk_ids` là ứng viên do Claude gợi ý; số liệu sẽ thay đổi sau khi đối chiếu văn bản gốc.

- Thời điểm: 2026-12-10T15:02:29+00:00
- Golden set: 50 câu (41 trong phạm vi, 9 ngoài phạm vi), chia dev/test
- top-k = 5; ứng viên mỗi nhánh = 20; RRF k = 60; pre-filter `tim_kiem_mac_dinh = TRUE`
- Độ trễ đo cả bước nhúng câu hỏi bằng bge-m3 trên CPU (trừ BM25 cũng nhúng để tính bù dense_score)

## Toàn bộ câu trong phạm vi

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 41 | 0.533 | 0.699 | 0.783 | 0.878 | 0.789 | 0.748 | 415 | 644 |
| bm25 | 41 | 0.450 | 0.658 | 0.695 | 0.854 | 0.749 | 0.665 | 395 | 665 |
| hybrid | 41 | 0.543 | 0.807 | 0.868 | 0.951 | 0.860 | 0.815 | 404 | 673 |

## Tập dev

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 29 | 0.494 | 0.643 | 0.745 | 0.862 | 0.753 | 0.711 | 411 | 665 |
| bm25 | 29 | 0.395 | 0.637 | 0.655 | 0.862 | 0.731 | 0.625 | 396 | 669 |
| hybrid | 29 | 0.510 | 0.795 | 0.866 | 0.966 | 0.859 | 0.811 | 402 | 680 |

## Tập test

| Cấu hình | n | Recall@1 | Recall@3 | Recall@5 | Hit@5 | MRR@5 | nDCG@5 | Trễ p50 (ms) | Trễ p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| dense | 12 | 0.625 | 0.833 | 0.875 | 0.917 | 0.875 | 0.837 | 436 | 625 |
| bm25 | 12 | 0.583 | 0.708 | 0.792 | 0.833 | 0.792 | 0.762 | 393 | 634 |
| hybrid | 12 | 0.625 | 0.833 | 0.875 | 0.917 | 0.861 | 0.826 | 416 | 629 |

## Phân bố dense_score cao nhất trong top-k (hybrid)

- Trong phạm vi: min 0.535 · p10 0.624 · trung vị 0.710 · p90 0.750 · max 0.825
- Ngoài phạm vi: min 0.392 · p10 0.451 · trung vị 0.548 · p90 0.576 · max 0.628

## Gợi ý ngưỡng SIMILARITY_THRESHOLD (chọn trên dev, kiểm trên test)

| Ngưỡng | Tập | Giữ câu trong phạm vi | Chặn câu ngoài phạm vi | Balanced acc. |
|---|---|---|---|---|
| 0.57 (gợi ý) | dev | 0.97 | 1.00 | 0.98 |
| 0.57 (gợi ý) | test | 1.00 | 0.67 | 0.83 |
| 0.45 (hiện tại) | test | 1.00 | 0.33 | 0.67 |
| 0.57 (tham khảo, chọn trên toàn bộ) | dev+test | 0.98 | 0.89 | 0.93 |

## Câu trong phạm vi hybrid trượt top-5 (cần xem lại nhãn hoặc truy xuất)

- q010 (dev): Phòng Công tác sinh viên có chức năng gì?
- q040 (test): Khung điểm rèn luyện điều chỉnh theo QĐ 543 được áp dụng từ học kỳ nào?

## Nhận xét (viết tay, 2026-12-10, trên golden set v2 NHÁP, chưa duyệt)

1. **Golden set v2** theo đặc tả người dùng: 50 câu = 41 trong phạm vi chia 4 nhóm (điều khoản lẻ 11, bảng/công thức 10, tình huống sinh viên 10, bẫy xung đột QĐ 331–543 là 10) + 9 ngoài phạm vi; dev 35 / test 15; phủ đủ 12 văn bản có chunk tìm kiếm mặc định. Số liệu bên trên chỉ là sơ bộ cho tới khi người dùng đặt `verified=true`.
2. **Hybrid vẫn tốt nhất**: Recall@5 0,87 so với dense 0,78 và BM25 0,70; Hit@5 0,95. Bộ v2 khó hơn v1 (nhiều câu tình huống và bảng), nên số liệu thấp hơn bản 58 câu cũ (0,90).
3. **Hai câu trượt top-5**:
   - q010 (chức năng Phòng CTSV): chunk `71…#vb-cIIm1` ngắn và không chứa cụm "Phòng Công tác sinh viên" (tiêu đề văn bản chỉ ghi "phòng CTSV"); `1314…#vb-d34-p1` là đáp án hợp lệ cạnh tranh, đề xuất thêm vào nhãn. Đã thử mở rộng viết tắt trong tokenizer BM25: không cải thiện hybrid nên đã hoàn tác. Cách sửa gốc (ghi tên đầy đủ vào `doc_title` rồi chunk và embed lại) chờ người dùng quyết.
   - q040 (QĐ 543 áp dụng từ học kỳ nào): đáp án nằm ở `543…#qd-d2`, chunk phần quyết định có `tim_kiem_mac_dinh=false`, nên truy xuất mặc định không thể tìm thấy. Đây là lỗ hổng có chủ đích của nhóm bẫy: thông tin hiệu lực đang nằm ở metadata `ap_dung` chứ không ở chunk tìm kiếm được; GĐ3 nên đưa `ap_dung`/`effective_date` vào ngữ cảnh khi trả lời.
4. **Bẫy xung đột**: các chunk QĐ 331 bị QĐ 543 sửa đổi (`trap_chunk_ids`) bị loại sẵn nhờ lọc `tim_kiem_mac_dinh`, nên không xuất hiện trong top-5. Chưa có chỉ số riêng đếm "dính bẫy"; có thể thêm vào `run_eval` ở Bước 3.
5. **Ngưỡng**: ngưỡng chọn trên dev là 0,57, chặn 2/3 câu ngoài phạm vi ở tập test (0,45 hiện tại chỉ chặn 1/3). Vẫn giữ đề xuất 0,55–0,60 cộng lớp từ chối trong system prompt; chỉ có 9 câu ngoài phạm vi nên ước lượng còn dao động.

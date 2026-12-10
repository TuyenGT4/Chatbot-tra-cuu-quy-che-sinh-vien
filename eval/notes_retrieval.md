## Nhận xét (viết tay, 2026-12-10, golden set v1 đã duyệt 58/58)

1. **Hybrid đạt tiêu chí GĐ2.** Recall@5: hybrid 0,944 > dense 0,878 > BM25 0,817. Hit@5 của hybrid là 1,000: cả 48 câu trong phạm vi đều có ít nhất một chunk đúng trong top-5. MRR@5 0,922, nDCG@5 0,898 cũng cao nhất. Recall@1 hybrid (0,593) vẫn thấp hơn dense (0,615) một chút; GĐ3 đưa cả top-5 vào ngữ cảnh nên ảnh hưởng nhỏ.
2. **Nhãn sau duyệt.** 12 câu được chỉnh (q001, q003, q007, q015, q019, q027, q032, q040, q043, q046, q047, q048). Mọi chunk_id thêm vào đều tồn tại và có `tim_kiem_mac_dinh = TRUE`. Hai câu trượt ở bản nháp (q046, q047) nay đã có nhãn `1314_2026_quy_che_ctsv#vb-d34-p1`.
3. **Phân bố dense_score cao nhất trong top-5 (hybrid):** trong phạm vi 0,535–0,825 (trung vị 0,735), ngoài phạm vi 0,360–0,628 (trung vị 0,516). Hai vùng chồng nhau ở khoảng 0,535–0,628. Việc chốt `SIMILARITY_THRESHOLD` để sang GĐ3; bảng gợi ý ở trên chỉ mang tính tham khảo, vì mới có 10 câu ngoài phạm vi.
4. **Độ trễ** khoảng 400 ms/câu (p95 ~ 555 ms), chủ yếu do nhúng câu hỏi bằng bge-m3 trên CPU.
5. **Golden set v2** (`eval/golden_set_v2.json`, 50 câu theo đặc tả Bước 2: 4 nhóm, có `expected_citations` và bẫy xung đột QĐ 331–543) **đang chờ duyệt riêng**, KHÔNG nằm trong số đo chính thức này. Phiếu duyệt: `docs/golden_set_v2_review.md`. Kết quả chạy nháp: `eval/results_retrieval_v2.json`.

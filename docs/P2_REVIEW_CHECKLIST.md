# P2 — CHECKLIST ĐỐI CHIẾU BẢN CHÉP TAY (Nhóm 1: QĐ 1835 + QĐ 1018)

STATUS: DRAFT - CHỜ NGƯỜI DÙNG ĐỐI CHIẾU
Ngày lập: 2026-12-10

Mỗi mục dưới đây là một điểm "soi 1 lần": mở đúng ảnh PNG gốc, nhìn đúng ô/dòng, xác nhận Đúng/Sai.
Ảnh gốc nằm trong `.tmp_pdf_pages/` (đã gitignore). Chưa chạy lại `chunk.py`, chưa gỡ cờ `ocr_noisy_table`.

---

## A. QĐ 1835 (Quy chế đào tạo)

### A1. Điều 7 — Khung giờ học  → `1835_dieu7_khung_gio_hoc.md`
Ảnh: `.tmp_pdf_pages/1835_p09.png`, `1835_p10.png`

- [ ] Giờ bắt đầu/kết thúc 14 tiết đúng từng phút (SÁNG 1–5, CHIỀU 6–10, TỐI 11–14).
- [ ] "Thời gian nghỉ" = 10 phút chỉ ở Tiết 3 và Tiết 8; các tiết khác 05 phút; Tiết 5/10/14 bỏ trống.
- [ ] Câu dẫn: "từ 7h00 giờ đến 21h05", "thứ 2 đến thứ 7", "01 tiết là 50 phút".
- [ ] [CẦN QUYẾT ĐỊNH] Cột "STT tiết ghi trong TKB" trong bản gốc là ô MẪU chấm điền; chữ số in rời (1–9, 0, 1–4). Có nên giữ cột này trong dữ liệu không, hay bỏ đi cho gọn?

### A2. Điều 20 — Đánh giá & tính điểm học phần  → `1835_dieu20_danh_gia_hoc_phan.md`
Ảnh: `.tmp_pdf_pages/1835_p28.png`, `1835_p29.png`

- [ ] Công thức 1b trực tiếp: `a = (a₁*3 + a₂*7)/10` (3/7).
- [ ] Công thức 1b trực tuyến: `a = (a₁*5 + a₂*5)/10` (5/5).
- [ ] Bảng quy đổi 5a: mốc điểm 10 ↔ điểm chữ ↔ thang 4 (A=4,0 từ 8,5–10; B⁺=3,5; B=3,0; C⁺=2,5; C=2,0; D⁺=1,5; D=1,0; F=0,0 dưới 4,0).
- [ ] 5b: P từ 5,0 trở lên; F dưới 5,0.
- [ ] **⚠ PHÁT HIỆN QUAN TRỌNG (khác ghi chú ban đầu):** Khoản 8a bản gốc ghi "điểm I sẽ được chuyển thành điểm **F**" — CHỈ điểm F, KHÔNG phải "E/F". Xác nhận giúp mình.

### A3. Điều 23 — Đánh giá kết quả học kỳ/năm  → `1835_dieu23_danh_gia_hoc_ky.md`
Ảnh: `.tmp_pdf_pages/1835_p33.png`, `1835_p34.png`

- [ ] Khoản 2: bảng quy đổi điểm chữ → thang 4 (8 dòng A..F).
- [ ] Khoản 3: công thức GPA `A = Σ(aᵢ·nᵢ) / Σ(nᵢ)`, i=1..N.
- [ ] Khoản 8: bảng xếp loại học lực (Xuất sắc 3,60–4,0 … Kém dưới 1,00/0,80).
- [ ] [CẦN QUYẾT ĐỊNH] Khoản 8 bản gốc in LẪN dấu "," và "." thập phân ở các dòng dưới ("1.49", "0.80", "1.00"). Mình giữ NGUYÊN như bản in. Bạn muốn giữ nguyên hay chuẩn hóa hết về dấu phẩy?
- [ ] Khoản 9: bảng xếp hạng năm đào tạo — dấu bất đẳng thức `M ≤ N < 2M`, `2M ≤ N < 3M`, `3M ≤ N < 4M`, `4M ≤ N < 5M`; mốc "5M" ở Năm thứ năm; ô "Cử nhân" Năm thứ năm bỏ trống.

### A4. Điều 24 — Quy trình cảnh báo/buộc thôi học  → `1835_dieu24_quy_trinh_cbht.md`
Ảnh: `.tmp_pdf_pages/1835_p35.png`, `1835_p36.png`, `1835_p37.png`

- [ ] Khoản 1: cảnh báo dưới 0,80 (học kỳ đầu) / dưới 1,00 (học kỳ sau).
- [ ] Khoản 2: 5 trường hợp buộc thôi học (a..đ), gồm "02 học kỳ liên tiếp" và "03 học kỳ".
- [ ] Bảng 7 bước đủ 7 dòng, đúng cột Trách nhiệm thực hiện / phối hợp và cột Thời gian (05 ngày làm việc / 10 ngày làm việc / 02 ngày / 01 buổi / 05 ngày).
- [ ] **Khoản 4c:** tên dịch vụ nhắn tin là "**Vnpay**" (đã xác nhận trên ảnh p37) — đúng là Vnpay chứ không phải tên khác?

### A5. (PHÁT SINH — ngoài danh sách file ban đầu) các công thức khác đã đọc được
Chưa tạo file riêng; chờ bạn quyết định có cần không.

- [ ] Điều 4 khoản 2b (ảnh `1835_p06.png`): Học phí học kỳ = `Σ(i=1..n) TCHPᵢ * MHPᵢ`. (Bản gốc có chỗ in lặp "trong trong".)
- [ ] Điều 26 khoản 3 (ảnh `1835_p39.png`): điểm đồ án/khóa luận `b = (b₁*3 + b₂*7)/10`.
- [ ] Điều 28 khoản 1a (ảnh `1835_p40.png`): loại Xuất sắc đạt ĐTB tích lũy **≥ 3,60** (dấu ≥, không phải >); Giỏi 3,20–3,59; Khá 2,50–3,19; Trung bình 2,00–2,49.

---

## B. QĐ 1018 (Quy chế học bổng)

### B1. Điều 6 — Mức học bổng KKHT  → `1018_dieu6_muc_hoc_bong.md` (đã có từ v4)
Ảnh: `.tmp_pdf_pages/1018_p05.png`, `1018_p06.png`

- [ ] Bảng 9 dòng (Xuất sắc x120%; Giỏi x110% 2 dòng; Khá = học phí học kỳ 5 dòng) — khớp với ảnh p05.
- [ ] Công thức: `Học phí học kỳ = Σ(i=1..n) TCHPᵢ * MHPᵢ`.
- [ ] Phần "Trong đó": n / TCHPᵢ / MHPᵢ.
- [ ] [CẦN QUYẾT ĐỊNH] Bản gốc dòng TCHPᵢ in LẶP chữ "trong trong" ("...học phần thứ i trong trong học kỳ đó"). File hiện tại đang ghi 1 chữ "trong". Giữ đúng bản gốc (lặp) hay để 1 chữ cho sạch?

---

## C. Tổng hợp vị trí [KHÔNG RÕ]
Trong Nhóm 1 KHÔNG có vị trí nào phải ghi `[KHÔNG RÕ]`: bản PDF gốc là văn bản số (text rõ nét), đọc được toàn bộ số liệu/dấu bất đẳng thức/công thức. Các điểm cần bạn quyết định đều là "quy ước trình bày" (dấu thập phân lẫn lộn, chữ in lặp, cột mẫu TKB), không phải chỗ mờ không đọc được.

## D. Khác biệt so với OCR cũ (điểm đáng chú ý)
1. **Điều 20.8a**: OCR/ghi chú cũ nói "I → E/F"; bản gốc chỉ có "I → **F**".
2. **Điều 23.9**: dấu bất đẳng thức và mốc "5M" rõ ràng trong bản gốc (OCR cũ dễ vỡ các ký hiệu ≤, M, N).
3. **Điều 28.1a**: dấu "**≥** 3,60" (OCR dễ nuốt mất dấu ≥).
4. Các công thức có chỉ số dưới (a₁, a₂, b₁, b₂, TCHPᵢ, MHPᵢ, nᵢ) đều bị OCR làm phẳng — nay đã chép lại đúng.

## E. Đề xuất cấu hình manifest.json (CHƯA áp dụng — chờ duyệt)
Sau khi bạn duyệt nội dung, mình đề xuất với mỗi Điều đã có file chép tay:
- Thêm/giữ mục `bang_ocr_nhieu` cho 1835 Điều 7, 20, 23, 24 (đã có), trỏ `patch` tới file .md tương ứng để thay phần bảng/công thức OCR vỡ.
- (Tùy chọn) bổ sung Điều 4, 26, 28 nếu bạn muốn chèn công thức sạch.
- Chỉ sau khi patch xong mới **gỡ cờ `ocr_noisy_table`** cho đúng các chunk đã được thay bằng bản chép tay.

---

# NHÓM 2 — 331, 543, 1089

Nguồn PDF gốc là văn bản số (text rõ), đọc được toàn bộ. File nháp đã tạo:
`331_dieu8_quy_trinh_ren_luyen.md`, `543_PL2_huong_dan_cham_ren_luyen.md`, `1089_PL2_ho_so_mien_giam.md`.

## N2.A — 331 Điều 8 (Quy trình đánh giá KQRL, Chương IV)
- [ ] Bảng 8 bước đánh giá KQRL khớp ảnh.
- [ ] [CẦN QUYẾT ĐỊNH] Bước 2 bản gốc in LẶP "minh chứng minh chứng" — giữ nguyên hay rút 1?
- [ ] [CẦN XÁC NHẬN] Bước 4 ô bản gốc bị cắt "...của lớp danh"; mình hoàn thành thành "lớp danh nghĩa" theo ngữ cảnh. Bạn xác nhận giúp.
- [ ] Bước 5 và 7 cột thời gian để TRỐNG đúng theo bản gốc.

## N2.B — 543 Phụ lục 2 (Hướng dẫn chấm rèn luyện)
- [ ] Bảng chấm 5 mục: Mục1=20, Mục2=25, Mục3=20, Mục4=25, Mục5=10, Tổng=100.
- [ ] Các mốc điểm chi tiết: 1.1.3=2; 3.2 tối đa=5.
- [ ] [MÂU THUẪN NGUỒN] Mục 5.3: PL2 ghi "mục 1,2,3,**5**" nhưng PL1 ghi "mục 1,2,3,**4**". Đã giữ nguyên mỗi bản theo đúng gốc. Cần bạn xác định bản nào đúng.
- [ ] [GHI CHÚ] Ô HDC của 5.4 có dư chữ do copy-paste trong bản gốc — đã giữ nguyên, cần bạn xem.

## N2.C — 1089 Phụ lục II (Hồ sơ miễn/giảm học phí, hỗ trợ)
- [ ] 10 dòng, 6 nhóm I–VI (Miễn 100% / Giảm 70% / Giảm 50% / Hỗ trợ chi phí HT / Hỗ trợ HT / Hỗ trợ EPU).
- [ ] [GHI CHÚ] Mục I số khoản nhảy 4 → 6 → 7 (bỏ khoản 5 Điều 5) — đúng theo bản gốc, giữ nguyên.
- [ ] [CẦN ĐỐI CHIẾU] Mục 9: danh sách 16 dân tộc (Cống, Mảng, Pu Péo, Si La, Cờ Lao, Bố Y, La Ha, Ngái, Chứt, Ơ Đu, Brâu, Rơ Măm, Lô Lô, Lự, Pà Thẻn, La Hủ) — xác nhận chính tả.

---

# NHÓM 3 — 1800, 2022

## N3.A — 1800 (Văn hóa học đường) — lỗi nhỏ ảnh hưởng câu trả lời
- [x] Điều 7 khoản 1: tên app chính thức = **"App OneUni"** (OCR cũ "App Onen)" → SAI). Ảnh: `1800_p05.png`.
- [x] Điều 15 khoản 1b: email phản ánh = **cthssv@epu.edu.vn** (OCR cũ "cthssv(@epu.edu.vn"). Ảnh: `1800_p10.png`.
- [ ] [ĐỀ XUẤT] 2 lỗi này là lỗi text (không phải bảng) → nên thêm vào `ocr_fixes.json` (nếu "cthssv(@→cthssv@" đã có ở v4 thì chỉ cần bổ sung "App Onen)→App OneUni"). CHƯA áp dụng, chờ duyệt.

## N3.B — 2022 (Quy trình kỷ luật SV)
- [x] Trang 5 (định nghĩa + bảng chữ viết tắt CTSV/CVHT/SV/BCS/ĐHĐL/HĐKL): OCR SẠCH, không cần chép tay.
- [x] Trang 11 (Mục 8 "Rủi ro và biện pháp kiểm soát"): bảng bị OCR làm phẳng mất cột → đã chép tay `2022_muc8_rui_ro.md`.
- [ ] [CẦN XÁC NHẬN] Cột STT bản gốc in "1, 3, 3" (sai/nhảy số, lẽ ra 1,2,3). Đã giữ nguyên theo bản in.

---

# TỔNG KẾT — CHỜ DUYỆT (chưa đụng pipeline)
File nháp P2 đã tạo (tất cả có header `STATUS: DRAFT`):
Nhóm 1: 1835 Điều 7/20/23/24; 1018 Điều 6.
Nhóm 2: 331 Điều 8; 543 PL2; 1089 PL II.
Nhóm 3: 2022 Mục 8. (1800 là fix text, đề xuất qua ocr_fixes.json.)

**CHƯA làm (đúng yêu cầu — chờ bạn duyệt):** chưa chạy `chunk.py`, chưa sửa `manifest.json`, chưa gỡ cờ `ocr_noisy_table`, chưa đụng `ocr_fixes.json`.

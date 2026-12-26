# Dataset đã xử lý — Chatbot RAG tra cứu quy chế sinh viên EPU

Cập nhật: 2026-12-17 · **13 văn bản** còn hiệu lực · **531 chunk** (chunking v4 + bảng chép tay P2)
Nguồn: https://epu.edu.vn/page/van-ban-noi-bo — mục "Văn bản về sinh viên, người học" (QĐ 331 lấy từ media.epu.edu.vn)

## Thư mục
- `ocr_text/` — 13 file OCR theo trang (`===== PAGE N =====`).
- `manual_tables/` — bảng OCR hỏng được **chép tay từ ảnh scan** + `manifest.json` (cấu hình chunker). Gồm: 1018 Điều 6 (mức học bổng), 543 Phụ lục 1 (phiếu đánh giá rèn luyện), 2022 Mục 5–7 (lưu đồ, diễn giải, hồ sơ lưu trữ, phụ lục).
- `clean_text/` — văn bản sạch sau bước dọn; `char_start`/`char_end` của chunk trỏ vào các file này.
- `chunks.jsonl` — 531 chunk; `chunks_stats.json`, `chunks_preview.md`, `chunks_warnings.txt`. **Các file này được sinh ra, không track trong Git**: tạo lại bằng `uv run python scripts/chunk.py dataset_processed` (xem [docs/development.md](../docs/development.md), mục 3).
- `metadata.json/.csv` — metadata hiệu lực (có `effective_date`, `effective_date_note`).
- Script: `scripts/chunk.py` (chạy: `uv run python scripts/chunk.py dataset_processed`; cần tokenizer `BAAI/bge-m3`, tải lần đầu từ HuggingFace). Hàm làm sạch ở `scripts/text_cleanup.py`, test ở `tests/`.
- `manual_tables/ocr_fixes.json` — danh sách sửa lỗi dấu OCR đã duyệt tay; `ocr_cleanup_report.json` — thống kê đã sửa / dòng rác đã bỏ.

## Trường của mỗi chunk
`chunk_id` (duy nhất), `doc_id` (slug), `so_hieu` (số QĐ), `doc_title`, `nam`, `chu_de`, `doi_tuong`, `hieu_luc`, `effective_date`, `phan` (quyet_dinh / van_ban_kem_theo / phu_luc), `chuong`, `muc`, `article` (Điều/Mục/Phụ lục), `article_title`, `khoan`, `part_label`, `page` (+`page_start`/`page_end`, là số trang PDF, không phải số in trên trang), `citation` (`[Số QĐ - Điều/Khoản]`), `text` (có context header), `n_chars`, `char_start`, `char_end`, `ocr_corrected`, `ocr_noisy_table`.

## Quy tắc chunking
- Cắt theo Chương → Điều; chỉ tách theo Khoản khi Điều > 1600 ký tự. Không gộp chunk qua ranh giới Điều.
- Heading Điều phải đúng thứ tự số (chống heading giả do câu dẫn chiếu).
- Nhãn Chương OCR sai (H, HH, IH…) được suy ra theo thứ tự; chương/Điều in trùng số trong bản gốc được giữ nguyên (1018: Chương IV hai lần; 1089: Điều 14 hai lần).
- Bảng chép tay không bị cắt giữa dòng; bảng dài tách theo nhóm dòng, lặp header.

## Lưu ý còn tồn tại
- `ocr_noisy_table=true`: 543 Phụ lục 2 (hướng dẫn chấm), 331 Phụ lục 1–2, 1089 Phụ lục II — bảng OCR còn nhiễu, chưa chép tay.
- OCR có nhiễu ~1–5%; số/ngày viết tay (ngày ký, số QĐ trong phụ lục) không đáng tin → lấy từ metadata.
- `effective_date`: chỉ điền khi văn bản ghi rõ (1314, 1628, 2022); còn lại null kèm ghi chú.

## Thay đổi v3 (trước embedding)
- Sửa lỗi dấu OCR theo danh sách cụm từ đã duyệt (1.271 lần sửa); bỏ dòng rác con dấu/chữ ký; dòng chấm điền bị OCR thành rác -> `..........`.
- Ghép tên Điều bị xuống dòng; mỗi chunk (header + nội dung) <= 480 token bge-m3 (an toàn cho cả multilingual-e5 512), ưu tiên cắt ở đầu khoản/điểm.
- Trường mới: `ngay_ban_hanh`, `bi_sua_doi_boi`, `loai_noi_dung` (noi_dung / quyet_dinh / mo_dau / phu_luc / mau_bieu), `tim_kiem_mac_dinh`, `n_tokens`, `ocr_fixes`.
- 331 Điều 4, Phụ lục 1–2: `hieu_luc = bi_sua_doi`, `bi_sua_doi_boi = 543/QĐ-ĐHĐL`, header ghi rõ đã sửa đổi; `tim_kiem_mac_dinh = false`.
- Mẫu biểu và văn bản 1030 (viên chức) vẫn được index nhưng `tim_kiem_mac_dinh = false`.
- chunk_id không còn `-dupN`: đoạn trùng id gốc thêm `-tr<trang>`. Nhãn Phụ lục/Mẫu OCR sai (H, HH, 011…) được sửa theo thứ tự.

## Thay đổi v4 (sửa chất lượng chunk trước embedding)
- Thu hẹp quy tắc sửa dấu OCR để không đảo nghĩa pháp lý (bỏ "buộc thôi học"→"thôi học" quá rộng, "văn nghệ"↔"vấn nghề", "cố vấn"↔"cố vấn đề", "Giám hiệu"↔"hiệu trưởng", "KKHT"). Giữ nguyên số hiệu văn bản (vd. `01/2006/TTLT-BGD&ĐT-BNV-BTC`) và nhãn trường (`Số CCCD:`) khi gom dòng chấm.
- `Nơi nhận` chỉ bỏ tới ranh giới trang / mã biểu mẫu kế tiếp → không còn nuốt biểu mẫu (1314 MẪU 2/5/6, 2022 BM.05.CTSV.02).
- Gỡ ngắt dòng cứng do OCR rồi cắt theo ranh giới câu/mệnh đề (`. ; : ! ?`), không cắt giữa câu; `mo_dau` và các Điều thủ tục của Quyết định đều `tim_kiem_mac_dinh = false`.
- 1018 Điều 6: ghép bảng mức học bổng + phần "Trong đó" (công thức học phí) thành một chunk.
- Gắn cờ `ocr_noisy_table` cho bảng vỡ cần đối chiếu PDF: 1835 Điều 7/20/23/24, 331 Điều 8 (ngoài 331 Điều 4 / Phụ lục 1–2, 1089 Phụ lục II, 543 Phụ lục 2).
- Kiểm thử dữ liệu: `scripts/verify_dataset.py` (6 tiêu chí tiền-embedding) — tất cả PASS.

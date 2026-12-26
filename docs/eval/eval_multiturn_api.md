# Đánh giá đa lượt qua FastAPI `/api/chat` (SƠ BỘ)

> Đã chạy 3/10 lượt của 5 chuỗi trong `eval/multiturn_set.json` qua `POST /api/chat` (http://127.0.0.1:8000). Chạy tiếp bằng `--resume`.

- Thời điểm dựng báo cáo: 2026-12-20T10:19:36+00:00
- Model chính: `gemini:gemini-3.5-flash`; chuỗi provider cấu hình: gemini:gemini-3.5-flash, openai_compat:openrouter/free
- Model dự phòng cấu hình trong `.env`: `LLM_FALLBACK_PROVIDER=openai_compat` → `openai_compat:openrouter/free`; KHÔNG phải `gemini:gemini-3.6-flash` (`GEMINI_FALLBACK_MODEL` chỉ dùng khi `LLM_FALLBACK_PROVIDER=gemini`)
- Model thực sự sinh câu trả lời: gemini:gemini-3.5-flash

## 1. Chi tiết 5 chuỗi

| Chuỗi | Lượt 1 | Lượt 2 gốc | Lượt 2 sau rewrite | Rewrite | Lượt 1: kết quả | Lượt 2: kết quả |
|---|---|---|---|---|---|---|
| mt01 | Điều kiện và mức học bổng khuyến khích học tập loại Xuất sắc là gì? | Còn loại Khá thì sao? | Điều kiện và mức học bổng khuyến khích học tập loại Khá là gì? | đạt | `answered`; Hit@5 trúng; trích dẫn hợp lệ 1/1; gemini:gemini-3.5-flash | `answered`; Hit@5 trúng; trích dẫn hợp lệ 3/3; gemini:gemini-3.5-flash |
| mt02 | Sinh viên thuộc những đối tượng nào được miễn, giảm học phí? | Hồ sơ cần nộp những giấy tờ gì? | (chưa chạy) | — | — | — |
| mt03 | Kết quả rèn luyện hiện hành được xếp loại theo những mức điểm nào? | Quy định này áp dụng từ học kỳ nào và có còn dùng phiếu cũ năm 2024 không? | (chưa chạy) | — | — | — |
| mt04 | Sinh viên bị cảnh báo học tập trong trường hợp nào? | Quy định về trang phục khi đến trường như thế nào? | (chưa chạy) | — | — | — |
| mt05 | Kết quả rèn luyện được sử dụng vào những việc gì? | Trường có chỗ gửi xe máy qua đêm không và phí bao nhiêu? | (chưa chạy) | — | — | — |

### 1.1. Provider thực sự phục vụ từng bước

| Lượt | Bước rewrite do | Bước generate do | Nhóm lượt (dùng cho bảng độ trễ) | Log fallback của lượt |
|---|---|---|---|---|
| mt01#1 | `— (lượt 1, không viết lại)` | `gemini:gemini-3.5-flash` | Gemini (model chính) | không có |
| mt01#2 | `gemini:gemini-3.5-flash` | `gemini:gemini-3.5-flash` | Gemini (model chính) | không có |
| mt02#1 | `— (lượt 1, không viết lại)` | `gemini:gemini-3.5-flash` | Gemini (model chính) | không có |

Bước generate lấy từ `done.provider` của SSE. API không trả provider của bước rewrite, nên cột này suy từ log server của đúng lượt đó: trên đường API, rewrite gọi `generate()` còn trả lời gọi `stream()`, và `FallbackLLMClient` ghi hai câu log khác nhau khi chuyển dự phòng ở mỗi hàm.

## 2. Tổng hợp

- Rewrite lượt 2 đạt tiêu chí từ khóa (đủ từ khóa ngữ cảnh, không nhiễm chủ đề cũ): 1/1 (100%); lượt 2 có viết lại: 1/1 (100%)
- Hit@5 lượt trong phạm vi: 3/3 (100%)
- Lượt trong phạm vi bị từ chối nhầm: 0/3 (0%)
- Lượt ngoài phạm vi bị từ chối đúng: —
- Lượt do model dự phòng trả lời: không có

## 3. Độ trễ thật qua FastAPI

| Chỉ số | Nhóm provider | n | p50 | p95 |
|---|---|---|---|---|
| rewrite (lượt 2) | Gemini (model chính) | 1 | 12.96 s | 12.96 s |
| retrieve (mọi lượt) | mọi lượt (không gọi LLM) | 3 | 0.13 s | 0.17 s |
| TTFT lượt 1 | Gemini (model chính) | 2 | 13.54 s | 13.85 s |
| TTFT lượt 2 (sau rewrite) | Gemini (model chính) | 1 | 12.50 s | 12.50 s |
| rewrite + TTFT lượt 2 | Gemini (model chính) | 1 | 25.46 s | 25.46 s |
| wall lượt 1 | Gemini (model chính) | 2 | 15.06 s | 15.36 s |
| wall lượt 2 | Gemini (model chính) | 1 | 29.36 s | 29.36 s |

Số đo được tách theo provider để lượt do model dự phòng phục vụ không làm nhiễu độ trễ của `gemini:gemini-3.5-flash`. Hàng rewrite/TTFT nhóm theo provider của chính bước đó; hàng wall và rewrite + TTFT xếp vào nhóm "Gemini (model chính)" chỉ khi mọi bước có gọi LLM của lượt đều do model chính phục vụ.

TTFT đo từ lúc pipeline bắt đầu truy xuất tới mẩu text đầu tiên của LLM; rewrite chạy TRƯỚC đó, nên độ trễ tới chữ đầu tiên người dùng thấy ở lượt 2 ≈ rewrite + TTFT. TTFT chỉ tính lượt có gọi LLM trả lời.

## 4. Đối chứng không viết lại (chỉ truy xuất, không gọi LLM)

| Lượt | Câu gốc: Hit@5 | Câu gốc: dense max (qua Lớp 1?) | Câu độc lập lý tưởng: Hit@5 | Qua API (có rewrite): Hit@5 | Qua API: dense max |
|---|---|---|---|---|---|
| mt01#2 | có | 0.459 (**không**) | có | có | 0.672 |
| mt02#2 | có | 0.624 (có) | có | (chưa chạy) | — |
| mt03#2 | có | 0.555 (có) | có | (chưa chạy) | — |
| mt04#2 | có | 0.694 (có) | có | (chưa chạy) | — |

Câu gốc không viết lại: vừa trúng chunk kỳ vọng vừa qua Lớp 1 ở 3/4 (75%) lượt.

## 5. Nhánh fallback

- **Test giả lập trên API** (`tests/test_api_fallback.py`, chạy trong pytest, không tốn quota): TestClient + FallbackLLMClient với provider chính giả báo 429/timeout; SSE vẫn đủ `meta → delta → sources → done`, `provider` là provider dự phòng, không có sự kiện `error`.
- **Test gọi thật** model dự phòng (`--check-fallback`, 2026-12-19T08:55:15+00:00): **ĐẠT**; chuỗi cấu hình gemini:gemini-3.5-flash, openai_compat:openrouter/free; generate → `openai_compat:openrouter/free`, stream → `openai_compat:openrouter/free`

## Phụ lục: câu trả lời đầy đủ

### mt01#1: Điều kiện và mức học bổng khuyến khích học tập loại Xuất sắc là gì?

> Điều kiện và mức học bổng khuyến khích học tập loại Xuất sắc (áp dụng từ học kỳ 2 năm học 2025-2026) được quy định như sau:
> 
> **1. Điều kiện:**
> * **Trung bình chung (TBC) học tập (thang điểm 4):** Đạt từ 3,60 đến 4,00 (Xếp loại TBC: Xuất sắc) [1018/QĐ-ĐHĐL - Điều 6].
> * **Kết quả rèn luyện (KQRL):** Mức điểm đạt từ 90 đến 100 điểm (Xếp loại KQRL: Xuất sắc) [1018/QĐ-ĐHĐL - Điều 6].
> 
> **2. Mức học bổng:**
> * Mức tiền nhận học bổng: **Học phí học kỳ x 120%** [1018/QĐ-ĐHĐL - Điều 6].

### mt01#2: Còn loại Khá thì sao?

> Theo quy định tại Quy chế xét, cấp học bổng dành cho sinh viên (ban hành kèm theo Quyết định số 1018/QĐ-ĐHĐL, áp dụng từ học kỳ 2 năm học 2025-2026):
> 
> ### 1. Điều kiện được xét học bổng khuyến khích học tập (KKHT)
> Để được đưa vào diện xét học bổng KKHT, sinh viên phải đáp ứng các tiêu chuẩn chung sau:
> * Sinh viên hệ chính quy văn bằng thứ nhất [1018/QĐ-ĐHĐL - Điều 3].
> * Đạt điểm D trở lên của tất cả các học phần đã đăng ký trong học kỳ xét học bổng (bao gồm khối lượng theo chương trình chuẩn, học vượt, học lại, học cải thiện nếu có) [1018/QĐ-ĐHĐL - Điều 10].
> * Tổng số tín chỉ đăng ký trong học kỳ xét học bổng tối thiểu phải lớn hơn hoặc bằng tổng số tín chỉ theo chương trình đào tạo chuẩn (không bao gồm khối lượng đăng ký học vượt, học lại, học cải thiện, và học phần cấp chứng chỉ như Giáo dục thể chất, Giáo dục quốc phòng - An ninh...) [1018/QĐ-ĐHĐL - Điều 10].
> * Không thuộc trường hợp đăng ký học nhưng không học hoặc có học nhưng không thi [1018/QĐ-ĐHĐL - Điều 10].
> * Kết quả của học phần cấp chứng chỉ (nếu có trong học kỳ xét) phải xếp loại **Đạt** [1018/QĐ-ĐHĐL - Điều 10].
> 
> ### 2. Tiêu chuẩn điểm số cụ thể cho HBKKHT loại Khá
> Học bổng KKHT loại Khá áp dụng cho sinh viên đạt điểm Trung bình chung (TBC) học tập và Kết quả rèn luyện (KQRL) thuộc các trường hợp sau [1018/QĐ-ĐHĐL - Điều 6]:
> 
> * **Trường hợp 1:** TBC học tập đạt từ **3,60 – 4,00** (Xếp loại TBC: Xuất sắc) và KQRL đạt từ **65 - 79 điểm** (Xếp loại KQRL: Khá).
> * **Trường hợp 2:** TBC học tập đạt từ **3,20 – 3,59** (Xếp loại TBC: Giỏi) và KQRL đạt từ **65 - 79 điểm** (Xếp loại KQRL: Khá).
> * **Trường hợp 3:** TBC học tập đạt từ **2,50 – 3,19** (Xếp loại TBC: Khá) và KQRL đạt từ **90 - 100 điểm** (Xếp loại KQRL: Xuất sắc).
> * **Trường hợp 4:** TBC học tập đạt từ **2,50 – 3,19** (Xếp loại TBC: Khá) và KQRL đạt từ **80 - 89 điểm** (Xếp loại KQRL: Giỏi).
> * **Trường hợp 5:** TBC học tập đạt từ **2,50 – 3,19** (Xếp loại TBC: Khá) và KQRL đạt từ **65 - 79 điểm** (Xếp loại KQRL: Khá).
> 
> *Lưu ý:* Điểm TBC học tập được tính từ điểm thi, kiểm tra kết thúc môn học lần thứ nhất và không bao gồm điểm học phần cấp chứng chỉ [1018/QĐ-ĐHĐL - Điều 10].
> 
> ### 3. Mức học bổng khuyến khích học tập loại Khá
> * Mức tiền nhận học bổng loại Khá bằng đúng **Học phí học kỳ** [1018/QĐ-ĐHĐL - Điều 6].
> * **Công thức tính Học phí học kỳ:**
>   $$\text{Học phí học kỳ} = \sum_{i=1}^{n} (\text{TCHP}_i \times \text{MHP}_i)$$
>   *Trong đó:*
>   * $n$: Số học phần đăng ký trong học kỳ đó của sinh viên (không tính các học phần học lại, học cải thiện và các môn học cấp chứng chỉ) [1018/QĐ-ĐHĐL - Điều 6].
>   * $\text{TCHP}_i$: Số tín chỉ học phí của học phần thứ $i$ trong học kỳ đó [1018/QĐ-ĐHĐL - Điều 6].
>   * $\text{MHP}_i$: Đơn giá học phí một tín chỉ của học phần thứ $i$ trong học kỳ xét học bổng KKHT [1018/QĐ-ĐHĐL - Điều 6].

### mt02#1: Sinh viên thuộc những đối tượng nào được miễn, giảm học phí?

> Theo Quy định thực hiện chính sách miễn, giảm học phí, hỗ trợ chi phí học tập (ban hành kèm theo Quyết định số 1089/QĐ-ĐHĐL, áp dụng từ năm học 2026-2027), các đối tượng được miễn, giảm học phí bao gồm:
> 
> ### I. Đối tượng được miễn học phí
> 1. Sinh viên hệ cử tuyển theo quy định của Chính phủ về chế độ cử tuyển vào các cơ sở giáo dục đại học thuộc hệ thống giáo dục quốc dân [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9].
> 2. Sinh viên người dân tộc thiểu số có cha hoặc mẹ hoặc cả cha và mẹ hoặc ông, bà (trong trường hợp ở với ông, bà) thuộc hộ nghèo và hộ cận nghèo theo quy định của Thủ tướng Chính phủ [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9].
> 3. Sinh viên người dân tộc thiểu số rất ít người theo quy định của Chính phủ (thuộc 16 dân tộc có số dân dưới 10.000 người: Cống, Máng, Pu Péo, Sỉ La, Cờ Lao, Bố Y, La Ha, Ngái, Chứt, Ơ Đụ, Brâu, Rơ Măm, Lô Lô, Lự, Pà Thẻn, La Ha) ở vùng có điều kiện kinh tế - xã hội khó khăn hoặc đặc biệt khó khăn theo quy định hiện hành của cơ quan có thẩm quyền [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9].
> 4. Người học thuộc đối tượng của các chương trình, đề án được miễn học phí theo quy định của Chính phủ, Thủ tướng chính phủ [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9].
> 5. Người học các ngành, nghề chuyên môn đặc thù do Chính phủ, Thủ tướng chính phủ quy định [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9].
> 
> ---
> 
> ### II. Đối tượng được giảm học phí
> 
> **1. Đối tượng được giảm 70% học phí:**
> * Sinh viên là người dân tộc thiểu số (không phải là dân tộc thiểu số rất ít người) mà bản thân và cha hoặc mẹ có nơi thường trú tại thôn/bản đặc biệt khó khăn, xã khu vực III vùng dân tộc thiểu số và miền núi, xã đặc biệt khó khăn vùng bãi ngang, ven biển và hải đảo theo quy định của cơ quan có thẩm quyền [1089/QĐ-ĐHĐL - Điều 6].
> 
> **2. Đối tượng được giảm 50% học phí:**
> * Sinh viên có cha hoặc mẹ bị tai nạn lao động hoặc mắc bệnh nghề nghiệp được hưởng trợ cấp thường xuyên [1089/QĐ-ĐHĐL - Điều 6].

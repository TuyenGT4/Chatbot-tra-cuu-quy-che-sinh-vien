# Đánh giá đa lượt qua FastAPI `/api/chat` (ĐẦY ĐỦ)

> Đã chạy 10/10 lượt của 5 chuỗi trong `eval/multiturn_set.json` qua `POST /api/chat` (http://127.0.0.1:8010).

- Thời điểm dựng báo cáo: 2026-12-31T05:52:13+00:00
- Model chính: `openai_compat:google/gemini-3.5-flash-lite`; chuỗi provider cấu hình: openai_compat:google/gemini-3.5-flash-lite, openai_compat:deepseek/deepseek-v3.2, gemini:gemini-3.5-flash-lite
- Model dự phòng cấu hình trong `.env`: `LLM_PROVIDER_CHAIN` → `openai_compat:deepseek/deepseek-v3.2`, `gemini:gemini-3.5-flash-lite`
- Model thực sự sinh câu trả lời: openai_compat:google/gemini-3.5-flash-lite, — (Lớp 1, không gọi LLM)

## 1. Chi tiết 5 chuỗi

| Chuỗi | Lượt 1 | Lượt 2 gốc | Lượt 2 sau rewrite | Rewrite | Lượt 1: kết quả | Lượt 2: kết quả |
|---|---|---|---|---|---|---|
| mt01 | Điều kiện và mức học bổng khuyến khích học tập loại Xuất sắc là gì? | Còn loại Khá thì sao? | Điều kiện và mức học bổng khuyến khích học tập loại Khá là gì? | đạt | `answered`; Hit@5 trúng; trích dẫn hợp lệ 1/1; openai_compat:google/gemini-3.5-flash-lite | `answered`; Hit@5 trúng; trích dẫn hợp lệ 7/7; openai_compat:google/gemini-3.5-flash-lite |
| mt02 | Sinh viên thuộc những đối tượng nào được miễn, giảm học phí? | Hồ sơ cần nộp những giấy tờ gì? | Sinh viên thuộc đối tượng được miễn, giảm học phí cần nộp những giấy tờ gì trong hồ sơ? | đạt | `answered`; Hit@5 trúng; trích dẫn hợp lệ 2/2; openai_compat:google/gemini-3.5-flash-lite | `answered`; Hit@5 trúng; trích dẫn hợp lệ 1/1; openai_compat:google/gemini-3.5-flash-lite |
| mt03 | Kết quả rèn luyện hiện hành được xếp loại theo những mức điểm nào? | Quy định này áp dụng từ học kỳ nào và có còn dùng phiếu cũ năm 2024 không? | Quy định xếp loại kết quả rèn luyện áp dụng từ học kỳ nào và có còn dùng phiếu cũ năm 2024 không? | đạt | `answered`; Hit@5 trúng; trích dẫn hợp lệ 1/1; openai_compat:google/gemini-3.5-flash-lite | `refused_llm`; Hit@5 trúng; trích dẫn hợp lệ 0/0; openai_compat:google/gemini-3.5-flash-lite |
| mt04 | Sinh viên bị cảnh báo học tập trong trường hợp nào? | Quy định về trang phục khi đến trường như thế nào? | (giữ nguyên, `ok`) | đạt | `answered`; Hit@5 trúng; trích dẫn hợp lệ 1/1; openai_compat:google/gemini-3.5-flash-lite | `answered`; Hit@5 trúng; trích dẫn hợp lệ 4/4; openai_compat:google/gemini-3.5-flash-lite |
| mt05 | Kết quả rèn luyện được sử dụng vào những việc gì? | Trường có chỗ gửi xe máy qua đêm không và phí bao nhiêu? | (giữ nguyên, `ok`) | đạt | `answered`; Hit@5 trúng; trích dẫn hợp lệ 1/1; openai_compat:google/gemini-3.5-flash-lite | `refused_threshold`; Hit@5 —; trích dẫn hợp lệ 0/0; không gọi LLM |

### 1.1. Provider thực sự phục vụ từng bước

| Lượt | Bước rewrite do | Bước generate do | Nhóm lượt (dùng cho bảng độ trễ) | Log fallback của lượt |
|---|---|---|---|---|
| mt01#1 | `— (lượt 1, không viết lại)` | `openai_compat:google/gemini-3.5-flash-lite` | model chính | không có |
| mt01#2 | `openai_compat:google/gemini-3.5-flash-lite` | `openai_compat:google/gemini-3.5-flash-lite` | model chính | không có |
| mt02#1 | `— (lượt 1, không viết lại)` | `openai_compat:google/gemini-3.5-flash-lite` | model chính | không có |
| mt02#2 | `openai_compat:google/gemini-3.5-flash-lite` | `openai_compat:google/gemini-3.5-flash-lite` | model chính | không có |
| mt03#1 | `— (lượt 1, không viết lại)` | `openai_compat:google/gemini-3.5-flash-lite` | model chính | không có |
| mt03#2 | `openai_compat:google/gemini-3.5-flash-lite` | `openai_compat:google/gemini-3.5-flash-lite` | model chính | không có |
| mt04#1 | `— (lượt 1, không viết lại)` | `openai_compat:google/gemini-3.5-flash-lite` | model chính | không có |
| mt04#2 | `openai_compat:google/gemini-3.5-flash-lite` | `openai_compat:google/gemini-3.5-flash-lite` | model chính | không có |
| mt05#1 | `— (lượt 1, không viết lại)` | `openai_compat:google/gemini-3.5-flash-lite` | model chính | không có |
| mt05#2 | `openai_compat:google/gemini-3.5-flash-lite` | `— (Lớp 1, không gọi LLM)` | model chính | không có |

Bước generate lấy từ `chat_messages.provider`. DB không lưu provider của bước rewrite, nên cột này suy từ log server của đúng lượt đó: trên đường API, rewrite gọi `generate()` còn trả lời gọi `stream()`, và `FallbackLLMClient` ghi hai câu log khác nhau khi chuyển dự phòng ở mỗi hàm.

## 2. Tổng hợp

- Rewrite lượt 2 đạt tiêu chí từ khóa (đủ từ khóa ngữ cảnh, không nhiễm chủ đề cũ): 5/5 (100%); lượt 2 có viết lại: 3/5 (60%)
- Hit@5 lượt trong phạm vi: 9/9 (100%)
- Lượt trong phạm vi bị từ chối nhầm: 1/9 (11%)
- Lượt ngoài phạm vi bị từ chối đúng: 1/1 (100%)
- Lượt do model dự phòng trả lời: không có

## 3. Độ trễ thật qua FastAPI

| Chỉ số | Nhóm provider | n | p50 | p95 |
|---|---|---|---|---|
| rewrite (lượt 2) | model chính | 5 | 1.05 s | 1.15 s |
| retrieve (mọi lượt) | mọi lượt (không gọi LLM) | 10 | 0.16 s | 0.24 s |
| TTFT lượt 1 | model chính | 5 | 1.00 s | 1.18 s |
| TTFT lượt 2 (sau rewrite) | model chính | 4 | 0.95 s | 1.09 s |
| rewrite + TTFT lượt 2 | model chính | 4 | 2.06 s | 2.16 s |
| wall lượt 1 | model chính | 5 | 1.66 s | 2.23 s |
| wall lượt 2 | model chính | 5 | 3.93 s | 4.13 s |

Số đo được tách theo provider để lượt do model dự phòng phục vụ không làm nhiễu độ trễ của `openai_compat:google/gemini-3.5-flash-lite`. Hàng rewrite/TTFT nhóm theo provider của chính bước đó; hàng wall và rewrite + TTFT xếp vào nhóm "model chính" chỉ khi mọi bước có gọi LLM của lượt đều do model chính phục vụ.

TTFT đo từ lúc pipeline bắt đầu truy xuất tới mẩu text đầu tiên của LLM; rewrite chạy TRƯỚC đó, nên độ trễ tới chữ đầu tiên người dùng thấy ở lượt 2 ≈ rewrite + TTFT. TTFT chỉ tính lượt có gọi LLM trả lời.

## 4. Đối chứng không viết lại (chỉ truy xuất, không gọi LLM)

| Lượt | Câu gốc: Hit@5 | Câu gốc: dense max (qua Lớp 1?) | Câu độc lập lý tưởng: Hit@5 | Qua API (có rewrite): Hit@5 | Qua API: dense max |
|---|---|---|---|---|---|
| mt01#2 | có | 0.459 (**không**) | có | có | 0.672 |
| mt02#2 | có | 0.624 (có) | có | có | 0.782 |
| mt03#2 | có | 0.555 (có) | có | có | 0.635 |
| mt04#2 | có | 0.694 (có) | có | có | 0.694 |

Câu gốc không viết lại: vừa trúng chunk kỳ vọng vừa qua Lớp 1 ở 3/4 (75%) lượt.

## 5. Nhánh fallback

- **Test giả lập trên API** (`tests/test_api_fallback.py`, chạy trong pytest, không tốn quota): TestClient + FallbackLLMClient với provider chính giả báo 429/timeout; SSE vẫn đủ `meta → delta → sources → done`, `provider` là provider dự phòng, không có sự kiện `error`.
- **Test gọi thật** model dự phòng (`--check-fallback`, 2026-12-19T08:55:15+00:00): **ĐẠT**; chuỗi cấu hình gemini:gemini-3.5-flash, openai_compat:openrouter/free; generate → `openai_compat:openrouter/free`, stream → `openai_compat:openrouter/free`; **đo với chuỗi khác chuỗi đang cấu hình, không phản ánh dự phòng hiện tại**

## Phụ lục: câu trả lời đầy đủ

### mt01#1: Điều kiện và mức học bổng khuyến khích học tập loại Xuất sắc là gì?

> Điều kiện và mức học bổng khuyến khích học tập loại Xuất sắc như sau:
> 
> - **Điều kiện xét loại Xuất sắc:** 
>   - Điểm trung bình chung (TBC) học tập (thang điểm 4) từ 3,60 – 4,00 (xếp loại Xuất sắc) và kết quả rèn luyện (KQRL) đạt mức điểm từ 90 - 100 (xếp loại Xuất sắc) [1018/QĐ-ĐHĐL - Điều 6].
> - **Mức tiền nhận học bổng:** 
>   - Học phí học kỳ x 120% [1018/QĐ-ĐHĐL - Điều 6].

### mt01#2: Còn loại Khá thì sao?

> Các điều kiện và mức học bổng khuyến khích học tập loại Khá được quy định như sau:
> 
> **1. Tiêu chuẩn để được xét, cấp học bổng khuyến khích học tập:**
> * Sinh viên phải đạt điểm D trở lên của các học phần đã đăng ký học trong học kỳ xét học bổng, bao gồm khối lượng học tập theo chương trình đào tạo chuẩn và khối lượng đăng ký học vượt, học lại, học cải thiện (nếu có) [1018/QĐ-ĐHĐL - Điều 10, Khoản 1].
> * Tổng số tín chỉ sinh viên đăng ký trong học kỳ xét học bổng tối thiểu phải lớn hơn hoặc bằng tổng số tín chỉ theo chương trình đào tạo chuẩn (không bao gồm khối lượng đăng ký học vượt, học lại, học cải thiện, học phần cấp chứng chỉ như Giáo dục thể chất, Giáo dục quốc phòng - An ninh...) [1018/QĐ-ĐHĐL - Điều 10, Khoản 2].
> * Hoàn thành khối lượng học tập học kỳ (không đăng ký học nhưng không học, hoặc có học nhưng không thi) [1018/QĐ-ĐHĐL - Điều 10, Khoản 3].
> * Điểm trung bình chung (TBC) học tập của học kỳ xét học bổng khuyến khích học tập đạt từ 2.50 (thang điểm 4) trở lên (không bao gồm điểm học phần cấp chứng chỉ; được tính từ điểm thi, kiểm tra kết thúc môn học lần thứ nhất) [1018/QĐ-ĐHĐL - Điều 10, Khoản 4a].
> * Kết quả của học phần cấp chứng chỉ (Giáo dục thể chất, Giáo dục quốc phòng - An ninh...) nếu có trong học kỳ xét học bổng phải xếp loại đạt [1018/QĐ-ĐHĐL - Điều 10, Khoản 4b].
> * Kết quả rèn luyện (KQRL) của học kỳ xét học bổng đạt từ loại khá trở lên [1018/QĐ-ĐHĐL - Điều 10, Khoản 5].
> 
> **2. Phân loại và mức học bổng loại Khá:**
> Học bổng loại Khá được phân loại dựa trên điểm TBC học tập (thang điểm 4), kết quả rèn luyện (mức điểm và xếp loại) với mức tiền nhận học bổng là **Học phí học kỳ**, cụ thể các trường hợp:
> * TBC học tập từ 3,60 – 4,00 (Xuất sắc) và KQRL từ 65 - 79 điểm (Khá) [1018/QĐ-ĐHĐL - Điều 6].
> * TBC học tập từ 3,20 – 3,59 (Giỏi) và KQRL từ 65 - 79 điểm (Khá) [1018/QĐ-ĐHĐL - Điều 6].
> * TBC học tập từ 2,50 – 3,19 (Khá) và KQRL từ 90 - 100 điểm (Xuất sắc) [1018/QĐ-ĐHĐL - Điều 6].
> * TBC học tập từ 2,50 – 3,19 (Khá) và KQRL từ 80 - 89 điểm (Giỏi) [1018/QĐ-ĐHĐL - Điều 6].
> * TBC học tập từ 2,50 – 3,19 (Khá) và KQRL từ 65 - 79 điểm (Khá) [1018/QĐ-ĐHĐL - Điều 6], [1018/QĐ-ĐHĐL - Điều 6].
> 
> *(Học phí học kỳ được tính bằng tổng tích số tín chỉ học phí và đơn giá học phí một tín chỉ của các học phần đăng ký trong học kỳ, không tính các học phần học lại, học cải thiện và các môn học cấp chứng chỉ) [1018/QĐ-ĐHĐL - Điều 6].*

### mt02#1: Sinh viên thuộc những đối tượng nào được miễn, giảm học phí?

> Theo quy định áp dụng từ năm học 2026-2027, các đối tượng được miễn học phí bao gồm:
> 
> * Sinh viên hệ cử tuyển theo quy định của Chính phủ về chế độ cử tuyển vào các cơ sở giáo dục đại học thuộc hệ thống giáo dục quốc dân [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9].
> * Sinh viên người dân tộc thiểu số có cha hoặc mẹ hoặc cả cha và mẹ hoặc ông, bà (trong trường hợp ở với ông, bà) thuộc hộ nghèo và hộ cận nghèo theo quy định của Thủ tướng Chính phủ [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9].
> * Sinh viên người dân tộc thiểu số rất ít người (thuộc các dân tộc có số dân dưới 10.000 người: Cống, Máng, Pu Péo, Sỉ La, Cờ Lao, Bố Y, La Ha, Ngái, Chứt, Ơ Đụ, Brâu, Rơ Măm, Lô Lô, Lự, Pà Thẻn, La H2) ở vùng có điều kiện kinh tế - xã hội khó khăn hoặc đặc biệt khó khăn theo quy định hiện hành của cơ quan có thẩm quyền [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9].
> * Người học thuộc đối tượng của các chương trình, đề án được miễn học phí theo quy định của Chính phủ, Thủ tướng chính phủ [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9].
> * Người học các ngành, nghề chuyên môn đặc thù do Chính phủ, Thủ tướng chính phủ quy định [1089/QĐ-ĐHĐL - Điều 5, Khoản 5-9].
> 
> Các đối tượng được giảm học phí bao gồm:
> 
> * **Đối tượng được giảm 70% học phí:** Sinh viên là người dân tộc thiểu số (không phải là dân tộc thiểu số rất ít người) mà bản thân và cha hoặc mẹ có nơi thường trú tại thôn/bản đặc biệt khó khăn, xã khu vực III vùng dân tộc thiểu số và miền núi, xã đặc biệt khó khăn vùng bãi ngang, ven biển và hải đảo theo quy định của cơ quan có thẩm quyền [1089/QĐ-ĐHĐL - Điều 6].
> * **Đối tượng được giảm 50% học phí:** Sinh viên có cha hoặc mẹ bị tai nạn lao động hoặc mắc bệnh nghề nghiệp được hưởng trợ cấp thường xuyên [1089/QĐ-ĐHĐL - Điều 6].

### mt02#2: Hồ sơ cần nộp những giấy tờ gì?

> Hồ sơ cần nộp đối với từng đối tượng sinh viên được miễn, giảm học phí bao gồm (các bản sao yêu cầu có công chứng không quá 06 tháng tính đến ngày nộp hồ sơ):
> 
> *   **Các đối tượng là người có công hoặc thân nhân người có công với cách mạng:**
>     1. Đơn đề nghị miễn, giảm học phí (mẫu 1, Phụ lục III).
>     2. Bản sao chứng thực Giấy xác nhận của cơ quan quản lý đối với người có công.
>     3. Bản sao chứng thực Giấy khai sinh hoặc Giấy xác nhận thân nhân (nếu là thân nhân của người có công với cách mạng) của cấp có thẩm quyền. [1089/QĐ-ĐHĐL - Phụ lục II]
> *   **Sinh viên bị khuyết tật:**
>     1. Đơn đề nghị miễn, giảm học phí (mẫu 1, Phụ lục III).
>     2. Giấy xác nhận khuyết tật. [1089/QĐ-ĐHĐL - Phụ lục II]
> *   **Người từ 16 đến 22 tuổi đang học giáo dục đại học văn bằng thứ nhất thuộc đối tượng hưởng trợ cấp xã hội hàng tháng:**
>     1. Đơn đề nghị miễn, giảm học phí (mẫu 1, Phụ lục III).
>     2. Quyết định về việc hưởng trợ cấp xã hội hoặc Giấy xác nhận mồ côi cả cha lẫn mẹ hoặc chứng tử của cả cha và mẹ do UBND xã, phường, đặc khu trực thuộc cấp tỉnh xác nhận.
>     3. Bản sao chứng thực Giấy khai sinh. [1089/QĐ-ĐHĐL - Phụ lục II]
> *   **Sinh viên người dân tộc thiểu số có cha hoặc mẹ hoặc cả cha và mẹ hoặc ông, bà (trong trường hợp ở với ông, bà) thuộc hộ nghèo và hộ cận nghèo:**
>     1. Đơn đề nghị miễn, giảm học phí (mẫu 1, Phụ lục III).
>     2. Giấy xác nhận hộ nghèo hoặc hộ cận nghèo do UBND xã cấp, phường, đặc khu trực thuộc cấp tỉnh xác nhận. [1089/QĐ-ĐHĐL - Phụ lục II]
> *   **Sinh viên là dân tộc thiểu số rất ít người ở vùng có điều kiện kinh tế - xã hội khó khăn hoặc đặc biệt khó khăn:**
>     1. Đơn đề nghị miễn, giảm học phí (mẫu 1, Phụ lục III).
>     2. Giấy xác nhận sinh viên có hộ khẩu thường trú ở vùng có điều kiện kinh tế - xã hội khó khăn hoặc đặc biệt khó khăn do UBND xã, phường, đặc khu trực thuộc cấp tỉnh cấp.
>     3. Bản sao chứng thực Giấy khai sinh. [1089/QĐ-ĐHĐL - Phụ lục II]
> *   **Sinh viên là người dân tộc thiểu số (không phải là dân tộc thiểu số rất ít người) mà bản thân và cha hoặc mẹ có nơi thường trú tại thôn/bản đặc biệt khó khăn, xã khu vực III vùng dân tộc thiểu số và miền núi, xã đặc biệt khó khăn vùng bãi ngang, ven biển và hải đảo:**
>     1. Đơn đề nghị miễn, giảm học phí (mẫu 1, Phụ lục III).
>     2. Giấy xác nhận sinh viên có hộ khẩu thường trú ở vùng có điều kiện kinh tế - xã hội khó khăn hoặc đặc biệt khó khăn do UBND xã cấp.
>     3. Bản sao chứng thực Giấy khai sinh. [1089/QĐ-ĐHĐL - Phụ lục II]
> *   **Sinh viên là con cán bộ, công chức, viên chức, công nhân mà cha hoặc mẹ bị tai nạn lao động hoặc mắc bệnh nghề nghiệp được hưởng trợ cấp thường xuyên:**
>     1. Đơn đề nghị miễn, giảm học phí (mẫu 1, Phụ lục III).
>     2. Quyết định hưởng trợ cấp hàng tháng của cha hoặc mẹ bị tai nạn lao động hoặc mắc bệnh nghề nghiệp do cơ quan bảo hiểm xã hội cấp.
>     3. Bản sao chứng thực Giấy khai sinh. [1089/QĐ-ĐHĐL - Phụ lục II]

### mt03#1: Kết quả rèn luyện hiện hành được xếp loại theo những mức điểm nào?

> Kết quả rèn luyện hiện hành được phân thành các loại và xếp theo các mức điểm sau:
> 
> * Loại Xuất sắc: Từ 90 đến 100 điểm [331/QĐ-ĐHĐL - Điều 6]
> * Loại Tốt: Từ 80 đến 89 điểm [331/QĐ-ĐHĐL - Điều 6]
> * Loại Khá: Từ 65 đến 79 điểm [331/QĐ-ĐHĐL - Điều 6]
> * Loại Trung bình: Từ 50 đến 64 điểm [331/QĐ-ĐHĐL - Điều 6]
> * Loại Yếu: Từ 35 đến 49 điểm [331/QĐ-ĐHĐL - Điều 6]
> * Loại Kém: Dưới 35 điểm [331/QĐ-ĐHĐL - Điều 6]

### mt03#2: Quy định này áp dụng từ học kỳ nào và có còn dùng phiếu cũ năm 2024 không?

> Tôi không tìm thấy thông tin này trong các văn bản quy chế hiện có.

### mt04#1: Sinh viên bị cảnh báo học tập trong trường hợp nào?

> Căn cứ theo quy chế, sinh viên bị xét cảnh báo học tập dựa vào điểm trung bình học kỳ ở các trường hợp sau:
> 
> - Sinh viên có điểm trung bình học kỳ dưới 0,80 ở học kỳ đầu tiên của khóa học [1835/QĐ-ĐHĐL - Điều 24, Khoản 1].
> - Đối với các học kỳ tiếp theo, sinh viên có điểm trung bình học kỳ dưới 1,00 [1835/QĐ-ĐHĐL - Điều 24, Khoản 1].

### mt04#2: Quy định về trang phục khi đến trường như thế nào?

> Quy định về trang phục khi đến trường và tham gia học tập, hoạt động được quy định như sau:
> 
> * **Trang phục thường ngày / Khi tham gia học tập theo lịch học thường kỳ, sinh hoạt hoặc thực hiện thủ tục hành chính:**
>   * Trang phục phải gọn gàng, lịch sự, kín đáo, nghiêm túc, phù hợp với thuần phong mỹ tục, môi trường giáo dục, bảo đảm tính thẩm mỹ, phù hợp với giới tính, lứa tuổi và bản sắc văn hóa dân tộc [1800/QĐ-ĐHĐL - Điều 5], [423/QĐ-ĐHĐL - Điều 4, Điều 5].
>   * Tiêu chuẩn đối với áo: Áo có ống tay, không được quá mỏng [423/QĐ-ĐHĐL - Điều 5].
>   * Tiêu chuẩn đối với quần: Quần dài hoặc chân váy có chiều dài tối thiểu tới đầu gối (đối với nữ) [423/QĐ-ĐHĐL - Điều 5].
>   * Tiêu chuẩn đối với giày/dép: Giày hoặc dép quai hậu [423/QĐ-ĐHĐL - Điều 5].
>   * Người học ở ký túc xá ăn mặc gọn gàng, lịch sự khi ra, vào Trường hoặc đi lại trong khuôn viên Trường [1800/QĐ-ĐHĐL - Điều 5].
>   * Khuyến khích người học mặc đồng phục của Trường, áo đồng phục của lớp, Khoa, các Câu lạc bộ trong Trường hoặc của Đoàn Thanh niên [1800/QĐ-ĐHĐL - Điều 5].
> 
> * **Các loại trang phục KHÔNG ĐƯỢC MẶC:**
>   * Trang phục bẩn, luộm thuộm, quá mỏng, phản cảm không phù hợp với môi trường giáo dục [423/QĐ-ĐHĐL - Điều 5].
>   * Quần, váy ngắn trên đầu gối, quần cạp trễ, quần jean rách [423/QĐ-ĐHĐL - Điều 5].
>   * Áo trễ cổ, áo sát nách, áo ngắn trên thắt lưng quần [423/QĐ-ĐHĐL - Điều 5].
>   * Dép không có quai hậu [423/QĐ-ĐHĐL - Điều 5].
>   * Trang phục trái với quy định riêng của từng hoạt động cụ thể [423/QĐ-ĐHĐL - Điều 5].
> 
> * **Trang phục theo sự kiện và ngày trong tuần:**
>   * Khi tham gia các sự kiện, hoạt động ngoại khóa, các hoạt động khác của Nhà trường và các ngày trong tuần (thứ Hai, thứ Tư, thứ Sáu hàng tuần), người học mặc đồng phục theo quy định của Nhà trường, của Đoàn Thanh niên [1800/QĐ-ĐHĐL - Điều 5].
>   * Đồng phục phải đảm bảo đúng thiết kế, màu sắc, kiểu dáng đã được ban hành, không tự ý sửa đổi (may bó, rút ngăn, thêm họa tiết,...), sạch sẽ và gọn gàng [423/QĐ-ĐHĐL - Điều 4].
> 
> * **Trang phục trong giờ học đặc thù:**
>   * Trong giờ học các môn Giáo dục quốc phòng, Giáo dục thể chất, thực hành, thí nghiệm, người học sử dụng trang phục theo quy định về đồng phục thể dục, đồng phục Quốc phòng — An ninh, thực hành của Nhà trường [1800/QĐ-ĐHĐL - Điều 5].
> 
> * **Trang phục ngày Lễ:**
>   * Mặc áo sơ mi trắng, cổ đức (khuyến khích mặc áo vest bên ngoài nếu trời lạnh), quần âu sẫm màu (màu đen hoặc xanh đen), giày hoặc dép quai hậu. Nữ khuyến khích mặc áo dài trắng [1800/QĐ-ĐHĐL - Điều 5].

### mt05#1: Kết quả rèn luyện được sử dụng vào những việc gì?

> Kết quả rèn luyện của sinh viên được sử dụng trong những việc sau:
> 
> * Xét duyệt học bổng, xét khen thưởng, kỷ luật, ngừng học, thôi học, xét lưu trú ký túc xá và các ưu tiên khác theo quy định của Trường [331/QĐ-ĐHĐL - Điều 10].
> * Lưu trong hồ sơ quản lý sinh viên của Trường, làm căn cứ để xét điều kiện làm khóa luận tốt nghiệp, xét tốt nghiệp, và được ghi vào phụ lục văn bằng khi tốt nghiệp ra trường [331/QĐ-ĐHĐL - Điều 10].

### mt05#2: Trường có chỗ gửi xe máy qua đêm không và phí bao nhiêu?

> Tôi không tìm thấy thông tin này trong các văn bản quy chế hiện có.

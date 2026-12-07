# So sánh retrieval (42 câu có trong tài liệu, câu hỏi gốc + câu viết lại đã lưu)

Embedding: mistral-embed

| Chế độ | hit@1 | hit@5 | hit@10 | MRR@10 | giây/câu |
|---|---|---|---|---|---|
| vector | 27/42 | 42/42 | 42/42 | 0.804 | 0.63 |
| hybrid | 23/42 | 39/42 | 41/42 | 0.695 | 0.75 |

## Câu có thứ hạng thay đổi (hạng của trang nguồn đúng đầu tiên, - = ngoài top 10)

| # | câu hỏi | vector | hybrid |
|---|---|---|---|
| 8 | Visa 485 giới hạn độ tuổi là bao nhiêu? | 1 | 4 |
| 9 | What are the eligibility requirements for the Temporary Graduate visa 485? | 1 | 8 |
| 13 | Muốn xin visa 189 thì tiếng Anh phải ở mức nào? | 4 | 1 |
| 18 | Is the Medical Treatment visa 602 free? | 3 | 1 |
| 19 | Are New Zealand citizens automatically granted a Special Category visa 444? | 1 | 2 |
| 20 | Visa 400 dùng để làm gì? | 1 | 2 |
| 23 | Working holiday maker đóng thuế bao nhiêu phần trăm? | 2 | 4 |
| 25 | Mới sang Úc giữa năm thì ngưỡng miễn thuế tính thế nào? | 2 | 3 |
| 27 | Rời Úc rồi thì rút tiền super như thế nào? | 2 | 1 |
| 29 | Can I submit my DASP application before leaving Australia? | 2 | 4 |
| 31 | Hạn chót nộp tờ khai thuế cá nhân là ngày nào? | 1 | - |
| 33 | Người không cư trú thuế có phải đóng Medicare levy không? | 1 | 3 |
| 34 | Đăng ký tax file number có mất phí không? | 3 | 1 |
| 35 | When can I access my super early on compassionate grounds? | 1 | 6 |
| 36 | Người nước ngoài bán nhà ở Úc có bị giữ lại tiền thuế không? | 2 | 3 |
| 37 | Lương tối thiểu ở Úc hiện nay là bao nhiêu? | 2 | 3 |
| 39 | Nhân viên casual có được nghỉ phép năm có lương không? | 1 | 3 |
| 41 | Do visa holders have the same workplace rights as Australian workers? | 3 | 4 |
| 42 | Du học sinh bị trả lương thấp thì liên hệ ai? | 2 | 4 |

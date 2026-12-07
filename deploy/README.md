# Deploy miễn phí: Hugging Face Spaces (API) + Vercel (giao diện)

Hai dịch vụ dưới đây đều có gói miễn phí và **không cần thẻ**:

```
Trình duyệt ──▶ Vercel: web/ (Next.js, trang tĩnh)
     │
     └──fetch──▶ Hugging Face Space (Docker, CPU 2 vCPU / 16 GB):
                 FastAPI + bge-m3 + FAISS + BM25 ──▶ Gemini / Groq / Mistral / OpenRouter
```

| Phần | Nơi chạy | Ghi chú |
|---|---|---|
| API ([src/api/main.py](../src/api/main.py)) | Hugging Face Space, gói **CPU basic** miễn phí | Hugging Face tự build image từ [Dockerfile](../Dockerfile), nên máy bạn không cần Docker. Space **tự ngủ sau 48 giờ** không có ai dùng; lần gọi đầu sau khi ngủ phải chờ khoảng 1–2 phút. |
| Giao diện ([web/](../web)) | Vercel, gói **Hobby** miễn phí | Trình duyệt gọi thẳng API. Giao diện tự chờ khi Space đang thức dậy, có hiện thông báo "Server miễn phí đang khởi động…". |

Bản trên Hugging Face **không dùng reranker** và chạy chế độ `hybrid`, có MRR@10 là 0,848 so với 0,880 khi có rerank. Lý do là trên 2 vCPU, reranker làm mỗi câu chậm thêm vài chục giây. Muốn bật thì thêm `--with-reranker` khi chạy script ở bước 2.

## Bước 1: Tài khoản và token Hugging Face

1. Đăng ký tại https://huggingface.co/join. Không cần thẻ.
2. Vào **Settings › Access Tokens › Create new token**, chọn loại **Write**, đặt tên ví dụ `deploy`, rồi bấm **Create** và copy token.
3. Đăng nhập bằng terminal trên máy (trong thư mục dự án):
   ```powershell
   .venv\Scripts\activate
   hf auth login
   ```
   Dán token khi được hỏi. Câu hỏi "Add token as git credential?" thì trả lời `n`. Token chỉ được lưu trên máy bạn; đừng gửi nó qua chat.

## Bước 2: Đẩy API lên Space

Thay `<hf-user>` bằng tên tài khoản Hugging Face của bạn:

```powershell
python -X utf8 -m deploy.hf_space --space <hf-user>/au-visa-tax-rag
```

Script [hf_space.py](hf_space.py):
- Tạo Space loại Docker, chế độ public. Trình duyệt chỉ gọi được Space public.
- Upload khoảng 36 MB, gồm `Dockerfile`, `src/`, `requirements-api.txt` và chỉ mục `data/index/`.
- **Không** upload `.env` hay bất kỳ key nào.

Muốn xem trước những file sẽ được đẩy lên thì thêm `--dry-run`.

## Bước 3: Thêm key LLM vào Space

1. Mở `https://huggingface.co/spaces/<hf-user>/au-visa-tax-rag` › **Settings** › **Variables and secrets** › **New secret**.
2. Thêm từng key, phần Value chép từ file `.env`:
   - `GEMINI_API_KEY`
   - `GROQ_API_KEY`
   - `MISTRAL_API_KEY`
   - `OPENROUTER_API_KEY`

   Phải chọn loại **Secret**, không chọn **Variable**, vì secret không ai xem được.
3. Space tự khởi động lại. Lần build đầu mất khoảng 10–15 phút, vì phải cài torch và tải bge-m3. Theo dõi ở tab **Logs**, chờ đến khi trạng thái là **Running**.
4. Kiểm tra API: mở `https://<hf-user>-au-visa-tax-rag.hf.space/health`. Nếu `llm_chain` không rỗng là xong.

## Bước 4: Deploy giao diện lên Vercel

1. Đăng ký tại https://vercel.com/signup bằng **Continue with GitHub**, chọn gói **Hobby**. Không cần thẻ.
2. Bấm **Add New… › Project** › **Import** repo `au-visa-tax-rag`.
3. Cấu hình project:
   - **Root Directory**: bấm *Edit* rồi chọn `web`. Bắt buộc, vì code Next.js nằm trong thư mục này.
   - **Framework Preset**: Next.js. Vercel tự nhận ra.
   - **Environment Variables**: `NEXT_PUBLIC_API_URL` = `https://<hf-user>-au-visa-tax-rag.hf.space`. Không có dấu `/` ở cuối.
4. Bấm **Deploy**. Sau khoảng 1 phút, bạn có link dạng `https://au-visa-tax-rag.vercel.app`.

API đã cho phép mọi domain `*.vercel.app` gọi tới (biến `CORS_ORIGIN_REGEX` có sẵn trong image), nên không cần cấu hình gì thêm. Nếu sau này dùng tên miền riêng, vào Space › Settings › **New variable** và đặt `CORS_ORIGINS` = `https://ten-mien-cua-ban.com`.

## Cập nhật về sau

| Thay đổi | Làm |
|---|---|
| Code giao diện (`web/`) | Push lên `main`. Vercel tự build và deploy lại. |
| Code API, chỉ mục mới | Chạy lại lệnh ở bước 2. Space tự build lại. |
| Đổi key LLM | Sửa secret trong Space › Settings. Space tự khởi động lại. |
| Đổi URL API | Sửa `NEXT_PUBLIC_API_URL` trên Vercel, rồi vào **Deployments › Redeploy**. Biến này được gắn vào lúc build, nên phải build lại mới có hiệu lực. |

## Giới hạn của gói miễn phí

- **Space ngủ sau 48 giờ không dùng.** Giao diện tự chờ tối đa 5 phút, đồng thời hiện thông báo. Trước khi demo, bạn mở link một lần cho Space thức dậy.
- **Chạy trên CPU**, nên mỗi câu mất khoảng 5–20 giây, phần lớn là thời gian chờ LLM.
- **Giới hạn số câu hỏi:** API cho tối đa 300 câu/ngày và 10 câu/phút. Đổi bằng biến `MAX_ASKS_PER_DAY` và `MAX_ASKS_PER_MINUTE` trong Space.
- **Gói Vercel Hobby chỉ dùng cho mục đích phi thương mại.** Dự án cá nhân, portfolio thì phù hợp.

## Phương án AWS (không dùng)

Phần [AWS.md](AWS.md), cùng [bootstrap.yml](bootstrap.yml), [service.yml](service.yml) và workflow [deploy-aws.yml](../.github/workflows/deploy-aws.yml), là phương án ECS Express Mode đã viết ở lần thử đầu của Giai đoạn 7. Phương án này bị bỏ vì tốn khoảng $85/tháng nếu chạy 24/7 và cần tài khoản trả phí. Các file vẫn được giữ lại để tham khảo, và chưa từng chạy thật.

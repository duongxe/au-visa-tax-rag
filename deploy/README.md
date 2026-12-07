# Deploy miễn phí lên Vercel (API + giao diện)

Toàn bộ chạy trên gói **Hobby** miễn phí của Vercel, **không cần thẻ**. Cùng một repo GitHub được import thành **2 project**:

```
Trình duyệt ──▶ project "web":  web/ (Next.js, trang tĩnh)
     │
     └─fetch──▶ project "api":  api/index.py (FastAPI, 1 hàm Python serverless)
                  ├─ FAISS (data/index_mistral) trên 5.564 đoạn tài liệu
                  ├─ Mistral embedding API (vector câu hỏi, 1 lần gọi/câu)
                  └─ chuỗi LLM: Gemini / Groq / Mistral / OpenRouter
```

**Vì sao không còn bge-m3 trên cloud?** bge-m3 cần torch và khoảng 3 GB RAM. Các nền tảng miễn phí không cần thẻ thì không có chừng đó RAM, còn Hugging Face bắt mua gói PRO mới chạy được Docker Space hoặc gọi model qua API. Vì vậy bản cloud dùng **Mistral embedding** (`mistral-embed`) với một index riêng ở `data/index_mistral/`. API chỉ cần khoảng 165 MB RAM và khởi động trong 2 giây. Trên máy bạn vẫn dùng bge-m3 như cũ (`EMBEDDING_BACKEND=local`).

Kết quả trên 42 câu đánh giá ([so sánh đầy đủ](../eval/runs/retrieval_compare_mistral.md)):

| Embedding | Chế độ | hit@1 | hit@5 | MRR@10 |
|---|---|---|---|---|
| bge-m3 (trên máy) | hybrid + rerank | 33/42 | 41/42 | 0,880 |
| **mistral-embed (cloud)** | **vector** | 27/42 | **42/42** | 0,804 |

Bản cloud xếp hạng nguồn đúng lên đầu ít hơn, nhưng vẫn luôn có nguồn đúng trong 5 đoạn đưa cho AI. Gemini embedding cũng đã được thử, nhưng gói miễn phí chỉ cho 1.000 đoạn văn/ngày, không đủ để index 5.564 đoạn.

Khi chạy trên Vercel (biến `VERCEL=1` do Vercel tự đặt), API tự dùng các mặc định sau, không cần khai báo thêm:
- Mistral embedding, chế độ `vector`.
- Không dùng reranker.
- Giới hạn 300 câu/ngày và 10 câu/phút.
- Cho phép mọi trang `https://*.vercel.app` gọi tới (CORS).

## Bước 1: Tài khoản Vercel

Vào https://vercel.com/signup, chọn **Continue with GitHub**, rồi chọn gói **Hobby**. Không cần thẻ.

## Bước 2: Project API

1. Trên Vercel, chọn **Add New… › Project**, rồi **Import** repo `au-visa-tax-rag`.
2. Ô **Project Name** điền `au-visa-tax-rag-api`.
3. **Framework Preset** chọn **Other**.
4. **Root Directory** để `./` (gốc repo). Vercel tự đọc [vercel.json](../vercel.json) và [requirements.txt](../requirements.txt).
5. Mở mục **Environment Variables**, thêm các key LLM. Phần Value chép từ file `.env` trên máy bạn:

   | Key | Bắt buộc? |
   |---|---|
   | `MISTRAL_API_KEY` | **Có**: cần cho embedding câu hỏi |
   | `GEMINI_API_KEY` | nên có (model trả lời chính) |
   | `GROQ_API_KEY` | nên có (dự phòng) |
   | `OPENROUTER_API_KEY` | nên có |

6. Bấm **Deploy** và đợi khoảng 1–2 phút. Khi xong, Vercel cho link dạng `https://au-visa-tax-rag-api.vercel.app`.
7. Mở `https://au-visa-tax-rag-api.vercel.app/health` để kiểm tra:
   - `"embedding_model": "mistral-embed"`
   - `llm_chain` không rỗng

   Nếu đúng như vậy là API đã chạy. Ngoài ra, `/docs` là trang thử API.

## Bước 3: Project giao diện

1. Lại chọn **Add New… › Project**, rồi **Import** cùng repo `au-visa-tax-rag` một lần nữa.
2. Ô **Project Name** điền `au-visa-tax-rag`. Tên này sẽ thành link demo.
3. **Root Directory**: bấm **Edit**, rồi chọn thư mục `web`. **Framework Preset** sẽ tự nhận Next.js.
4. **Environment Variables**: thêm `NEXT_PUBLIC_API_URL` = `https://au-visa-tax-rag-api.vercel.app`. Lấy đúng link API ở bước 2, không có dấu `/` ở cuối.
5. Bấm **Deploy**. Link demo sẽ có dạng `https://au-visa-tax-rag.vercel.app`.

## Cập nhật về sau

| Thay đổi | Làm |
|---|---|
| Bất kỳ code nào | `git push` lên `main`. **Cả 2 project tự deploy lại.** |
| Chỉ mục mới (sau khi tải lại tài liệu) | Build lại index bge-m3 trên máy, rồi chạy `EMBEDDING_BACKEND=mistral python -m src.retrieval.build_index --skip-chunk --force` (khoảng 6 phút), commit thư mục `data/index_mistral/`, rồi push. |
| Đổi key LLM | Vercel › project api › **Settings › Environment Variables**, rồi vào **Deployments › Redeploy**. |
| Đổi link API | Sửa `NEXT_PUBLIC_API_URL` ở project web, rồi **Redeploy**. Biến này được gắn vào lúc build. |

## Giới hạn của gói miễn phí

- **Khởi động lạnh:** khi lâu không có ai dùng, request đầu tiên mất thêm khoảng 2 giây để nạp index (khoảng 35 MB). Không phải chờ 1–2 phút như Space hay Render.
- **Mỗi câu hỏi gọi Mistral embedding một lần.** Nếu Mistral lỗi hoặc hết lượt, API vẫn trả lời bằng tìm kiếm từ khoá BM25 (kém hơn), không báo lỗi.
- **Mỗi request tối đa 120 giây** (`maxDuration` trong `vercel.json`).
- Gói Hobby chỉ dùng cho mục đích **phi thương mại**. Dự án cá nhân hay portfolio đều phù hợp.

## Phương án khác (không dùng)

- **Hugging Face Docker Space** ([hf_space.py](hf_space.py)): chạy được bge-m3 và reranker trên 16 GB RAM, nhưng từ năm 2026 cần gói PRO ($9/tháng).
- **AWS ECS Express Mode** ([AWS.md](AWS.md)): khoảng $85/tháng nếu chạy 24/7. Chưa từng chạy thật.

# Deploy miễn phí lên Vercel (API + giao diện trong một project)

Toàn bộ chạy trên gói **Hobby** miễn phí của Vercel, **không cần thẻ**. Repo được deploy thành **một project** nhờ tính năng [Vercel Services](https://vercel.com/docs/services) (beta). [vercel.json](../vercel.json) khai báo 2 service và cách chia đường dẫn giữa chúng:

```
Trình duyệt ──▶ https://<project>.vercel.app
                 ├─ /api/*  ──▶ service "api": api/index.py (FastAPI, hàm Python serverless)
                 │               ├─ FAISS (data/index_mistral) trên 5.564 đoạn tài liệu
                 │               ├─ Mistral embedding API (vector câu hỏi, 1 lần gọi/câu)
                 │               └─ chuỗi LLM: Gemini / Groq / Mistral / OpenRouter
                 └─ /*      ──▶ service "web": web/ (Next.js)
```

Giao diện và API nằm chung một domain. Giao diện gọi `/api/ask`, nên không cần đặt URL API hay cấu hình CORS.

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

## Bước 1: Tài khoản Vercel

Vào https://vercel.com/signup, chọn **Continue with GitHub**, rồi chọn gói **Hobby**. Không cần thẻ.

## Bước 2: Import repo (~5 phút)

1. Trên Vercel, bấm **Add New… › Project**, rồi bấm **Import** ở repo `au-visa-tax-rag`.
2. Trang **Configure Project**:

   | Mục | Điền |
   |---|---|
   | Project Name | `au-visa-tax-rag` (tên này thành link demo) |
   | Framework Preset | **Services** (Vercel thường tự chọn vì đọc được `vercel.json`) |
   | Root Directory | để nguyên `./`, **không** chọn `web` |

3. Mở mục **Environment Variables**, rồi thêm từng key. Phần Value chép từ file `.env` trên máy bạn:

   | Key | Ghi chú |
   |---|---|
   | `MISTRAL_API_KEY` | **bắt buộc**: dùng cho embedding câu hỏi |
   | `GEMINI_API_KEY` | model trả lời chính |
   | `GROQ_API_KEY` | dự phòng |
   | `OPENROUTER_API_KEY` | dự phòng |

4. Bấm **Deploy**. Vercel build 2 service (Next.js và Python), mất khoảng 2–4 phút.

## Bước 3: Kiểm tra

- Mở `https://<project>.vercel.app/api/health`. Kết quả đúng phải có:
  - `"status": "ok"`
  - `"embedding_model": "mistral-embed"`
  - `llm_chain` không rỗng
- Mở `https://<project>.vercel.app`, rồi bấm một câu hỏi mẫu.
- Trang thử API nằm ở `https://<project>.vercel.app/api/docs`.

**Nếu lỗi:**
- Build lỗi: mở deployment, vào **Build Logs**, rồi copy khoảng 20 dòng cuối.
- `/api/health` lỗi: vào **Logs** của project, rồi copy dòng lỗi.

## Cập nhật về sau

| Thay đổi | Làm |
|---|---|
| Bất kỳ code nào | `git push` lên `main`. Vercel tự deploy lại. |
| Chỉ mục mới (sau khi tải lại tài liệu) | Build lại index bge-m3 trên máy, rồi chạy `EMBEDDING_BACKEND=mistral python -m src.retrieval.build_index --skip-chunk --force` (khoảng 6 phút), commit thư mục `data/index_mistral/`, rồi push. |
| Đổi key LLM | Vercel › project › **Settings › Environment Variables**, rồi vào **Deployments › Redeploy**. |

## Giới hạn của gói miễn phí

- **Khởi động lạnh:** khi lâu không có ai dùng, request đầu tiên mất thêm khoảng 2 giây để nạp index (khoảng 35 MB). Không phải chờ 1–2 phút như Space hay Render.
- **Mỗi câu hỏi gọi Mistral embedding một lần.** Nếu Mistral lỗi hoặc hết lượt, API vẫn trả lời bằng tìm kiếm từ khoá BM25 (kém hơn), không báo lỗi.
- **Mỗi request tối đa 120 giây** (`maxDuration` trong `vercel.json`).
- Gói Hobby chỉ dùng cho mục đích **phi thương mại**. Dự án cá nhân hay portfolio đều phù hợp.

## Phương án khác (không dùng)

- **Hugging Face Docker Space** ([hf_space.py](hf_space.py)): chạy được bge-m3 và reranker trên 16 GB RAM, nhưng từ năm 2026 cần gói PRO ($9/tháng).
- **AWS ECS Express Mode** ([AWS.md](AWS.md)): khoảng $85/tháng nếu chạy 24/7. Chưa từng chạy thật.

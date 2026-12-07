# au-visa-tax-rag

Trợ lý hỏi đáp (RAG) về **visa, thuế, super và quyền lợi lao động tại Úc**. Hỏi được bằng **tiếng Việt hoặc tiếng Anh**; câu trả lời chỉ lấy từ trang chính phủ Úc (immi.homeaffairs.gov.au, ato.gov.au, fairwork.gov.au) và **trích nguồn từng ý**.

**▶ Demo:** https://au-visa-tax-rag.vercel.app · **API:** [/api/docs](https://au-visa-tax-rag.vercel.app/api/docs)

> ⚠️ **Không phải tư vấn di trú, thuế hay pháp lý.** Thông tin có thể đã cũ. Hãy kiểm tra lại trên trang chính thức, hoặc hỏi registered migration agent / tax agent.
>
> 📅 Dữ liệu tính đến **22/11/2026** (ngày tải từng tài liệu ghi trong `sources.csv`).

<p align="center"><img src="docs/images/demo-answer.jpg" alt="Câu hỏi về giờ làm thêm của visa 500, câu trả lời có trích dẫn [1]–[4] và danh sách nguồn" width="640"></p>

**In English.** A bilingual (Vietnamese/English) retrieval-augmented QA assistant over 1,466 Australian government pages about visas, tax, superannuation and workplace rights. Every claim in an answer cites its source page, and out-of-scope questions get an explicit "I don't know".
- **Retrieval:** LLM query rewriting, hybrid dense + BM25 search fused with RRF, and a cross-encoder reranker.
- **Evaluation:** a 50-question set scored with hit@k/MRR and RAGAS.
- **Generation:** a fallback chain over free-tier LLM providers.
- **Deploy:** runs at $0 on Vercel (Next.js + a serverless FastAPI function).

## Điểm chính

| | |
|---|---|
| **Dữ liệu** | 1.466 tài liệu (10,7 triệu ký tự) → 5.564 đoạn sau khi lọc trùng. HTML lẫn PDF, giữ tiêu đề mục và số trang để trích nguồn chính xác |
| **Tìm kiếm** | Viết lại câu hỏi thành truy vấn tiếng Anh, tìm vector (bge-m3) + BM25, gộp bằng RRF, rồi rerank bằng bge-reranker-v2-m3 |
| **Trả lời** | Chỉ dựa trên nguồn, mỗi ý có `[n]`, nói "không biết" khi tài liệu không có. Chuỗi 7 nhà cung cấp LLM tự chuyển khi lỗi hoặc hết lượt |
| **Đánh giá** | 50 câu (30 tiếng Việt, 20 tiếng Anh; 8 câu ngoài phạm vi). Đo hit@k, MRR, độ đúng trích dẫn, RAGAS |
| **Kết quả** | Trả lời được **42/42** câu có trong tài liệu, nói "không biết" đúng **8/8**, trích đúng trang **40/42**, MRR@10 **0,880** |
| **Deploy** | Một project Vercel miễn phí: giao diện Next.js + API FastAPI serverless (Mistral embedding, 165 MB RAM) |

## Kiến trúc

```mermaid
flowchart LR
  subgraph offline["Chuẩn bị dữ liệu (chạy 1 lần)"]
    direction TB
    A["3 trang chính phủ<br/>HTML + PDF"] --> B["fetch + clean<br/>→ JSON có heading, trang"]
    B --> C["chunk 400–550 token<br/>lọc trùng"]
    C --> D[("FAISS<br/>bge-m3 · mistral-embed")]
  end
  subgraph online["Mỗi câu hỏi"]
    direction TB
    Q["Câu hỏi VI / EN"] --> R["LLM nhanh viết lại<br/>1–3 truy vấn tiếng Anh"]
    R --> S["vector + BM25<br/>gộp bằng RRF"]
    D --> S
    S --> K["rerank<br/>bge-reranker-v2-m3"]
    K --> G["LLM trả lời chỉ từ 5 đoạn<br/>trích dẫn [n]"]
    G --> O["Câu trả lời + nguồn"]
  end
```

| Phần | Công nghệ |
|---|---|
| Thu thập | `requests`, `trafilatura`, `pymupdf`, đọc JSON ẩn của trang Angular (Home Affairs) |
| Embedding / tìm kiếm | `BAAI/bge-m3` (trên máy) hoặc `mistral-embed` (cloud), FAISS, `rank-bm25`, `BAAI/bge-reranker-v2-m3` |
| LLM | Gemini, Groq, Mistral, OpenRouter (gói miễn phí); DeepSeek, OpenAI, Anthropic (tuỳ chọn) |
| Đánh giá | RAGAS 0.4, bộ 50 câu tự soạn, script so sánh tìm kiếm không tốn lượt LLM |
| Ứng dụng | FastAPI, Next.js 16 (Vercel), Streamlit (chạy trên máy), Docker |

## Kết quả đánh giá

Bộ test [eval/questions.csv](eval/questions.csv) gồm 50 câu. 42 câu có đáp án trong tài liệu (kèm đáp án chuẩn và trang nguồn đúng); 8 câu ngoài phạm vi (vé máy bay, tỷ giá, visa Mỹ…). Chi tiết từng câu: [eval/results.md](eval/results.md).

**Cả hệ thống** (trên máy, bge-m3, `hybrid_rerank`, top 5):

| Chỉ số | Bản đầu (vector) | Bản cuối (hybrid + rerank) |
|---|---|---|
| Trả lời được câu có trong tài liệu | 39/42 | **42/42** |
| Nói "không biết" đúng với câu ngoài phạm vi | 8/8 | 8/8 |
| Trích dẫn đúng trang nguồn | 38/42 | **40/42** |
| Trả lời đúng ngôn ngữ câu hỏi | 36/50 | 34/50 ([lỗi A](KNOWN_ISSUES.md)) |
| RAGAS faithfulness / answer relevancy | 0,96 / 0,84 | chưa chấm đủ (hết lượt miễn phí) |
| RAGAS context precision / recall | 0,86 / 0,93 | chưa chấm đủ |
| Thời gian trả lời (trung vị) | 2,8 giây | 5,5 giây |

**Riêng phần tìm kiếm** (42 câu, cùng các câu viết lại đã lưu, không gọi LLM; [retrieval_compare.md](eval/runs/retrieval_compare.md), [retrieval_compare_mistral.md](eval/runs/retrieval_compare_mistral.md)):

| Embedding | Chế độ | hit@1 | hit@5 | hit@10 | MRR@10 |
|---|---|---|---|---|---|
| bge-m3 | vector | 34 | 41 | 42 | 0,877 |
| bge-m3 | hybrid | 31 | 42 | 42 | 0,848 |
| bge-m3 | **hybrid_rerank** | 33 | 41 | 42 | **0,880** |
| mistral-embed (bản cloud) | **vector** | 27 | **42** | 42 | 0,804 |
| mistral-embed | hybrid | 23 | 39 | 41 | 0,695 |

## Rút ra được gì

- **Viết lại câu hỏi quan trọng hơn đổi model.** Với câu "Bố mẹ tôi muốn sang Úc thăm tôi thì xin visa gì?", chữ "bố mẹ" kéo tìm kiếm vector về các trang *Parent visa* (visa định cư), trong khi trang đúng (*Visitor visa 600*) nằm ở hạng 14, ngoài tầm với của cả reranker. Sau khi một LLM nhanh viết lại câu hỏi thành "Visitor visa subclass 600 Sponsored Family", trang đúng lên hạng 1.
- **Reranker không thắng tuyệt đối.** Chỉ dùng điểm reranker cho MRR 0,822, thấp hơn tìm vector (0,877), vì câu tiếng Việt đặt cạnh đoạn tiếng Anh bị chấm gần như ngẫu nhiên. Hai cách kết hợp mới đạt tốt nhất (0,880): chấm theo điểm cao nhất giữa câu gốc và các câu viết lại, và gộp thứ tự rerank với thứ tự hybrid bằng RRF. Hiệu quả rõ nhất ở các câu khó, ví dụ "Visa 482 cần bao nhiêu năm kinh nghiệm?" từ hạng 6 lên hạng 1.
- **BM25 không phải lúc nào cũng giúp.** Với bge-m3, hybrid gần ngang vector. Với mistral-embed, trộn thêm BM25 làm MRR giảm từ 0,804 xuống 0,695, nên bản cloud chỉ chạy vector. Mỗi lựa chọn đều được đo trên bộ test trước khi giữ lại.
- **Gói LLM miễn phí cần được thiết kế để chịu lỗi.** Gemini Flash hết lượt sau vài câu, Groq giới hạn token mỗi phút, Mistral chặn một số model, OpenRouter bị giới hạn theo phút. Chuỗi dự phòng thử lần lượt 7 nhà cung cấp, tạm khoá model lỗi (1 phút / 5 phút / 1 giờ tuỳ loại lỗi), và coi câu trả lời bị cắt ở giới hạn token là lỗi. Lỗi cắt câu này xuất hiện vì Gemini tính token "suy nghĩ" vào giới hạn đầu ra.
- **Deploy miễn phí buộc phải đổi kiến trúc.** AWS App Runner đã ngừng nhận khách hàng mới, Hugging Face bắt mua PRO, Gemini embedding miễn phí chỉ cho 1.000 đoạn/ngày. Bản cloud vì vậy bỏ torch, embed câu hỏi bằng API Mistral và chạy như một hàm serverless 165 MB. Mất 0,08 MRR nhưng vẫn có nguồn đúng trong top 5 ở 42/42 câu, và chi phí $0.
- **Lỗi được ghi lại thay vì giấu.** [KNOWN_ISSUES.md](KNOWN_ISSUES.md) ghi lại từng lỗi tìm thấy, nguyên nhân và cách sửa. Lỗi lớn nhất chưa sửa: câu hỏi tiếng Anh đôi khi được trả lời bằng tiếng Việt.

## Chạy thử

**Trên máy** (Python 3.13; có GPU thì nhanh hơn, chỉ có CPU vẫn chạy được):

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\python.exe thay cho python
pip install -r requirements-dev.txt
cp .env.example .env                                # điền ít nhất một key LLM (Gemini/Groq/Mistral/OpenRouter đều có gói miễn phí)

python -m src.ingest.fetch && python -m src.ingest.clean     # tải + làm sạch dữ liệu (~45 phút)
python -m src.retrieval.build_index                          # chunk + embed bằng bge-m3 (~5 phút trên GPU 4 GB)
python -X utf8 -m src.generation.answer "Du học sinh visa 500 được đi làm bao nhiêu giờ?"

uvicorn src.api.main:app --port 8000                         # API: http://localhost:8000/docs
streamlit run app/streamlit_app.py                           # giao diện Streamlit
cd web && npm install && npm run dev                         # hoặc giao diện Next.js: http://localhost:3000
```

Để Next.js trên máy gọi được API, chạy uvicorn với `CORS_ORIGINS=http://localhost:3000`.

**Docker:** `docker compose up --build` dựng API (bge-m3 + reranker, CPU) và Streamlit. **Vercel:** xem [deploy/README.md](deploy/README.md).

## Cấu trúc

```
src/ingest/          tải và làm sạch tài liệu (discover, fetch, clean)
src/retrieval/       chunking, embedding (bge-m3 / mistral / gemini), FAISS, BM25, rerank, viết lại câu hỏi
src/generation/      prompt, chuỗi LLM dự phòng, trả lời có trích dẫn
src/evaluation/      chạy bộ câu hỏi, RAGAS, so sánh tìm kiếm, báo cáo
src/api/             FastAPI: GET /health, POST /ask
api/ + vercel.json   điểm vào Vercel (service "api" tại /api)
web/                 giao diện Next.js (service "web" tại /)
app/                 giao diện Streamlit (chạy trên máy)
data/processed/      1.466 tài liệu đã làm sạch (JSON)
data/index/          index bge-m3 (build lại được, không commit)
data/index_mistral/  index mistral-embed cho bản cloud (có commit)
eval/                bộ câu hỏi, kết quả, các lần chạy
deploy/              hướng dẫn Vercel; phương án Hugging Face / AWS đã thử và bỏ
```

## Chi tiết kỹ thuật

<details>
<summary><b>Dữ liệu</b>: nguồn, cách làm sạch, định dạng</summary>

1.466 tài liệu (~10,7 triệu ký tự, 18.852 mục) từ 3 trang chính phủ:

| Nguồn | Số tài liệu | Phạm vi |
|---|---|---|
| immi.homeaffairs.gov.au | 270 | Toàn bộ `/visas/getting-a-visa/visa-listing/`: mọi loại visa và các diện (stream) con |
| ato.gov.au | 1.185 | Toàn bộ `/individuals-and-families/` (bỏ trang theo năm cũ như hướng dẫn myTax 2016–2024) + thuế suất, ngưỡng super |
| fairwork.gov.au | 11 | Lương tối thiểu, quyền của người có visa, PALM & chương trình lao động Việt Nam, casual, payslip, nghỉ phép (gồm 4 PDF) |

ATO chia theo chủ đề: khấu trừ & hồ sơ (398), khai thuế (202), super (193), đầu tư & tài sản (165), khó khăn tài chính (42), việc làm (39), thanh toán ATO (37), đến/rời Úc (31), Medicare (23), TFN (19), thuế suất (13), khác (23).

`sources.csv` có 1.609 URL. Có 143 URL không vào dữ liệu: 51 trang lỗi 401/404, 11 trang có bố cục chưa hỗ trợ, còn lại là trang mục lục chỉ có link.

Mỗi tài liệu được lưu thành `data/processed/<doc_id>.json`:

```json
{
  "doc_id": "ato-working-holiday-makers",
  "title": "Working holiday makers",
  "url": "https://www.ato.gov.au/...",
  "site": "ato.gov.au",
  "doc_type": "html",
  "downloaded_at": "2026-11-22",
  "sections": [{"heading": "Tax withheld by your employer", "page": null, "text": "..."}]
}
```

- Trang visa của Home Affairs là ứng dụng Angular: nội dung không nằm trong HTML mà trong JSON ẩn (`PageSchemaHiddenField`) hoặc trong `div` `RichHtmlField`. `clean.py` đọc thẳng các nguồn này.
- ATO và Fair Work dùng `trafilatura` (chế độ `favor_recall` để giữ heading). PDF dùng `pymupdf`, tách mục theo cỡ chữ và giữ số trang.

```bash
python -m src.ingest.discover    # dựng lại sources.csv từ menu visa + sitemap ATO
python -m src.ingest.fetch       # tải file còn thiếu vào data/raw/ (--force để tải lại hết)
python -m src.ingest.clean       # làm sạch -> data/processed/
```
</details>

<details>
<summary><b>Chunking và embedding</b></summary>

- **Chunking** ([chunk.py](src/retrieval/chunk.py)): chia theo mục của tài liệu.
  - Mục nhỏ được gộp lại đến ≥ 400 token; mục dài bị cắt theo đoạn/câu, tối đa 550 token, overlap 80 token.
  - Không gộp qua trang PDF khác, để số trang trích dẫn luôn đúng.
  - Mỗi chunk giữ `doc_id, title, url, site, headings, page`.
- **Lọc trùng**: mục có nội dung y hệt một mục đã gặp thì bỏ (thứ tự ưu tiên giữ: Fair Work → ATO → Home Affairs). Bỏ 5.213/18.852 mục, chủ yếu là đoạn chung lặp lại trên các trang visa: 43% số mục của Home Affairs là bản trùng.
- **Kết quả**: 5.564 chunk (ATO 3.761, Home Affairs 1.737, Fair Work 66). Độ dài trung vị 419 token, p90 525.
- **Embedding** (`EMBEDDING_BACKEND`, [embed.py](src/retrieval/embed.py)):
  - `local` (mặc định): `BAAI/bge-m3`, đa ngôn ngữ, 1024 chiều, fp16 trên GPU.
  - `mistral`: `mistral-embed` qua API (bản cloud).
  - `gemini`: có trong code nhưng gói miễn phí không đủ lượt.

  Mỗi backend có thư mục index riêng. Index dùng FAISS `IndexFlatIP` trên vector đã chuẩn hoá (tức cosine). Văn bản đem embed là `tiêu đề > heading` + nội dung chunk.

```bash
python -m src.retrieval.build_index                                       # bge-m3 -> data/index/
EMBEDDING_BACKEND=mistral python -m src.retrieval.build_index --skip-chunk # -> data/index_mistral/ (~6 phút)
python -X utf8 -m src.retrieval.search "Visa 482 cần bao nhiêu năm kinh nghiệm?"
```
</details>

<details>
<summary><b>Tìm kiếm</b>: viết lại câu hỏi, hybrid, rerank</summary>

**Viết lại câu hỏi** ([query.py](src/retrieval/query.py)). Một LLM nhanh đổi câu hỏi thành 1–3 truy vấn tiếng Anh dùng thuật ngữ chính thức. Câu gốc và từng câu viết lại được tìm riêng (top 20 mỗi câu), rồi gộp bằng Reciprocal Rank Fusion (k = 60). Nếu mọi LLM đều lỗi, hệ thống tìm bằng câu gốc.

`RETRIEVAL_MODE` chọn cách tìm:

| Chế độ | Cách làm |
|---|---|
| `vector` | embedding cho câu gốc và từng câu viết lại, gộp bằng RRF |
| `hybrid` | như `vector` + BM25 ([bm25.py](src/retrieval/bm25.py)) cho các truy vấn tiếng Anh, tất cả gộp bằng RRF |
| `hybrid_rerank` | lấy 30 đoạn đầu của `hybrid`, chấm bằng cross-encoder `bge-reranker-v2-m3` ([rerank.py](src/retrieval/rerank.py)), rồi gộp thứ tự rerank với thứ tự hybrid bằng RRF |

Ba lựa chọn rút ra từ bộ test:
- **BM25 chỉ chạy trên truy vấn tiếng Anh.** Tài liệu là tiếng Anh, nên từ tiếng Việt chỉ khớp nhiễu.
- **Reranker chấm theo điểm cao nhất giữa câu gốc và các câu viết lại**, vì câu tiếng Việt đặt cạnh đoạn tiếng Anh bị chấm gần như ngẫu nhiên.
- **Không dùng riêng điểm reranker.** Gộp hai thứ tự cho kết quả tốt hơn cả hai (MRR 0,880 so với 0,822 khi chỉ dùng điểm reranker).

Mặc định: `hybrid_rerank` với bge-m3; `vector` với mistral-embed. Khi API embedding lỗi, tìm kiếm tự chuyển sang BM25.

```bash
python -X utf8 -m src.evaluation.retrieval_eval                          # so sánh các chế độ, không tốn lượt LLM
EMBEDDING_BACKEND=mistral python -X utf8 -m src.evaluation.retrieval_eval
```
</details>

<details>
<summary><b>Trả lời có trích nguồn</b> và chuỗi LLM dự phòng</summary>

**Prompt** ([prompt.py](src/generation/prompt.py)):
- Chỉ dùng 5 đoạn được đưa vào, ghi `[n]` sau mỗi ý.
- Trả lời bằng ngôn ngữ của câu hỏi. Câu tiếng Việt vẫn giữ tên chính thức bằng tiếng Anh, ví dụ "visa Student (subclass 500)".
- Không có trong nguồn thì trả lời đúng một câu: "Tôi không tìm thấy thông tin này trong tài liệu hiện có." / "I don't know…".

**Chuỗi LLM** ([llm.py](src/generation/llm.py)). `LLM_CHAIN` là danh sách `provider:model`, thử lần lượt:

```
gemini:gemini-3.5-flash → gemini:gemini-3.5-flash-lite → gemini:gemini-3.8-flash
→ groq:openai/gpt-oss-120b → mistral:ministral-14b-latest
→ openrouter:google/gemma-4-31b-it:free → openrouter:nvidia/nemotron-3-ultra-550b-a55b:free
→ mistral:ministral-8b-latest → deepseek:deepseek-chat → openai:gpt-5-mini → anthropic:claude-haiku-5-5
```

- Nhà cung cấp nào chưa có key thì bỏ qua. `LLM_FAST_CHAIN` là chuỗi riêng cho việc viết lại câu hỏi, ưu tiên model nhanh.
- Gặp lỗi (503, 429, hết credit, sai key, timeout, câu trả lời bị cắt ở giới hạn token) thì chuyển ngay sang model sau. Model lỗi bị tạm khoá: 1 phút nếu vượt giới hạn theo phút, 5 phút nếu quá tải, 1 giờ nếu lỗi tài khoản.
- `python -X utf8 -m src.generation.llm` gọi thử từng model và báo model nào chạy được (không in key).
- Kết quả trả về: `answer`, `found` (false là câu "không biết"), `sources` (chỉ các nguồn được trích), `queries`, `model` (model đã trả lời).

```bash
python -X utf8 -m src.generation.answer --show-context "Do I need a TFN to start working?"
```
</details>

<details>
<summary><b>Đánh giá</b>: cách chạy lại</summary>

```bash
python -X utf8 -m src.evaluation.run_answers --fresh   # trả lời 50 câu -> eval/runs/answers.jsonl
python -X utf8 -m src.evaluation.ragas_eval            # chấm RAGAS -> eval/runs/ragas_scores.csv
python -X utf8 -m src.evaluation.report                # -> eval/results.md
```

- RAGAS dùng 4 chỉ số: faithfulness, answer relevancy, context precision, context recall.
- Model chấm điểm đi qua cùng chuỗi dự phòng; vì cùng họ với model trả lời, điểm có thể hơi cao.
- Lần chạy ban đầu (chỉ vector) được giữ ở [eval/runs/phase4_vector/](eval/runs/phase4_vector/results.md).
</details>

<details>
<summary><b>API, giao diện, Docker</b></summary>

| Endpoint | Mô tả |
|---|---|
| `GET /health` | Số đoạn tài liệu, model embedding, chế độ tìm kiếm, các model LLM đang có key (không trả về key) |
| `POST /ask` | `{"question": "...", "top_k": 5, "rewrite": true, "mode": "vector"}` → câu trả lời, `found`, nguồn `[n]`, các truy vấn đã dùng, model, thời gian |

- Câu hỏi dài 3–1000 ký tự, `top_k` từ 1 đến 10.
- Khi mọi LLM đều lỗi, API trả 503 với thông báo chung. Chi tiết lỗi chỉ ghi vào log, vì có thể chứa mã tài khoản.
- Có thể giới hạn số câu theo ngày và theo phút (`MAX_ASKS_PER_DAY`, `MAX_ASKS_PER_MINUTE`) và mở CORS (`CORS_ORIGINS`).
- **Giao diện Next.js** ([web/](web)):
  - Câu trả lời dạng markdown, `[n]` bấm được để mở trang nguồn, nguồn mở rộng được để xem đoạn trích.
  - Có tuỳ chọn cách tìm kiếm và `top_k`.
  - Hỗ trợ chế độ tối và màn hình điện thoại.
- **Giao diện Streamlit** ([app/](app)): bản chạy trên máy.
- **Docker**:
  - [Dockerfile](Dockerfile): torch bản CPU; bge-m3 và reranker được tải sẵn lúc build; chạy bằng user thường, có healthcheck.
  - [Dockerfile.ui](Dockerfile.ui): giao diện Streamlit.
  - [docker-compose.yml](docker-compose.yml): chạy cả hai. Chưa build thử, xem KNOWN_ISSUES 9c.
- **Thư viện**:
  - [requirements.txt](requirements.txt): bản nhẹ cho Vercel, không có torch.
  - [requirements-api.txt](requirements-api.txt): dùng trong Docker.
  - [requirements-dev.txt](requirements-dev.txt): đầy đủ.
</details>

<details>
<summary><b>Deploy</b>: Vercel, và vì sao không dùng AWS hay Hugging Face</summary>

Bản demo là **một project Vercel miễn phí** dùng [Vercel Services](https://vercel.com/docs/services) ([vercel.json](vercel.json)):
- `/api/*` chạy FastAPI ([api/index.py](api/index.py)) như một hàm Python serverless.
- Mọi đường dẫn khác chạy giao diện Next.js.

Trên Vercel (`VERCEL=1`), API tự dùng các mặc định sau:
- `mistral-embed`, chế độ `vector`, không dùng reranker.
- Tối đa 300 câu/ngày và 10 câu/phút.
- Khi Mistral lỗi, tự chuyển sang BM25.

Chạy thử trên máy với cấu hình này, API dùng khoảng 165 MB RAM và khởi động trong 2 giây. Hướng dẫn từng bước: [deploy/README.md](deploy/README.md).

Các phương án đã thử và bỏ:
- **AWS App Runner**: ngừng nhận khách hàng mới từ 30/4/2026.
- **AWS ECS Express Mode** ([deploy/AWS.md](deploy/AWS.md)): CloudFormation + GitHub Actions (OIDC) đã viết xong, nhưng tốn khoảng $85/tháng.
- **Hugging Face Docker Space** ([deploy/hf_space.py](deploy/hf_space.py)): chạy được bge-m3, nhưng cần gói PRO.
</details>

## Hạn chế

Danh sách đầy đủ, kèm nguyên nhân và cách sửa, nằm trong [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Các điểm chính:
- Câu hỏi tiếng Anh đôi khi được trả lời bằng tiếng Việt (34/50 câu trả lời đúng ngôn ngữ).
- Bản cloud tìm kiếm kém hơn bản trên máy (MRR@10 0,804 so với 0,880), dù vẫn có nguồn đúng trong top 5.
- Điểm RAGAS của bản cuối chưa chấm đủ, vì hết lượt miễn phí.
- Phí visa được trang Home Affairs tính bằng JavaScript, nên không có trong dữ liệu. Bảng trong PDF bị tách vụn.
- Dữ liệu chụp tại một thời điểm (22/11/2026): luật và mức phí có thể đã thay đổi.

## Lộ trình

| Giai đoạn | Nội dung | |
|---|---|---|
| 0–1 | Nguồn tài liệu, thu thập và làm sạch 1.466 trang | ✅ |
| 2 | Chunking, bge-m3, FAISS | ✅ |
| 3 | Trả lời có trích nguồn, viết lại câu hỏi, chuỗi LLM dự phòng | ✅ |
| 4 | Bộ 50 câu hỏi, RAGAS | ✅ |
| 5 | Hybrid BM25 + RRF + reranker | ✅ |
| 6 | FastAPI, Streamlit, Docker | ✅ |
| 7 | Deploy miễn phí trên Vercel (Mistral embedding, Next.js) | ✅ |
| 8 | README, ảnh demo, bài viết giới thiệu | ✅ |

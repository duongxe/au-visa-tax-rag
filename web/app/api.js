// Client for the FastAPI service (src/api/main.py).
// On Vercel both run in one project (vercel.json "services"): the API is served
// on the same domain under /api, so no URL or CORS setting is needed. In
// `npm run dev` the API is the local uvicorn. NEXT_PUBLIC_API_URL overrides both
// (an API on another domain must then allow this origin: CORS_ORIGINS).
const DEFAULT_API_URL = process.env.NODE_ENV === "development" ? "http://localhost:8000" : "/api";
export const API_URL = (process.env.NEXT_PUBLIC_API_URL || DEFAULT_API_URL).replace(/\/+$/, "");

const ASK_TIMEOUT_MS = 150_000; // the API may try several LLM providers in a row

async function fetchWithTimeout(url, options, ms) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), ms);
  try {
    return await fetch(url, { ...options, signal: ctrl.signal });
  } finally {
    clearTimeout(timer);
  }
}

/** Returns the /health JSON, or null if the API is unreachable (asleep, starting, down). */
export async function getHealth() {
  try {
    const r = await fetchWithTimeout(`${API_URL}/health`, { cache: "no-store" }, 10_000);
    if (!r.ok) return null;
    const data = await r.json();
    return data && data.status === "ok" ? data : null;
  } catch {
    return null;
  }
}

/** Returns the /ask JSON, or { error } with a message for the user. */
export async function ask({ question, topK, mode, rewrite }) {
  let r;
  try {
    r = await fetchWithTimeout(
      `${API_URL}/ask`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, top_k: topK, mode, rewrite }),
      },
      ASK_TIMEOUT_MS,
    );
  } catch (e) {
    if (e.name === "AbortError") return { error: "API trả lời quá lâu, vui lòng thử lại. / The API took too long." };
    return { error: "Không kết nối được API, có thể server đang khởi động. Thử lại sau ít phút." };
  }
  if (r.ok) return r.json();
  let detail = "";
  try {
    const body = await r.json();
    detail = typeof body.detail === "string" ? body.detail : "Câu hỏi không hợp lệ (3–1000 ký tự).";
  } catch {
    detail = r.statusText;
  }
  return { error: `Lỗi ${r.status}: ${detail}` };
}

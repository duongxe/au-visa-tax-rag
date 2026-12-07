"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { API_URL, ask, getHealth } from "./api";

const EXAMPLES = [
  "Du học sinh visa 500 được đi làm bao nhiêu giờ?",
  "Bố mẹ tôi muốn sang Úc thăm tôi thì xin visa gì?",
  "Rời Úc rồi thì rút tiền super như thế nào?",
  "Do working holiday makers pay tax?",
  "Nhân viên casual có được nghỉ phép năm có lương không?",
];

const MODE_LABELS = {
  hybrid_rerank: "Hybrid + rerank (chính xác nhất, chậm)",
  hybrid: "Hybrid: BM25 + vector",
  vector: "Chỉ vector",
};

// A sleeping Hugging Face Space needs 1–2 minutes to boot and load bge-m3.
const WAKE_POLL_MS = 8_000;
const WAKE_GIVE_UP_MS = 5 * 60_000;

/** Turns [n] into a markdown link to source n, so citations open in one click. */
function linkCitations(answer, sources) {
  const urls = Object.fromEntries(sources.map((s) => [s.id, s.url]));
  return answer.replace(/\[(\d+)\]/g, (m, n) => (urls[n] ? `[\\[${n}\\]](${urls[n]})` : m));
}

const mdComponents = {
  a: ({ node, ...props }) => <a {...props} target="_blank" rel="noopener noreferrer" />,
};

function useApiHealth() {
  const [health, setHealth] = useState(null);
  const [state, setState] = useState("checking"); // checking | waking | ready | down

  const check = useCallback(async () => {
    setState("checking");
    const started = Date.now();
    let first = true;
    for (;;) {
      const h = await getHealth();
      if (h) {
        setHealth(h);
        setState("ready");
        return;
      }
      if (Date.now() - started > WAKE_GIVE_UP_MS) {
        setState("down");
        return;
      }
      if (first) setState("waking");
      first = false;
      await new Promise((r) => setTimeout(r, WAKE_POLL_MS));
    }
  }, []);

  useEffect(() => {
    check();
  }, [check]);

  return { health, state, retry: check };
}

function StatusBar({ state, health, retry }) {
  if (state === "ready") {
    const idx = health.index || {};
    return (
      <p className="status ok">
        <span className="dot" /> Sẵn sàng · {idx.chunks?.toLocaleString("vi-VN")} đoạn tài liệu (tải ngày{" "}
        {idx.built_at})
        {health.llm_chain?.length === 0 && <strong> · chưa có API key cho LLM</strong>}
      </p>
    );
  }
  if (state === "down") {
    return (
      <p className="status err">
        Không kết nối được API. <button className="link" onClick={retry}>Thử lại</button>
      </p>
    );
  }
  return (
    <p className="status wait">
      <span className="spinner" />
      {state === "waking"
        ? "Server miễn phí đang khởi động (thường 1–2 phút sau khi ngủ)…"
        : "Đang kết nối API…"}
    </p>
  );
}

function Sources({ sources }) {
  if (!sources.length) return null;
  return (
    <div className="sources">
      <h3>Nguồn / Sources</h3>
      {sources.map((s) => {
        const where = s.heading && s.heading !== s.title ? ` › ${s.heading}` : "";
        const page = s.page ? ` (trang ${s.page})` : "";
        return (
          <details key={s.id} id={`src-${s.id}`}>
            <summary>
              <span className="num">[{s.id}]</span> {s.title}
              {where}
              {page}
            </summary>
            <a href={s.url} target="_blank" rel="noopener noreferrer">
              {s.url}
            </a>
            <p>{s.snippet}</p>
          </details>
        );
      })}
    </div>
  );
}

function Message({ msg, showQueries }) {
  if (msg.role === "user") return <div className="msg user">{msg.content}</div>;
  if (msg.pending)
    return (
      <div className="msg bot pending">
        <span className="spinner" /> Đang tìm trong tài liệu…
      </div>
    );
  if (msg.error) return <div className="msg bot error">{msg.error}</div>;
  return (
    <div className="msg bot">
      <div className="answer">
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={mdComponents}>
          {linkCitations(msg.answer, msg.sources)}
        </ReactMarkdown>
      </div>
      <Sources sources={msg.sources} />
      <p className="meta">
        {msg.model || "-"} · {msg.seconds.toFixed(1)}s
        {showQueries && msg.queries.length > 1 && <> · tìm với: {msg.queries.slice(1).join(" | ")}</>}
      </p>
    </div>
  );
}

export default function Home() {
  const { health, state, retry } = useApiHealth();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [topK, setTopK] = useState(5);
  const [mode, setMode] = useState("");
  const [rewrite, setRewrite] = useState(true);
  const [showQueries, setShowQueries] = useState(false);
  const endRef = useRef(null);
  const settingsRef = useRef(null);

  // Close the settings panel on a click outside it.
  useEffect(() => {
    function onClick(e) {
      const el = settingsRef.current;
      if (el?.open && !el.contains(e.target)) el.open = false;
    }
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, []);

  const modes = health?.modes || Object.keys(MODE_LABELS);
  const currentMode = modes.includes(mode) ? mode : health?.retrieval_mode || modes[0];

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  async function submit(question) {
    const q = question.trim();
    if (q.length < 3 || busy) return;
    setInput("");
    setBusy(true);
    setMessages((m) => [...m, { role: "user", content: q }, { role: "bot", pending: true }]);
    const res = await ask({ question: q, topK, mode: currentMode, rewrite });
    setMessages((m) => [...m.slice(0, -1), { role: "bot", ...res }]);
    setBusy(false);
  }

  function onKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      submit(input);
    }
  }

  return (
    <div className="page">
      <header>
        <div className="title">
          <h1>
            <span aria-hidden>🇦🇺</span> Hỏi đáp Visa &amp; Thuế Úc
          </h1>
          <p className="sub">
            Trả lời từ immi.homeaffairs.gov.au, ato.gov.au, fairwork.gov.au, có trích nguồn. Đây{" "}
            <strong>không</strong> phải tư vấn di trú hay thuế. / Not legal or tax advice.
          </p>
        </div>
        <details className="settings" ref={settingsRef}>
          <summary>Tùy chọn</summary>
          <label>
            Cách tìm kiếm
            <select value={currentMode} onChange={(e) => setMode(e.target.value)}>
              {modes.map((m) => (
                <option key={m} value={m}>
                  {MODE_LABELS[m] || m}
                </option>
              ))}
            </select>
          </label>
          <label>
            Số đoạn tài liệu đưa cho AI: <strong>{topK}</strong>
            <input type="range" min={3} max={10} value={topK} onChange={(e) => setTopK(+e.target.value)} />
          </label>
          <label className="check">
            <input type="checkbox" checked={rewrite} onChange={(e) => setRewrite(e.target.checked)} />
            Viết lại câu hỏi để tìm tốt hơn
          </label>
          <label className="check">
            <input type="checkbox" checked={showQueries} onChange={(e) => setShowQueries(e.target.checked)} />
            Hiện các câu tìm kiếm
          </label>
          {messages.length > 0 && (
            <button className="ghost" onClick={() => setMessages([])} disabled={busy}>
              Xoá hội thoại
            </button>
          )}
        </details>
      </header>

      <StatusBar state={state} health={health} retry={retry} />

      <main>
        {messages.length === 0 && (
          <section className="examples">
            <h2>Thử hỏi</h2>
            {EXAMPLES.map((ex) => (
              <button key={ex} onClick={() => submit(ex)} disabled={state !== "ready" || busy}>
                {ex}
              </button>
            ))}
          </section>
        )}
        {messages.map((m, i) => (
          <Message key={i} msg={m} showQueries={showQueries} />
        ))}
        <div ref={endRef} />
      </main>

      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          submit(input);
        }}
      >
        <textarea
          rows={1}
          value={input}
          maxLength={1000}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Hỏi về visa, thuế, super, quyền lợi lao động (tiếng Việt hoặc English)"
          aria-label="Câu hỏi"
        />
        <button type="submit" disabled={state !== "ready" || busy || input.trim().length < 3}>
          Gửi
        </button>
      </form>
      <footer>
        <a href="https://github.com/duongxe/au-visa-tax-rag" target="_blank" rel="noopener noreferrer">
          Mã nguồn trên GitHub
        </a>{" "}
        · <a href={`${API_URL}/docs`} target="_blank" rel="noopener noreferrer">API docs</a>
      </footer>
    </div>
  );
}

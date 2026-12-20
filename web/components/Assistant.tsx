"use client";
import { useState, type FormEvent } from "react";
import { Sparkles, Search, MessageCircle, ArrowRight } from "lucide-react";
import Link from "next/link";
import { request } from "@/lib/client";
import { reason, type Hit } from "@/lib/types";

const modes = [
  {
    title: "Recommendations",
    icon: Sparkles,
    label: "What do you want to learn?",
    example: "Building a web app with Python",
    action: "Recommend courses",
  },
  {
    title: "Semantic search",
    icon: Search,
    label: "Search by meaning",
    example: "Browser interfaces",
    action: "Search",
  },
  {
    title: "Ask the catalog",
    icon: MessageCircle,
    label: "Your question",
    example: "Which course covers PostgreSQL?",
    action: "Ask a question",
  },
];
type Result = {
  answer?: string;
  sources?: Hit[];
  recommendations?: { courseId: string; reason: string }[];
  model?: string;
};
export default function Assistant({ mode }: { mode: string }) {
  const [index, setIndex] = useState(0),
    [busy, setBusy] = useState(false),
    [err, setError] = useState(""),
    [result, setResult] = useState<Result | null>(null);
  const option = modes[index];
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = String(new FormData(event.currentTarget).get("text")).trim();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(
        index === 1
          ? { sources: await request<Hit[]>("/search?q=" + encodeURIComponent(input), "GET") }
          : index === 0
          ? await request<Result>("/ai/recommend", "POST", { interests: input })
          : await request<Result>("/ai/ask", "POST", { question: input })
      );
    } catch (e) {
      setError(reason(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="panel stack">
      <div className="row">
        {modes.map(({ title, icon: Icon }, i) => (
          <button
            key={title}
            aria-pressed={index === i}
            disabled={busy}
            className={i === index ? "btn" : "btn subtle"}
            onClick={() => {
              setIndex(i);
              setError("");
              setResult(null);
            }}
          >
            <Icon size={16} />
            {title}
          </button>
        ))}
      </div>
      <form className="stack" onSubmit={submit} key={index}>
        <label>
          {option.label}
          <input
            type="text"
            name="text"
            autoComplete="off"
            required
            minLength={index === 1 ? 2 : 3}
            maxLength={index === 1 ? 200 : 500}
            placeholder={option.example}
          />
        </label>
        {err && <p role="alert">{err}</p>}
        <div className="between">
          <button className="btn dark" disabled={busy}>
            {busy ? "Searching…" : option.action}
            <ArrowRight size={16} />
          </button>
          <small>
            {mode === "mock" ? "Mock mode · Local catalog" : "Live mode · Avoid personal information"}
          </small>
        </div>
      </form>
      <div aria-live="polite" className="stack">
        {result?.answer && <p>{result.answer}</p>}
        {result?.sources?.length === 0 && !result.answer && (
          <p>No matches yet. Try a different topic.</p>
        )}
        {result?.sources?.map((h) => (
          <Link key={h.courseId} className="result" href={"/courses/" + h.courseId}>
            {h.title}
            <small>Similarity {h.score.toFixed(3)}</small>
          </Link>
        ))}
        {result?.recommendations?.map((r) => (
          <Link key={r.courseId} className="result" href={"/courses/" + r.courseId}>
            <b>{r.courseId.replaceAll("-", " ")} ↗</b>
            <p>{r.reason}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}

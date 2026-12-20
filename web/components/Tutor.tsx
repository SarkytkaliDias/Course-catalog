"use client";
import { useEffect, useState, useRef } from "react";
import Link from "next/link";
import {
  ArrowUp,
  Plus,
  History,
  SquarePen,
  Trash2,
  MessagesSquare,
  BookOpen,
  Code2,
  Waypoints,
  Clapperboard,
  RotateCcw,
  PlayCircle,
  Stars,
  X,
} from "lucide-react";
import { request } from "@/lib/client";
import { type Lesson, reason } from "@/lib/types";
import Markdown, { CopyButton } from "./Markdown";

type Summary = { id: number; title: string; lessonId: number | null };
type Entry = { content: string; role: "user" | "assistant" };
type Conversation = Summary & { messages: Entry[] };
const labels = {
  mock: "Mock · Offline",
  openrouter: "OpenRouter Free",
  openai: "OpenAI · Paid",
  ollama: "Ollama · Local",
};
export type Library = { provider: keyof typeof labels; chats: Summary[] };
const ideas = [
  {
    icon: Clapperboard,
    title: "Explore animation",
    prompt: "How does spacing change a jump in anime sakuga?",
  },
  { icon: Code2, title: "Walk through code", prompt: "Explain a Python function with a small example." },
  {
    icon: Waypoints,
    title: "Make a study plan",
    prompt: "Plan my first Godot game. I have 30 minutes per session.",
  },
  {
    icon: BookOpen,
    title: "Find a course",
    prompt: "Recommend a course on web development for a beginner.",
  },
];
const path = (id: number) => "/chats/" + id;
export default function Tutor({ initial, context }: { initial: Library; context: Lesson | null }) {
  const [list, setList] = useState(initial.chats),
    [active, set] = useState<Conversation | null>(null);
  const [lesson, setLesson] = useState(context),
    [draft, input] = useState(""),
    [error, fail] = useState("");
  const [busy, working] = useState(false),
    [pending, stream] = useState<Entry[] | null>(null);
  const [provider, select] = useState<keyof typeof labels>(
    initial.provider === "openai" ? "mock" : initial.provider
  );
  const [language, lang] = useState("auto"),
    [panel, show] = useState(false);
  const feed = useRef<HTMLDivElement>(null),
    box = useRef<HTMLTextAreaElement>(null);
  const rows = pending ?? active?.messages ?? [];
  useEffect(() => {
    const el = feed.current;
    if (!el) return;
    const last = el.querySelector<HTMLElement>(".tAnswer:last-of-type");
    if (pending || !last) el.scrollTop = el.scrollHeight;
    else {
      const start = last.getBoundingClientRect().top - el.getBoundingClientRect().top + el.scrollTop;
      el.scrollTop = Math.max(0, start - 24);
    }
  }, [active, pending]);
  async function task(action: () => Promise<void>) {
    if (busy) return;
    working(true);
    fail("");
    try {
      await action();
    } catch (e) {
      fail(reason(e));
    } finally {
      working(false);
      stream(null);
    }
  }
  function fresh() {
    set(null);
    setLesson(null);
    input("");
    fail("");
    show(false);
    box.current?.focus();
    window.history.replaceState(null, "", "/chat");
  }
  async function open(id: number) {
    const chat = await request<Conversation>(path(id), "GET");
    let ref = null;
    if (chat.lessonId)
      try {
        ref = await request<Lesson>("/lessons/" + chat.lessonId, "GET");
        ref.courseTitle = (await request<{ title: string }>("/courses/" + ref.courseId, "GET")).title;
      } catch {
        fail("Lesson unavailable. Check enrollment or start a new chat.");
      }
    set(chat);
    setLesson(ref);
    input("");
    show(false);
    window.history.replaceState(null, "", "/chat");
  }
  async function rename(c: Summary) {
    const title = window.prompt("Rename chat", c.title)?.trim();
    if (!title || title === c.title) return;
    const updated = await request<Summary>(path(c.id), "PUT", { title });
    setList([updated, ...list.filter((v) => v.id !== c.id)]);
    if (active?.id === c.id) set({ ...active, ...updated });
  }
  async function remove(c: Summary) {
    if (!window.confirm("Delete this chat and all its messages?")) return;
    await request(path(c.id), "DELETE");
    setList(list.filter((v) => v.id !== c.id));
    if (active?.id === c.id) fresh();
  }
  async function send(retry = false, question = draft.trim()) {
    if (!retry && !question) return;
    await task(async () => {
      let c = active;
      if (!c) {
        const summary = await request<Summary>("/chats", "POST", {
          title: Array.from(question).slice(0, 72).join("").trim() || "New chat",
          lessonId: lesson?.id,
        });
        c = { ...summary, messages: [] };
        set(c);
        setList([summary, ...list]);
        window.history.replaceState(null, "", "/chat");
      }
      const id = c.id;
      const past: Entry[] = retry
        ? c.messages.slice(0, -1)
        : [...c.messages, { role: "user", content: question }];
      stream(past);
      const res = await fetch("/api" + path(id) + (retry ? "/regenerate" : "/messages"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        cache: "no-store",
        body: JSON.stringify({ provider, language, content: retry ? undefined : question }),
      });
      if (res.status === 401) location.assign(new URL("/login?next=/chat", location.origin));
      if (!res.ok || !res.body) {
        const b = await res.json().catch(() => ({}));
        throw Error(b.errors?.[0]?.message || b.detail || "Tutor unavailable. Try again.");
      }
      const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "",
        answer = "",
        complete = false;
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += value;
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          if (!line) continue;
          const event = JSON.parse(line);
          if (event.error) throw Error(event.error);
          if (event.delta) {
            answer += event.delta;
            stream([...past, { role: "assistant", content: answer }]);
          }
          if (event.done) complete = true;
        }
      }
      if (!complete) throw Error("Connection interrupted. Reopen this chat before retrying.");
      const latest = await request<Conversation>(path(id), "GET");
      set(latest);
      setList((prev) => [latest, ...prev.filter((x) => x.id !== id)]);
      if (!retry) input("");
    });
  }
  return (
    <section className={"tutor" + (panel ? " historyOpen" : "")} aria-label="NEXUS AI Tutor">
      <aside className="tHistory">
        <div className="between">
          <b>Conversations</b>
          <button aria-label="Close history" className="tMobile" onClick={() => show(false)}>
            <X size={19} />
          </button>
        </div>
        <button className="btn" disabled={busy} onClick={fresh}>
          <Plus size={17} /> New chat
        </button>
        <div className="tSessions">
          {!list.length && (
            <div className="tHint">
              <MessagesSquare size={25} />
              <p>Your saved chats will appear here.</p>
            </div>
          )}
          {list.map((c) => (
            <div className={"tSession" + (active?.id === c.id ? " selected" : "")} key={c.id}>
              <button
                disabled={busy}
                className="tName"
                title={c.title}
                onClick={() => task(() => open(c.id))}
              >
                {c.title}
              </button>
              <button
                disabled={busy}
                aria-label={"Rename " + c.title}
                onClick={() => task(() => rename(c))}
              >
                <SquarePen size={15} />
              </button>
              <button
                disabled={busy}
                aria-label={"Delete " + c.title}
                onClick={() => task(() => remove(c))}
              >
                <Trash2 size={15} />
              </button>
            </div>
          ))}
        </div>
        <Link href="/assistant" className="textlink">
          <BookOpen size={16} />
          Catalog assistant
        </Link>
      </aside>
      <div className="tMain">
        <div className="tHead">
          <button className="tMobile" onClick={() => show(true)} aria-label="Chat history">
            <History size={21} />
          </button>
          <h1>NEXUS AI Tutor</h1>
          {initial.provider === "mock" ? (
            <span className="offline">{labels.mock}</span>
          ) : (
            <select
              aria-label="Tutor provider"
              disabled={busy}
              value={provider}
              onChange={(e) => select(e.target.value as keyof typeof labels)}
            >
              <option value="mock">{labels.mock}</option>
              <option value={initial.provider}>{labels[initial.provider]}</option>
            </select>
          )}
        </div>
        {lesson && (
          <Link href={"/courses/" + lesson.courseId + "/lessons/" + lesson.id} className="tLesson">
            <PlayCircle size={17} />
            {lesson.courseTitle ?? lesson.courseId} · {lesson.title}
          </Link>
        )}
        <div ref={feed} className="tFeed" aria-label="Conversation" tabIndex={0}>
          {!rows.length ? (
            <div className="tWelcome">
              <div className="tStar">
                <Stars size={31} />
              </div>
              <h2>{lesson ? "Let’s unpack this lesson" : "What would you like to learn?"}</h2>
              <p>Ask in English, Russian or Kazakh.</p>
              <div className="tIdeas">
                {ideas.map(({ icon: Icon, title, prompt }, i) => {
                  const topic =
                    lesson && i === 0 ? "Explain this lesson and give me one practice task." : prompt;
                  return (
                    <button
                      key={title}
                      disabled={busy}
                      onClick={() => {
                        input(topic);
                        box.current?.focus();
                      }}
                    >
                      <Icon size={20} />
                      <b>{lesson && i === 0 ? "Explain this lesson" : title}</b>
                      <span>{topic}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          ) : (
            rows.map(({ role, content }, i) =>
              role === "user" ? (
                <p key={i} className="tQuestion">
                  {content}
                </p>
              ) : (
                <div key={i} className="tAnswer">
                  <div className="row">
                    <Stars size={18} /> NEXUS Tutor
                  </div>
                  {pending && i === rows.length - 1 ? (
                    <div className="tTyping">{content}</div>
                  ) : (
                    <Markdown text={content} />
                  )}
                  {!pending && (
                    <div className="tTools">
                      <CopyButton text={content} />
                      {i === rows.length - 1 && (
                        <button disabled={busy} onClick={() => send(true)}>
                          <RotateCcw size={15} />
                          Regenerate
                        </button>
                      )}
                    </div>
                  )}
                </div>
              )
            )
          )}
          {busy && (
            <span className="tThinking" role="status">
              {pending ? "Writing…" : "Loading…"}
            </span>
          )}
        </div>
        <div className="tBottom">
          {error && (
            <p className="tError" role="alert">
              {error}
            </p>
          )}
          <form
            className="tForm"
            onSubmit={(e) => {
              e.preventDefault();
              void send();
            }}
          >
            <textarea
              ref={box}
              maxLength={2000}
              disabled={busy}
              aria-label="Message"
              placeholder="Ask your tutor…"
              value={pending ? "" : draft}
              onChange={(e) => input(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault();
                  void send();
                }
              }}
            />
            <div className="between">
              <select
                aria-label="Response language"
                value={language}
                disabled={busy}
                onChange={(e) => lang(e.target.value)}
              >
                <option value="auto">Auto language</option>
                <option value="en">English</option>
                <option value="ru">Русский</option>
                <option value="kk">Қазақша</option>
              </select>
              <div className="row">
                <small>{draft.length}/2000</small>
                <button className="btn" disabled={busy || !draft.trim()} aria-label="Send message">
                  <ArrowUp size={20} />
                </button>
              </div>
            </div>
          </form>
          <p className="tNote">
            {provider === "mock"
              ? "Offline examples only."
              : provider === "openai"
              ? "Paid OpenAI. Recent messages and lesson notes will be sent."
              : provider === "ollama"
              ? "Local model."
              : "Free cloud routing. Recent messages and lesson notes will be sent."}{" "}
            Never share credentials or personal data.
          </p>
        </div>
      </div>
    </section>
  );
}

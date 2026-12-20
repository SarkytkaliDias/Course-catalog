"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Heart, UsersRound } from "lucide-react";
import { request } from "@/lib/client";
import type { Course } from "@/lib/types";
export default function Live({ course, signed }: { course: Course; signed: boolean }) {
  const [likes, setLikes] = useState(course.likes),
    [count, setCount] = useState(course.enrolledCount);
  const [online, status] = useState(false),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  const router = useRouter(),
    id = course.id;
  useEffect(() => {
    if (!signed) return;
    let active = true,
      delay = 1000,
      ws: WebSocket | undefined,
      timer: ReturnType<typeof setTimeout>;
    const reconnect = () => {
      if (!active) return;
      status(false);
      timer = setTimeout(connect, delay);
      delay = Math.min(30000, delay * 2);
    };
    async function connect() {
      try {
        const { ticket } = await request<{ ticket: string }>("/ws/ticket");
        if (!active) return;
        ws = new WebSocket(
          (process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws") +
            "?ticket=" +
            encodeURIComponent(ticket)
        );
        ws.onopen = async () => {
          if (!active) return;
          delay = 1000;
          status(true);
          try {
            const c = await request<Course>("/courses/" + id, "GET");
            if (active) {
              setCount(c.enrolledCount);
              setLikes(c.likes);
            }
          } catch {
            if (active) ws?.close();
          }
        };
        ws.onmessage = (e) => {
          const event = JSON.parse(e.data);
          if (event.courseId !== id || !active) return;
          if (event.likes !== undefined) setLikes(event.likes);
          if (event.enrolled !== undefined) setCount(event.enrolled);
          if (event.type === "course.updated" || event.type === "course.deleted") router.refresh();
        };
        ws.onclose = reconnect;
      } catch {
        reconnect();
      }
    }
    void connect();
    return () => {
      active = false;
      clearTimeout(timer);
      ws?.close();
    };
  }, [id, signed, router]);
  async function like() {
    wait(true);
    fail("");
    try {
      const out = await request<Course>("/courses/" + id + "/like");
      setLikes(out.likes);
    } catch {
      fail("Couldn’t save your like. Retry.");
    } finally {
      wait(false);
    }
  }
  return (
    <div className="row live" aria-live="polite">
      {signed ? (
        <button className="btn subtle" disabled={busy} onClick={like}>
          <Heart size={17} />
          Like · {likes}
        </button>
      ) : (
        <Link href={"/login?next=/courses/" + id} className="btn subtle">
          <Heart size={17} />
          Like · {likes}
        </Link>
      )}
      <span className="row">
        <UsersRound size={17} />
        {count} enrolled
      </span>
      {signed && (
        <span className={online ? "online" : "muted"}>{online ? "● online" : "○ reconnecting…"}</span>
      )}
      {error && <span role="alert">{error}</span>}
    </div>
  );
}

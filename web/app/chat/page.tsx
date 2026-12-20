import { verifySession, read, backend } from "@/lib/dal";
import Tutor, { type Library } from "@/components/Tutor";
import type { Lesson } from "@/lib/types";
import Link from "next/link";
import "./tutor.css";
export const metadata = { title: "NEXUS AI Tutor · NEXUS Academy" };
export default async function ChatPage({
  searchParams,
}: {
  searchParams: Promise<{ lesson?: string }>;
}) {
  const { lesson } = await searchParams;
  const valid = lesson && /^\d{1,10}$/.test(lesson);
  const user = await verifySession("/chat" + (valid ? "?lesson=" + lesson : ""));
  const data = await read<Library>("/chats");
  let context: Lesson | null = null;
  if (lesson) {
    const result = valid ? await backend("/lessons/" + lesson) : null;
    if (!result?.ok)
      return (
        <div className="panel stack">
          <h1>Lesson unavailable</h1>
          <p>Check your enrollment or choose another lesson.</p>
          <Link className="textlink" href="/chat">
            Open Tutor without a lesson
          </Link>
        </div>
      );
    const row: Lesson = await result.json();
    const course = await read<{ title: string }>("/courses/" + row.courseId);
    context = { ...row, courseTitle: course.title };
  }
  return <Tutor key={user.id + "-" + lesson} initial={data} context={context} />;
}

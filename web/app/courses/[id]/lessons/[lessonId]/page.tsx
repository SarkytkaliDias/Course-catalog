import Link from "next/link";
import { notFound } from "next/navigation";
import { verifySession, read, slug, myEnrollment } from "@/lib/dal";
import type { Course, Lesson, Progress } from "@/lib/types";
import { Complete, Enrollment } from "@/components/Actions";
import Player from "@/components/Player";

export default async function Watch({ params }: { params: Promise<{ id: string; lessonId: string }> }) {
  const { id, lessonId } = await params;
  if (!/^\d+$/.test(lessonId)) notFound();
  const path = "/courses/" + slug(id),
    url = path + "/lessons/",
    lid = Number(lessonId);
  const user = await verifySession(url + lessonId);
  const [c, rows, enrolled] = await Promise.all([
    read<Course>(path),
    read<Lesson[]>(path + "/lessons"),
    myEnrollment(user, id),
  ]);
  const i = rows.findIndex((x) => x.id === lid);
  if (i < 0) notFound();
  if (!enrolled && !rows[i].isPreview && user.role === "student")
    return (
      <section className="panel stack">
        <h1>Enrollment required</h1>
        <p>Join {c.title} to watch this lesson.</p>
        <Enrollment sid={Number(user.studentId)} id={id} />
      </section>
    );
  const [l, p, position] = await Promise.all([
    read<Lesson>("/lessons/" + lid),
    enrolled ? read<Progress>(path + "/progress") : null,
    enrolled ? read<{ positionSeconds: number }>("/lessons/" + lid + "/position") : null,
  ]);
  return (
    <article className="watch stack">
      <Link className="crumb" href={path}>
        ← {c.title}
      </Link>
      <div className="between">
        <h1>{l.title}</h1>
        <span className="muted">
          Lesson {i + 1} / {rows.length}
        </span>
      </div>
      {l.hasVideo ? (
        <Player
          key={lid}
          id={lid}
          save={!!enrolled}
          start={position?.positionSeconds ?? 0}
          duration={l.durationSeconds}
        />
      ) : (
        <p>No video yet. Upload one in the admin panel.</p>
      )}
      <div className="between">
        {i > 0 && (
          <Link className="btn subtle" href={url + rows[i - 1].id}>
            ← Previous
          </Link>
        )}
        {p ? (
          <Complete key={lid} id={lid} initial={p.completedLessonIds.includes(lid)} />
        ) : user.studentId ? (
          <Enrollment sid={user.studentId} id={id} />
        ) : null}
        {rows[i + 1] ? (
          <Link className="btn subtle" href={url + rows[i + 1].id}>
            Next lesson →
          </Link>
        ) : (
          <Link className="textlink" href={path}>
            Back to course
          </Link>
        )}
      </div>
      <div className="between">
        <h2>Lesson notes</h2>
        <Link className="btn" href={"/chat?lesson=" + lid}>
          Ask AI Tutor
        </Link>
      </div>
      <p>{l.description}</p>
      {!!l.resources?.length && (
        <section className="panel stack">
          <h2>Additional materials</h2>
          {l.resources.map((r, n) => (
            <a key={r} className="textlink" href={r} target="_blank" rel="noopener noreferrer nofollow">
              Resource {n + 1} · {new URL(r).hostname} ↗
            </a>
          ))}
        </section>
      )}
    </article>
  );
}

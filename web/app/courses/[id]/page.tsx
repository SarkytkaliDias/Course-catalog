import { CircleCheck, LockKeyhole, PlayCircle, ArrowRight } from "lucide-react";
import Link from "next/link";
import { current, read, slug, myEnrollment, favorites } from "@/lib/dal";
import { clock, type Course, type Lesson, type Progress, type Hit } from "@/lib/types";
import { CertificateRow } from "@/components/Certificates";
import type { Receipt } from "@/lib/types";
import Live from "@/components/Live";
import { Cover, Meter } from "@/components/Cards";
import { Favorite, Enrollment } from "@/components/Actions";

export default async function Detail({ params }: { params: Promise<{ id: string }> }) {
  const id = slug((await params).id),
    path = "/courses/" + id;
  const u = await current();
  const [c, lessons, entry, saved, similar, receipts] = await Promise.all([
    read<Course>(path),
    read<Lesson[]>(path + "/lessons"),
    myEnrollment(u, id),
    favorites(u),
    read<Hit[]>(path + "/similar?limit=4"),
    u?.role === "student" ? read<Receipt[]>("/account/certificates?course_id=" + id) : [],
  ]);
  const p = entry ? await read<Progress>(path + "/progress") : null;
  const target = p?.resumeLessonId || p?.nextLessonId || lessons.find((l) => l.hasVideo !== false)?.id;
  return (
    <>
      <Link className="crumb" href="/courses">
        ← Course catalog
      </Link>
      <div className="detail">
        <article className="stack">
          <div className="row tiny">
            <span className={"level " + c.level}>{c.level}</span>
            {c.credits} credits · {c.isElective ? "Elective" : "Required"}
          </div>
          <h1>{c.title}</h1>
          <p>{c.description}</p>
          <Live course={c} signed={!!u} />
          <div className="row">
            {u?.studentId ? (
              <Enrollment id={id} sid={u.studentId} eid={entry?.id} />
            ) : u ? (
              <Link className="btn" href={"/admin/courses/" + id + "/lessons"}>
                Manage lessons
              </Link>
            ) : (
              <Link className="btn" href={"/login?next=" + path}>
                Enroll
              </Link>
            )}
            {u?.role === "student" && <Favorite id={id} saved={saved.some((x) => x.id === id)} />}
          </div>
        </article>
        <Cover id={id} />
      </div>
      <div className="columns">
        <section>
          <div className="between">
            <h2>Course lessons</h2>
            <span className="muted">
              {c.lessonsCount} lessons · {clock(c.durationSeconds)}
            </span>
          </div>
          {p && (
            <div className="between study">
              <Meter p={p} />
              {target && (
                <Link className="btn" href={path + "/lessons/" + target}>
                  {p.completedLessons || p.positionSeconds ? "Continue" : "Start"}{" "}
                  <ArrowRight size={16} />
                </Link>
              )}
            </div>
          )}
          {receipts[0] && <CertificateRow item={receipts[0]} compact />}
          {!lessons.length && (
            <p className="panel">Lessons haven’t been published yet. Explore a similar course below.</p>
          )}
          <ol className="list">
            {lessons.map((l, i) => {
              const done = p?.completedLessonIds.includes(l.id),
                open = !!entry || u?.role === "admin" || (!!u && l.isPreview);
              return (
                <li key={l.id}>
                  <Link className="lesson" href={path + "/lessons/" + l.id}>
                    <span>{String(i + 1).padStart(2, "0")}</span>
                    <b>{l.title}</b>
                    {l.hasVideo === false ? <small>Draft</small> : l.isPreview && <small>Preview</small>}
                    <span>{clock(l.durationSeconds)}</span>
                    {done ? (
                      <CircleCheck className="online" aria-label="Completed" />
                    ) : open ? (
                      <PlayCircle aria-label="Play" />
                    ) : (
                      <LockKeyhole aria-label="Locked" />
                    )}
                  </Link>
                </li>
              );
            })}
          </ol>
        </section>
        <aside>
          <h2>Similar courses</h2>
          <div className="list">
            {similar.map((s) => (
              <Link className="related" key={s.courseId} href={"/courses/" + s.courseId}>
                <Cover id={s.courseId} />
                <b>{s.title}</b>
              </Link>
            ))}
            {!similar.length && (
              <Link className="textlink" href="/courses">
                Explore the catalog →
              </Link>
            )}
          </div>
        </aside>
      </div>
    </>
  );
}

import Link from "next/link";
import { read, verifySession } from "@/lib/dal";
import { type Progress, clock } from "@/lib/types";
import { Empty, Cover, Meter } from "@/components/Cards";
import { Enrollment } from "@/components/Actions";

const query = `query MyCourses($id: ID!) {
 student(id:$id){name enrollments{id enrolledAt course{id title credits level}
 progress{completedLessons totalLessons percent nextLessonId resumeLessonId positionSeconds}}}
}`;
type Result = {
  data: {
    student: {
      name: string;
      enrollments: {
        id: string;
        enrolledAt: string;
        course: { id: string; title: string; level: string; credits: number };
        progress: Progress;
      }[];
    };
  };
  errors?: unknown;
};
export default async function MyCourses() {
  const user = await verifySession("/my-courses");
  if (!user.studentId)
    return (
      <div className="panel stack">
        <h1>Administrator workspace</h1>
        <Link className="btn" href="/admin/courses">
          Manage courses
        </Link>
      </div>
    );
  const result = await read<Result>("/graphql", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, variables: { id: String(user.studentId) } }),
  });
  if (result.errors || !result.data.student) throw Error("Couldn’t load courses");
  const { name, enrollments } = result.data.student;
  return (
    <>
      <div className="title">
        <span className="kicker">{name}</span>
        <h1>My courses</h1>
      </div>
      {!enrollments.length && <Empty text="Enroll in your first course to start learning." />}
      {enrollments.map(({ id, enrolledAt, course: c, progress: p }) => {
        const path = "/courses/" + c.id,
          lesson = p.resumeLessonId || p.nextLessonId;
        return (
          <article key={id} className="panel learning">
            <Cover id={c.id} />
            <div className="stack">
              <span className="muted tiny">
                Enrolled {new Date(enrolledAt).toISOString().slice(0, 10)} · {c.credits} credits
              </span>
              <h2>
                <Link href={path}>{c.title}</Link>
              </h2>
              <Meter p={p} />
              <div className="row">
                <Link className="btn" href={lesson ? path + "/lessons/" + lesson : path}>
                  Continue{p.positionSeconds ? " · " + clock(p.positionSeconds) : ""} →
                </Link>
                <Enrollment id={c.id} sid={Number(user.studentId)} eid={id} />
              </div>
            </div>
          </article>
        );
      })}
    </>
  );
}

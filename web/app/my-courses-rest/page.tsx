import Link from "next/link";
import { all, verifySession } from "@/lib/dal";
import { Empty } from "@/components/Cards";
export default async function MyRest() {
  const user = await verifySession("/my-courses-rest");
  const items = user.studentId
    ? await all<{ id: number; courseId: string; courseTitle: string }>(
        "/students/" + user.studentId + "/enrollments"
      )
    : [];
  return (
    <div className="stack">
      <h1>My enrollments</h1>
      {items.length ? (
        items.map((c) => (
          <Link key={c.id} className="textlink" href={"/courses/" + c.courseId}>
            {c.courseTitle}
          </Link>
        ))
      ) : (
        <Empty />
      )}
    </div>
  );
}

import { all, verifySession } from "@/lib/dal";
import type { Course } from "@/lib/types";
import { Denied } from "@/components/Denied";
import Link from "next/link";
import Admin from "@/components/Admin";
export default async function Dashboard() {
  const u = await verifySession("/admin/courses");
  if (u.role !== "admin") return <Denied />;
  const courses = await all<Course>("/courses");
  return (
    <>
      <span className="kicker">Admin dashboard</span>
      <div className="between">
        <h1>Manage courses</h1>
        <Link className="btn subtle" href="/admin/certificates">
          Manage certificates
        </Link>
      </div>
      <div className="stats">
        {[
          ["Courses", courses.length],
          ["Published lessons", courses.reduce((n, c) => n + c.lessonsCount, 0)],
          ["Enrollments", courses.reduce((n, c) => n + c.enrolledCount, 0)],
        ].map(([k, v]) => (
          <div key={k} className="panel">
            <span>{k}</span>
            <strong>{v}</strong>
          </div>
        ))}
      </div>
      <Admin courses={courses} />
    </>
  );
}

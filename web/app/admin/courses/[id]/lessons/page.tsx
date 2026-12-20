import Link from "next/link";
import { read, verifySession, slug } from "@/lib/dal";
import type { Course, Lesson } from "@/lib/types";
import { Denied } from "@/components/Denied";
import Admin from "@/components/Admin";
export default async function Lessons({ params }: { params: Promise<{ id: string }> }) {
  const cid = slug((await params).id),
    user = await verifySession("/admin/courses/" + cid + "/lessons");
  if (user.role !== "admin") return <Denied />;
  const course = await read<Course>("/courses/" + cid);
  const lessons = await read<Lesson[]>("/courses/" + cid + "/lessons");
  return (
    <>
      <Link href="/admin/courses" className="crumb">
        ← Manage courses
      </Link>
      <h1>{course.title}</h1>
      <Admin lessons={lessons} cid={cid} cap={Number(process.env.MAX_VIDEO_MB || 50)} />
    </>
  );
}

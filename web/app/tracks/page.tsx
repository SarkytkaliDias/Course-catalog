import Link from "next/link";
import { Cards, Empty } from "@/components/Cards";
import { all, current, favorites } from "@/lib/dal";
import { tracks } from "@/lib/art";
import type { Course } from "@/lib/types";
export const metadata = { title: "Creative & technology collection · NEXUS Academy" };
const groups: [string, number[]][] = [
  ["Animation & illustration", [0, 3, 4]],
  ["Film & moving image", [1, 2, 6]],
  ["Development & AI", [5, 7, 8]],
  ["Security", [9]],
];
export default async function Tracks() {
  const [courses, user] = await Promise.all([all<Course>("/courses"), current()]);
  const saved = user?.role === "student" ? (await favorites(user)).map((c) => c.id) : undefined;
  const lookup = new Map(courses.map((c) => [c.id, c]));
  return (
    <div className="collections">
      <Link className="crumb" href="/courses">
        ← All courses
      </Link>
      <h1>Creative &amp; technology collection</h1>
      {groups.map(([label, indices]) => {
        const rows = indices.flatMap((n) => lookup.get(tracks[n]) ?? []);
        return rows.length ? (
          <section key={label}>
            <h2>{label}</h2>
            <Cards rows={rows} saved={saved} />
          </section>
        ) : null;
      })}
      {!tracks.some((id) => lookup.has(id)) && (
        <Empty text="This collection has no published courses yet." />
      )}
    </div>
  );
}

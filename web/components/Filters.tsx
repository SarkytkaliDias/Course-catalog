"use client";
import { useRouter } from "next/navigation";
import { useTransition } from "react";
import { SlidersHorizontal } from "lucide-react";
export default function Filters({ values }: { values: Record<string, string> }) {
  const router = useRouter(),
    [pending, start] = useTransition();
  function change(k: string, v: string) {
    const q = new URLSearchParams(values);
    if (!v) q.delete(k);
    else q.set(k, v);
    q.delete("page");
    start(() => router.push("/courses?" + q, { scroll: false }));
  }
  return (
    <div className="filters row">
      <SlidersHorizontal size={19} />
      <label>
        Level
        <select
          aria-label="Level"
          value={values.level || ""}
          onChange={(e) => change("level", e.target.value)}
        >
          <option value="">All levels</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
      </label>
      <label>
        Type
        <select
          aria-label="Type"
          value={values.is_elective || ""}
          onChange={(e) => change("is_elective", e.target.value)}
        >
          <option value="">All courses</option>
          <option value="true">Electives</option>
          <option value="false">Required</option>
        </select>
      </label>
      <label className="push">
        Sort by
        <select
          aria-label="Sort by"
          value={values.sort || "popular"}
          onChange={(e) => change("sort", e.target.value)}
        >
          <option value="popular">Most popular</option>
          <option value="title">Title A–Z</option>
        </select>
      </label>
      <label>
        Per page
        <select
          aria-label="Per page"
          value={values.page_size || "9"}
          onChange={(e) => change("page_size", e.target.value)}
        >
          {[6, 9, 12, 24, 50, 100].map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
      </label>
      {pending && <span role="status">Filtering…</span>}
    </div>
  );
}

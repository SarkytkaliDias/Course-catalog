import Link from "next/link";
import { Cards, Empty } from "@/components/Cards";
import { backend, current, favorites } from "@/lib/dal";
import Filters from "@/components/Filters";
import type { Course } from "@/lib/types";
export default async function Catalog({
  searchParams,
}: {
  searchParams: Promise<Record<string, string>>;
}) {
  const query = await searchParams;
  const values: Record<string, string> = {};
  for (const k of ["level", "is_elective", "sort", "page", "page_size"])
    if (query[k]) values[k] = String(query[k]);
  values.page_size ??= "9";
  const page = Number(values.page ?? 1);
  const r = await backend("/courses?" + new URLSearchParams(values), {}, false);
  if (r.status === 422) return <Empty text="Check your filter values." />;
  if (!r.ok) throw Error("Catalog unavailable");
  const rows: Course[] = await r.json();
  const total = Number(r.headers.get("x-total-count"));
  const pages = Math.ceil(total / Number(values.page_size));
  const user = await current();
  const href = (p: number) => "/courses?" + new URLSearchParams({ ...values, page: String(p) });
  return (
    <>
      <div className="between title">
        <h1>Course catalog</h1>
        <span className="muted">
          {total} {total === 1 ? "course" : "courses"}
        </span>
      </div>
      <div className="trackLink">
        <Link href="/tracks">
          Explore the creative &amp; technology collection <span aria-hidden>↗</span>
        </Link>
      </div>
      <Filters values={values} />
      <Cards
        rows={rows}
        saved={user?.role === "student" ? (await favorites(user)).map((c) => c.id) : undefined}
      />
      {pages > 1 && (
        <nav aria-label="Catalog pages" className="pagination row">
          {page > 1 && (
            <Link className="btn subtle" href={href(page - 1)}>
              ← Previous
            </Link>
          )}
          <span>
            Page {page} of {pages}
          </span>
          {page < pages && (
            <Link className="btn subtle" href={href(page + 1)}>
              Next →
            </Link>
          )}
        </nav>
      )}
    </>
  );
}

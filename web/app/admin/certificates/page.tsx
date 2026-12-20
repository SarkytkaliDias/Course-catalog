import Link from "next/link";
import { backend, verifySession } from "@/lib/dal";
import { Denied } from "@/components/Denied";
import { CertificateRow } from "@/components/Certificates";
import type { Receipt } from "@/lib/types";

export default async function Certificates({
  searchParams,
}: {
  searchParams: Promise<{ page?: string }>;
}) {
  const user = await verifySession("/admin/certificates");
  if (user.role !== "admin") return <Denied />;
  const n = Number((await searchParams).page);
  const page = Number.isInteger(n) && n > 0 && n < 2147483648 ? n : 1;
  const response = await backend("/admin/certificates?page=" + page + "&page_size=20");
  if (!response.ok) throw Error("Certificate service unavailable");
  const rows: Receipt[] = await response.json();
  const total = Number(response.headers.get("x-total-count"));
  return (
    <section className="stack">
      <Link className="crumb" href="/admin/courses">
        ← Manage courses
      </Link>
      <h1>Issued certificates</h1>
      <p>Revoking a certificate permanently disables verification and new PDF downloads.</p>
      <div className="panel">
        {rows.length ? (
          rows.map((row) => <CertificateRow key={row.code} item={row} admin />)
        ) : (
          <p>No certificates on this page.</p>
        )}
      </div>
      <div className="row">
        {page > 1 && (
          <Link href={"?page=" + (page - 1)} className="btn subtle">
            Previous
          </Link>
        )}
        <span className="muted">{total} issued</span>
        {page * 20 < total && (
          <Link href={"?page=" + (page + 1)} className="btn subtle">
            Next
          </Link>
        )}
      </div>
    </section>
  );
}

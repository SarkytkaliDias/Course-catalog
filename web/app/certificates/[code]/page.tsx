import { notFound } from "next/navigation";
import { BadgeCheck } from "lucide-react";
import { backend } from "@/lib/dal";
import type { Proof } from "@/lib/types";
import "./proof.css";
export const metadata = {
  title: "Certificate verification · NEXUS Academy",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};
export default async function Verification({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  if (!/^[a-zA-Z0-9_-]{22}$/.test(code)) notFound();
  const response = await backend("/certificates/" + code, {}, false);
  if (response.status === 404) notFound();
  if (!response.ok) throw Error("Certificate service unavailable");
  const info: Proof = await response.json();
  return (
    <section className="proofCard panel">
      <div className="proofBadge">
        <BadgeCheck size={36} />
      </div>
      <div className="kicker">Verified by NEXUS Academy</div>
      <h1>Certificate of completion</h1>
      <dl>
        <div>
          <dt>Awarded to</dt>
          <dd>{info.studentName}</dd>
        </div>
        <div>
          <dt>Course</dt>
          <dd>{info.courseTitle}</dd>
        </div>
        <div>
          <dt>Issued on</dt>
          <dd>
            <time dateTime={info.issuedOn}>
              {new Date(info.issuedOn + "T00:00:00Z").toLocaleDateString("en-GB", {
                dateStyle: "long",
                timeZone: "UTC",
              })}
            </time>
          </dd>
        </div>
      </dl>
    </section>
  );
}

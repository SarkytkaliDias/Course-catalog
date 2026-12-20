"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Award, Download, ExternalLink, ShieldOff } from "lucide-react";
import type { Receipt } from "@/lib/types";
import { reason } from "@/lib/types";
import { request } from "@/lib/client";
import "./certificates.css";

export function CertificateRow({
  item,
  admin = false,
  compact = false,
}: {
  item: Receipt;
  admin?: boolean;
  compact?: boolean;
}) {
  const [busy, set] = useState(false),
    [error, fail] = useState(""),
    [revoked, mark] = useState(item.revoked);
  const router = useRouter();
  const path = "/certificates/" + item.code;
  async function revoke() {
    if (
      !confirm(
        "Revoke this certificate for " +
          item.studentName +
          "? The public link and PDF will stop working. This is permanent."
      )
    )
      return;
    set(true);
    fail("");
    try {
      await request(path, "DELETE");
      mark(true);
      router.refresh();
    } catch (e) {
      fail(reason(e));
    } finally {
      set(false);
    }
  }
  return (
    <article className={"certEntry" + (compact ? " compactCert" : "")}>
      <div className="certMeta">
        <span className="certEmblem">
          <Award size={24} />
        </span>
        <div>
          <h3>{compact ? "Certificate of completion" : item.courseTitle}</h3>
          <p>
            {item.studentName} ·{" "}
            <time dateTime={item.issuedOn}>
              {new Date(item.issuedOn + "T00:00:00Z").toLocaleDateString("en-GB", {
                day: "numeric",
                month: "short",
                year: "numeric",
                timeZone: "UTC",
              })}
            </time>
          </p>
          {admin && <code>{item.code}</code>}
        </div>
      </div>
      <div className="certActions">
        {revoked ? (
          <span className="revokedMark">Revoked</span>
        ) : (
          <>
            <Link className="textlink" href={path} prefetch={false}>
              Verify <ExternalLink size={14} />
            </Link>
            {admin ? (
              <button type="button" className="btn danger" disabled={busy} onClick={revoke}>
                <ShieldOff size={16} />
                {busy ? "Revoking…" : "Revoke"}
              </button>
            ) : (
              <a className="btn subtle" href={"/api" + path + "/pdf"} download>
                <Download size={16} />
                Download PDF
              </a>
            )}
          </>
        )}
      </div>
      {error && <p role="alert">{error}</p>}
    </article>
  );
}

"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Bookmark, Check, Plus } from "lucide-react";
import { request } from "@/lib/client";
import { reason } from "@/lib/types";

export function Favorite({ id, saved }: { id: string; saved: boolean }) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const router = useRouter();
  return (
    <>
      <button
        className="save"
        disabled={busy}
        aria-label={saved ? "Remove from favorites" : "Add to favorites"}
        aria-pressed={saved}
        onClick={async () => {
          setBusy(true);
          setError("");
          try {
            await request("/favorites/" + id, saved ? "DELETE" : "PUT");
            router.refresh();
          } catch (e) {
            setError(reason(e));
          } finally {
            setBusy(false);
          }
        }}
      >
        <Bookmark size={18} fill={saved ? "currentColor" : "none"} />
      </button>
      {error && <span role="alert">{error}</span>}
    </>
  );
}
export function Enrollment({ id, sid, eid }: { id: string; sid: number; eid?: number | string }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function submit() {
    if (eid && !confirm("Cancel your enrollment? Your progress will be kept.")) return;
    setBusy(true);
    setError("");
    try {
      if (eid) await request("/enrollments/" + eid, "DELETE");
      else await request("/enrollments", "POST", { courseId: id, studentId: sid });
      router.refresh();
    } catch (e) {
      setError(reason(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <button type="button" disabled={busy} className={eid ? "btn subtle" : "btn"} onClick={submit}>
        {!eid && <Plus size={17} />}
        {busy ? "Saving…" : eid ? "Cancel enrollment" : "Enroll"}
      </button>
      {error && <span role="alert">{error}</span>}
    </>
  );
}
export function Complete({ id, initial }: { id: number; initial: boolean }) {
  const [done, set] = useState(initial),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const router = useRouter();
  return (
    <>
      <button
        className={done ? "btn dark" : "btn"}
        disabled={busy}
        aria-pressed={done}
        onClick={async () => {
          setBusy(true);
          setError("");
          try {
            await request("/lessons/" + id + "/progress", "PUT", { completed: !done });
            set(!done);
            router.refresh();
          } catch (e) {
            setError(reason(e));
          } finally {
            setBusy(false);
          }
        }}
      >
        <Check size={18} />
        {busy ? "Saving…" : done ? "Completed" : "Mark completed"}
      </button>
      {error && <span role="alert">{error}</span>}
    </>
  );
}

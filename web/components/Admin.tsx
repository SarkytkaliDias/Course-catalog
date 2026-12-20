"use client";
import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Plus, Trash2, Pencil } from "lucide-react";
import { clock, reason, type Course, type Lesson, type Issue } from "@/lib/types";
import { request, RequestError } from "@/lib/client";

type Props = { courses?: Course[]; lessons?: Lesson[]; cid?: string; cap?: number };
export default function Admin({ courses, lessons, cid, cap }: Props) {
  const [editing, edit] = useState<Course | Lesson | null | undefined>(undefined);
  const [target, upload] = useState<number | null>(null),
    [busy, setBusy] = useState(false);
  const [error, fail] = useState(""),
    [fields, issues] = useState<Issue[]>([]);
  const router = useRouter(),
    noun = cid ? "lesson" : "course";
  const lesson = editing && "durationSeconds" in editing && "position" in editing ? editing : undefined;
  const course = editing && "credits" in editing ? editing : undefined;
  function reset() {
    fail("");
    issues([]);
    edit(undefined);
    upload(null);
  }
  function focusForm() {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  async function task(fn: () => Promise<void>) {
    setBusy(true);
    fail("");
    issues([]);
    try {
      await fn();
      router.refresh();
    } catch (e) {
      fail(reason(e));
      if (e instanceof RequestError)
        issues(
          e.message === "Course id taken"
            ? [{ field: "id", message: "This ID is already taken." }]
            : e.issues
        );
      focusForm();
    } finally {
      setBusy(false);
    }
  }
  function issue(k: string) {
    return fields
      .filter((e) => e.field === k)
      .map((e, i) => (
        <small key={i} role="alert">
          {e.message}
        </small>
      ));
  }
  function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const text = (k: string) => String(data.get(k) ?? "").trim();
    void task(async () => {
      const base = { title: text("title"), description: text("description") };
      if (cid) {
        const seconds = Number(text("minutes")) * 60 + Number(text("seconds"));
        if (seconds < 1 || seconds > 21600)
          throw new RequestError("Invalid duration", [
            { field: "durationSeconds", message: "Choose 1 second to 6 hours." },
          ]);
        const result = await request<Lesson>(
          lesson ? "/lessons/" + lesson.id : "/courses/" + cid + "/lessons",
          lesson ? "PUT" : "POST",
          {
            ...base,
            durationSeconds: seconds,
            resources: text("resources")
              .split(/\r?\n/)
              .map((v) => v.trim())
              .filter(Boolean),
            isPreview: data.has("isPreview"),
            position: text("position") ? Number(text("position")) : undefined,
          }
        );
        reset();
        if (!lesson) upload(result.id);
      } else {
        await request(course ? "/courses/" + course.id : "/courses", course ? "PUT" : "POST", {
          ...base,
          ...(!course ? { id: text("id") } : {}),
          credits: Number(text("credits")),
          level: text("level"),
          isElective: data.has("isElective"),
        });
        reset();
      }
    });
  }
  function remove(row: Course | Lesson) {
    if (!confirm("Delete " + row.title + " and its videos? This cannot be undone.")) return;
    void task(async () => {
      await request((cid ? "/lessons/" : "/courses/") + row.id, "DELETE");
      reset();
    });
  }
  function video(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const file = new FormData(e.currentTarget).get("file");
    if (!(file instanceof File) || !file.size) {
      fail("Select a non-empty file.");
      return;
    }
    if (file.size > Number(cap) * 1024 * 1024) {
      fail("File exceeds " + cap + " MiB.");
      return;
    }
    void task(async () => {
      await request("/lessons/" + target + "/video", "PUT", file);
      reset();
    });
  }
  const rows = lessons || courses || [];
  return (
    <div className="admin stack">
      <div className="between">
        <h2>{cid ? "Lessons" : "Catalog"}</h2>
        <button
          className="btn"
          disabled={busy}
          onClick={() => {
            reset();
            edit(null);
            focusForm();
          }}
        >
          <Plus size={17} />
          New {noun}
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {editing !== undefined && (
        <form className="panel stack" onSubmit={save} key={editing?.id ?? "new"}>
          <h2>
            {editing ? "Edit" : "Create"} {noun}
          </h2>
          {!cid && !course && (
            <label>
              Course ID
              <input
                name="id"
                required
                pattern="[a-z0-9]+(-[a-z0-9]+)*"
                maxLength={64}
                placeholder="web-design"
                autoComplete="off"
              />
              {issue("id")}
            </label>
          )}
          <label>
            Title
            <input
              name="title"
              autoComplete="off"
              required
              minLength={3}
              maxLength={120}
              defaultValue={editing?.title}
            />
            {issue("title")}
          </label>
          <label>
            Description
            <textarea name="description" rows={3} maxLength={2000} defaultValue={editing?.description} />
            {issue("description")}
          </label>
          {cid ? (
            <>
              <div className="fields">
                <label>
                  Minutes
                  <input
                    name="minutes"
                    type="number"
                    min={0}
                    max={360}
                    required
                    defaultValue={Math.floor((lesson?.durationSeconds || 0) / 60)}
                  />
                </label>
                <label>
                  Seconds
                  <input
                    name="seconds"
                    type="number"
                    min={0}
                    max={59}
                    required
                    defaultValue={(lesson?.durationSeconds || 8) % 60}
                  />
                </label>
                <label>
                  Position
                  <input
                    name="position"
                    type="number"
                    min={1}
                    max={2147483647}
                    placeholder="Last"
                    defaultValue={lesson?.position}
                  />
                  {issue("position")}
                </label>
              </div>
              {issue("durationSeconds")}
              <label>
                Additional materials
                <textarea
                  name="resources"
                  rows={3}
                  maxLength={2564}
                  defaultValue={lesson?.resources?.join("\n")}
                  placeholder="https://www.youtube.com/watch?v=…"
                />
                <small>
                  Up to 5 HTTPS links, one per line. YouTube, Vimeo and approved learning sites. Remove
                  tracking parameters.
                </small>
                {issue("resources")}
              </label>
              <label className="check">
                <input type="checkbox" name="isPreview" defaultChecked={lesson?.isPreview} />
                Allow signed-in previews
              </label>
            </>
          ) : (
            <>
              <div className="fields">
                <label>
                  Credits
                  <input
                    name="credits"
                    type="number"
                    required
                    min={1}
                    max={2147483647}
                    defaultValue={course?.credits ?? 3}
                  />
                  {issue("credits")}
                </label>
                <label>
                  Level
                  <select name="level" defaultValue={course?.level}>
                    <option>beginner</option>
                    <option>intermediate</option>
                    <option>advanced</option>
                  </select>
                  {issue("level")}
                </label>
              </div>
              <label className="check">
                <input type="checkbox" name="isElective" defaultChecked={course?.isElective} />
                Elective
              </label>
            </>
          )}
          <div className="row">
            <button className="btn" disabled={busy}>
              {busy ? "Saving…" : "Save " + noun}
            </button>
            <button type="button" className="btn subtle" disabled={busy} onClick={reset}>
              Cancel
            </button>
          </div>
        </form>
      )}
      {target !== null && (
        <form className="panel stack" onSubmit={video} key={target}>
          <label>
            Video file · MP4 or WebM · Up to {cap} MiB
            <input type="file" required name="file" accept=".mp4,.webm,video/mp4,video/webm" />
          </label>
          {error && <small role="alert">{error}</small>}
          <div className="row">
            <button className="btn" disabled={busy}>
              {busy ? "Uploading…" : "Upload video"}
            </button>
            <button type="button" className="btn subtle" onClick={reset} disabled={busy}>
              Close
            </button>
          </div>
          {busy && <progress aria-label="Uploading video" />}
        </form>
      )}
      {rows.length ? (
        <table>
          <thead>
            <tr>
              <th>{cid ? "Order · Lesson" : "Course"}</th>
              <th>{cid ? "Video" : "Level"}</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <td>
                  {"position" in row ? row.position + ". " : ""}
                  <b>{row.title}</b>
                  <small>
                    {"position" in row
                      ? clock(row.durationSeconds) + (row.isPreview ? " · Preview" : "")
                      : row.credits + " credits · " + row.enrolledCount + " enrolled"}
                  </small>
                </td>
                <td>
                  {"position" in row
                    ? row.videoSize
                      ? row.videoType + " · " + (row.videoSize / 1024).toFixed(1) + " KiB"
                      : "No video · Draft"
                    : row.level}
                </td>
                <td>
                  <div className="row">
                    {"position" in row ? (
                      <button
                        className="btn subtle"
                        disabled={busy}
                        onClick={() => {
                          reset();
                          upload(row.id);
                          focusForm();
                        }}
                      >
                        {row.hasVideo ? "Replace video" : "Upload video"}
                      </button>
                    ) : (
                      <Link className="btn subtle" href={"/admin/courses/" + row.id + "/lessons"}>
                        Lessons
                      </Link>
                    )}
                    <button
                      className="btn subtle"
                      disabled={busy}
                      onClick={() => {
                        reset();
                        focusForm();
                        void task(async () =>
                          edit(
                            "position" in row ? await request<Lesson>("/lessons/" + row.id, "GET") : row
                          )
                        );
                      }}
                    >
                      <Pencil size={15} />
                      Edit
                    </button>
                    <button
                      className="btn danger"
                      aria-label={"Delete " + row.title}
                      disabled={busy}
                      onClick={() => remove(row)}
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <p>Create your first {noun} using the button above.</p>
      )}
    </div>
  );
}

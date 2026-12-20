"use client";
import { useState, useRef } from "react";
import { Camera, LockKeyhole, Pencil, UploadCloud, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { request, RequestError } from "@/lib/client";
import { reason, type Profile, type User, type Issue } from "@/lib/types";
import { Avatar, animals } from "./Avatar";

const headings = { details: "Edit profile", photo: "Change avatar", security: "Change password" };
type View = keyof typeof headings;
export default function ProfileCard({ user, data }: { user: User; data: Profile }) {
  const modal = useRef<HTMLDialogElement>(null);
  const router = useRouter();
  const [view, mode] = useState<View>("details"),
    [busy, setBusy] = useState(false);
  const [error, fail] = useState(""),
    [issues, fields] = useState<Issue[]>([]),
    [status, note] = useState("");
  const [choice, choose] = useState(data.avatar),
    [file, upload] = useState<File | null>(null);
  const [bio, describe] = useState(data.bio);
  const [serial, reset] = useState(0);
  function open(tab: View) {
    fail("");
    note("");
    fields([]);
    upload(null);
    choose(data.avatar);
    describe(data.bio);
    mode(tab);
    reset((n) => n + 1);
    modal.current?.showModal();
  }
  function issue(name: string) {
    const err = issues.find((i) => i.field === name);
    return err ? (
      <span className="acctError" role="alert">
        {err.message}
      </span>
    ) : null;
  }
  async function submit(form: FormData) {
    if (busy) return;
    fail("");
    fields([]);
    setBusy(true);
    const text = (k: string) => String(form.get(k) ?? "");
    try {
      if (view === "security") {
        if (text("confirm") !== text("newPassword")) {
          fields([{ field: "confirm", message: "Passwords do not match." }]);
          return;
        }
        await request("/account/password", "PUT", {
          currentPassword: text("currentPassword"),
          newPassword: text("newPassword"),
        });
        window.location.assign(new URL("/login?next=/account", window.location.origin));
        return;
      }
      if (view === "photo" && file) await request("/account/avatar", "PUT", file);
      else {
        const body =
          view === "details"
            ? { name: text("name").trim(), bio: bio.trim() }
            : { name: data.name, bio: data.bio, avatar: choice };
        if (body.name.length < 2) {
          fields([{ field: "name", message: "Enter at least two characters." }]);
          return;
        }
        await request("/account", "PUT", body);
      }
      modal.current?.close();
      note(view === "photo" ? "Avatar updated." : "Profile saved.");
      router.refresh();
    } catch (e) {
      if (e instanceof RequestError && e.issues.length && view !== "photo") fields(e.issues);
      else fail(reason(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="acctCard panel">
      <div className="acctBanner" />
      <div className="acctIdentity">
        <button className="acctPortrait" aria-label="Change avatar" onClick={() => open("photo")}>
          <Avatar name={data.name} avatar={data.avatar} version={data.avatarVersion} />
          <span className="acctCamera">
            <Camera size={16} />
          </span>
        </button>
        <div className="acctRole">{user.role === "admin" ? "Administrator" : "Student"}</div>
        <h2>{data.name}</h2>
        <p>{user.email}</p>
        {data.bio && <p className="acctBio">{data.bio}</p>}
        <div className="acctControls">
          <button type="button" className="btn" onClick={() => open("details")}>
            <Pencil size={16} />
            Edit profile
          </button>
          <button type="button" className="btn subtle" onClick={() => open("security")}>
            <LockKeyhole size={16} />
            Change password
          </button>
        </div>
        <span role="status" className="acctStatus">
          {status}
        </span>
      </div>
      <dialog
        ref={modal}
        className="acctDialog"
        aria-labelledby="edit-heading"
        onCancel={(e) => {
          if (busy) e.preventDefault();
        }}
      >
        <div className="between">
          <h2 id="edit-heading">{headings[view]}</h2>
          <button aria-label="Close" onClick={() => modal.current?.close()} disabled={busy}>
            <X size={21} />
          </button>
        </div>
        <form
          key={serial}
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            void submit(new FormData(e.currentTarget));
          }}
        >
          {view === "details" && (
            <>
              <label>
                Full name
                <input
                  name="name"
                  autoComplete="name"
                  required
                  minLength={2}
                  maxLength={120}
                  defaultValue={data.name}
                />
                {issue("name")}
              </label>
              <label>
                About me
                <textarea
                  name="bio"
                  autoComplete="off"
                  rows={4}
                  maxLength={280}
                  placeholder="What are you learning?"
                  value={bio}
                  onChange={(e) => describe(e.target.value)}
                />
                {issue("bio")}
                <small>{bio.length} / 280</small>
              </label>
              {user.role === "student" && (
                <p>
                  New certificates use your profile name. Previously issued certificates keep the
                  original name.
                </p>
              )}
            </>
          )}
          {view === "photo" && (
            <>
              <div className="acctChoices" role="group" aria-label="Built-in avatars">
                {["initials", ...animals].map((a) => (
                  <button
                    type="button"
                    key={a}
                    aria-label={"Use " + a}
                    aria-pressed={!file && choice === a}
                    disabled={busy}
                    onClick={() => {
                      choose(a);
                      upload(null);
                      fail("");
                      const input = modal.current?.querySelector<HTMLInputElement>("input[type=file]");
                      if (input) input.value = "";
                    }}
                  >
                    <Avatar avatar={a} name={data.name} />
                  </button>
                ))}
              </div>
              <label className="acctUpload">
                <span className="row">
                  <UploadCloud size={18} />
                  Upload your photo
                </span>
                <input
                  type="file"
                  aria-label="Upload your photo"
                  accept="image/png,image/jpeg,image/webp"
                  disabled={busy}
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    fail("");
                    upload(null);
                    if (f && f.size > 3 * 1024 * 1024) {
                      fail("Choose a file up to 3 MiB.");
                      e.target.value = "";
                    } else if (f) upload(f);
                  }}
                />
                <small>JPEG, PNG or WebP · Up to 3 MiB and 12 MP. Photos are cropped to a square.</small>
              </label>
            </>
          )}
          {view === "security" && (
            <>
              <label>
                Current password
                <input
                  required
                  autoComplete="current-password"
                  type="password"
                  name="currentPassword"
                  maxLength={128}
                />
                {issue("currentPassword")}
              </label>
              <label>
                New password
                <input
                  required
                  autoComplete="new-password"
                  type="password"
                  name="newPassword"
                  minLength={15}
                  maxLength={128}
                />
                {issue("newPassword")}
              </label>
              <label>
                Confirm new password
                <input
                  required
                  autoComplete="new-password"
                  type="password"
                  name="confirm"
                  minLength={15}
                  maxLength={128}
                />
                {issue("confirm")}
              </label>
              <p>Use 15–128 characters. Changing your password signs you out on every device.</p>
            </>
          )}
          {error && (
            <p role="alert" className="acctError">
              {error}
            </p>
          )}
          <div className="row">
            <button
              type="submit"
              className="btn"
              disabled={busy || (view === "photo" && !file && choice === data.avatar)}
            >
              {busy
                ? "Saving…"
                : view === "security"
                ? "Update password"
                : view === "photo"
                ? "Save avatar"
                : "Save changes"}
            </button>
            <button
              type="button"
              className="btn subtle"
              disabled={busy}
              onClick={() => modal.current?.close()}
            >
              Cancel
            </button>
          </div>
        </form>
      </dialog>
    </section>
  );
}

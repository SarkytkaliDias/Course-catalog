"use client";
import Link from "next/link";
import { useActionState } from "react";
import { authenticate } from "@/app/actions";
import { Button } from "@/components/ui/button";
export default function Auth({
  register,
  next,
  expired,
}: {
  register: boolean;
  next: string;
  expired: boolean;
}) {
  const [state, action, pending] = useActionState(authenticate, {});
  const issue = (field: string) =>
    state.errors
      ?.filter((e) => e.field === field)
      .map((e, i) => (
        <small role="alert" key={i}>
          {e.message}
        </small>
      ));
  return (
    <div className="authbox">
      <div className="authart">
        <span className="kicker">Nexus Academy</span>
        <h2>
          One lesson
          <br />
          at a time.
        </h2>
      </div>
      <form className="stack" action={action}>
        <h1>{register ? "Create account" : "Welcome back"}</h1>
        <p>{register ? "Save courses and track your learning." : "Sign in to continue learning."}</p>
        {expired && <small role="alert">Session expired</small>}
        <input type="hidden" name="intent" value={register ? "register" : "login"} />
        <input type="hidden" name="next" value={next} />
        {register && (
          <label>
            Full name
            <input name="name" autoComplete="name" required minLength={2} maxLength={120} />
            {issue("name")}
          </label>
        )}
        <label>
          Email address
          <input
            name="email"
            type="email"
            autoComplete="email"
            required
            maxLength={254}
            placeholder="you@example.com"
          />
          {issue("email")}
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            required
            minLength={register ? 15 : 1}
            maxLength={128}
            autoComplete={register ? "new-password" : "current-password"}
          />
          {register && <small>Use 15 to 128 characters.</small>}
          {issue("password")}
        </label>
        {state.detail && <p role="alert">{state.detail}</p>}
        <Button type="submit" className="btn" disabled={pending}>
          {pending ? "Please wait…" : register ? "Create account" : "Sign in"}
        </Button>
        <p>
          {register ? "Have an account? " : "New to NEXUS? "}
          <Link
            className="textlink"
            href={
              (register ? "/login" : "/register") +
              (next !== "/my-courses" ? "?next=" + encodeURIComponent(next) : "")
            }
          >
            {register ? "Sign in" : "Create account"}
          </Link>
        </p>
      </form>
    </div>
  );
}

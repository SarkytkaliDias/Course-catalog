"use client";
import { useFormStatus } from "react-dom";
export function SignOut() {
  const { pending } = useFormStatus();
  return (
    <button type="submit" className="btn subtle" disabled={pending}>
      {pending ? "Signing out…" : "Sign out"}
    </button>
  );
}

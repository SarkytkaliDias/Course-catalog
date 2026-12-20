"use server";
import { redirect } from "next/navigation";
import { backend, current, safeNext } from "@/lib/dal";
import { saveToken, deleteSession } from "@/lib/session";
import type { Failure } from "@/lib/types";

export async function authenticate(_: Failure, data: FormData): Promise<Failure> {
  const register = data.get("intent") === "register";
  const email = String(data.get("email") ?? "");
  const password = String(data.get("password") ?? "");
  const name = String(data.get("name") ?? "");
  const next = safeNext(String(data.get("next") ?? ""));
  try {
    if (await current()) return { detail: "You are already signed in." };
    const response = await backend(
      register ? "/auth/register" : "/auth/login",
      {
        method: "POST",
        headers: register ? { "Content-Type": "application/json" } : {},
        body: register
          ? JSON.stringify({ email, password, name })
          : new URLSearchParams({ username: email, password }),
      },
      false
    );
    if (!response.ok) {
      const err: Failure = await response.json();
      if (response.status === 409)
        err.errors = [{ field: "email", message: "That address is already in use." }];
      return { detail: err.detail, errors: err.errors };
    }
    const result: { access_token: string; expires_in: number } = await response.json();
    await saveToken(result.access_token, result.expires_in);
  } catch {
    return { detail: "Sign-in is unavailable. Please retry." };
  }
  redirect(next);
}
export async function logout() {
  await deleteSession();
  redirect("/login");
}

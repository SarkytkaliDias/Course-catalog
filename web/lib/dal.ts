import "server-only";
import { cache } from "react";
import { notFound, redirect } from "next/navigation";
import { readToken } from "./session";
import type { Course, User } from "./types";

export function endpoint(path: string) {
  if (!process.env.API_URL) throw Error("Missing API_URL");
  return process.env.API_URL + path;
}
export function safeNext(next?: string) {
  if (!next || !/^\/(?!\/)/.test(next) || /[\\\x00-\x1F]/.test(next) || /%(2f|5c|0a|0d)/i.test(next))
    return "/my-courses";
  try {
    const u = new URL(next, "https://local.invalid");
    if (
      u.origin === "https://local.invalid" &&
      !u.pathname.startsWith("//") &&
      !/^\/(login|register|api)(\/|$)/.test(u.pathname)
    )
      return u.pathname + u.search;
  } catch {}
  return "/my-courses";
}
export async function backend(path: string, init: RequestInit = {}, signed = true) {
  const headers = new Headers(init.headers);
  const token = signed ? await readToken() : null;
  if (token) headers.set("Authorization", "Bearer " + token);
  return fetch(endpoint(path), {
    ...init,
    headers,
    cache: "no-store",
    redirect: "error",
    signal: init.signal ?? AbortSignal.timeout(12000),
  });
}
export const current = cache(async (): Promise<User | null> => {
  if (!(await readToken())) return null;
  const r = await backend("/me");
  if (r.status === 401) return null;
  if (!r.ok) throw Error("Account service unavailable");
  return r.json();
});
export async function verifySession(path: string) {
  const user = await current();
  if (!user) redirect("/login?next=" + encodeURIComponent(path));
  return user;
}
export async function read<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await backend(path, init);
  if (r.status === 404) notFound();
  if (!r.ok) throw Error("Could not load data");
  return r.json();
}
export function slug(id: string) {
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(id) || id.length > 64) notFound();
  return id;
}
export async function all<T>(path: string) {
  const rows: T[] = [];
  for (let page = 1; ; page++) {
    const chunk = await read<T[]>(path + "?page_size=100&page=" + page);
    rows.push(...chunk);
    if (chunk.length < 100) break;
  }
  return rows;
}
export const favorites = cache(async (user: User | null) =>
  user?.role === "student" ? all<Course>("/favorites") : []
);
export async function myEnrollment(user: User | null, id: string) {
  if (!user?.studentId) return;
  return (
    await all<{ id: number; courseId: string }>("/students/" + user.studentId + "/enrollments")
  ).find((row) => row.courseId === id);
}

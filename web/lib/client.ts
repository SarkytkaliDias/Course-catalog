import type { Failure, Issue } from "./types";
export class RequestError extends Error {
  constructor(message: string, public issues: Issue[] = []) {
    super(message);
  }
}
export async function request<T = void>(
  path: string,
  method = "POST",
  data?: unknown,
  keepalive = false
): Promise<T> {
  const file = data instanceof File;
  const r = await fetch("/api" + path, {
    method,
    cache: "no-store",
    keepalive,
    headers:
      data !== undefined
        ? { "Content-Type": file ? "application/octet-stream" : "application/json" }
        : undefined,
    body: file ? data : JSON.stringify(data),
  });
  if (r.status === 401) {
    // Drop all prefetched private data on expiry by starting a fresh document.
    const login = new URL("/login", location.origin);
    login.searchParams.set("next", location.pathname + location.search);
    location.assign(login);
    throw new RequestError("Session expired");
  }
  if (!r.ok) {
    const body: Failure = await r.json().catch(() => ({}));
    throw new RequestError(body.errors?.[0]?.message || body.detail || "Please try again.", body.errors);
  }
  return r.status === 204 ? (undefined as T) : r.json();
}

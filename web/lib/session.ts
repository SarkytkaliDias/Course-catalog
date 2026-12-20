import "server-only";
import { cookies } from "next/headers";
import { randomBytes } from "node:crypto";

type Entry = { token: string; until: number };
const root = globalThis as typeof globalThis & { nexusSessions?: Map<string, Entry> };
const sessions = (root.nexusSessions ??= new Map<string, Entry>());

export async function readToken() {
  const key = (await cookies()).get("session")?.value;
  if (!key) return;
  const row = sessions.get(key);
  if (row && row.until > Date.now()) return row.token;
  sessions.delete(key);
}
export async function saveToken(token: string, maxAge: number) {
  const jar = await cookies();
  sessions.delete(jar.get("session")?.value ?? "");
  for (const [k, v] of sessions) if (v.until <= Date.now()) sessions.delete(k);
  const id = randomBytes(32).toString("hex");
  sessions.set(id, { token, until: Date.now() + maxAge * 1000 });
  jar.set("session", id, { httpOnly: true, secure: true, sameSite: "lax", path: "/", maxAge });
}
export async function deleteSession() {
  const jar = await cookies();
  sessions.delete(jar.get("session")?.value ?? "");
  jar.delete("session");
}

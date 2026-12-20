import { type NextRequest } from "next/server";
import { endpoint } from "@/lib/dal";
import { readToken, deleteSession } from "@/lib/session";

export const runtime = "nodejs";
const permissions: Record<string, RegExp> = {
  GET: /^(account\/avatar|certificates\/[a-zA-Z0-9_-]{22}\/pdf|courses\/[a-z0-9-]+|lessons\/\d+(\/video)?|search|chats(\/\d+)?)$/,
  POST: /^(courses|courses\/[a-z0-9-]+\/(like|lessons)|enrollments|chats(\/\d+\/(messages|regenerate))?|ws\/ticket|ai\/(recommend|ask))$/,
  PUT: /^(account(\/(password|avatar))?|courses\/[a-z0-9-]+|lessons\/\d+(\/(video|progress|position))?|chats\/\d+|favorites\/[a-z0-9-]+)$/,
  DELETE:
    /^(certificates\/[a-zA-Z0-9_-]{22}|courses\/[a-z0-9-]+|lessons\/\d+|enrollments\/\d+|chats\/\d+|favorites\/[a-z0-9-]+)$/,
};
function failure(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", status, title: detail, detail },
    { status, headers: { "Content-Type": "application/problem+json" } }
  );
}
async function forward(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const method = req.method;
  if (
    method !== "GET" &&
    (!process.env.FRONTEND_ORIGIN || req.headers.get("origin") !== process.env.FRONTEND_ORIGIN)
  )
    return failure(403, "Origin refused");
  const path = (await ctx.params).path.join("/");
  if (!permissions[method]?.test(path)) return failure(404, "Unknown operation");
  const token = await readToken();
  if (!token) return failure(401, "Session expired");
  const headers = new Headers({ Authorization: "Bearer " + token });
  for (const k of ["content-type", "range", "content-length"]) {
    const v = req.headers.get(k);
    if (v !== null && (k !== "content-length" || req.body)) headers.set(k, v);
  }
  const video = path.endsWith("/video");
  const init: RequestInit & { duplex: "half" } = {
    method,
    headers,
    body: req.body,
    duplex: "half",
    redirect: "error",
    cache: "no-store",
    signal: video ? req.signal : AbortSignal.any([req.signal, AbortSignal.timeout(60000)]),
  };
  try {
    const url = endpoint("/" + path) + (path === "search" ? req.nextUrl.search : "");
    const res = await fetch(url, init);
    if (path === "account/password" && res.ok) await deleteSession();
    const out = new Headers({
      "Cache-Control": "private, no-store",
      "X-Content-Type-Options": "nosniff",
    });
    if (path.startsWith("chats/")) out.set("X-Accel-Buffering", "no");
    for (const key of [
      "content-type",
      "content-disposition",
      "content-range",
      "content-length",
      "accept-ranges",
      "retry-after",
    ]) {
      const v = res.headers.get(key);
      if (v !== null) out.set(key, v);
    }
    return new Response(res.body, { status: res.status, headers: out });
  } catch {
    return failure(503, "The course service is unavailable. Please retry.");
  }
}
export { forward as GET, forward as POST, forward as PUT, forward as DELETE };

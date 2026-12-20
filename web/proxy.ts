import { NextResponse, type NextRequest } from "next/server";

export function proxy(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");
  const ws = new URL(process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws").origin;
  const dev = process.env.NODE_ENV === "development";
  const csp = [
    "default-src 'self'",
    "script-src 'self' 'nonce-" + nonce + "' 'strict-dynamic'" + (dev ? " 'unsafe-eval'" : ""),
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "media-src 'self'",
    "object-src 'none'",
    "frame-ancestors 'none'",
    "form-action 'self'",
    "base-uri 'self'",
    "connect-src 'self' " + ws + (dev ? " ws:" : ""),
  ].join("; ");
  const headers = new Headers(request.headers);
  headers.set("x-nonce", nonce);
  headers.set("Content-Security-Policy", csp);
  const path = request.nextUrl.pathname;
  const need =
    /^\/(my-courses(?:-rest)?|favorites|assistant|chat|admin|account)(\/|$)|^\/courses\/[^/]+\/lessons\//.test(
      path
    );
  const url = new URL("/login", request.url);
  url.searchParams.set("next", path + request.nextUrl.search);
  const result =
    need && !request.cookies.has("session") && request.method === "GET"
      ? NextResponse.redirect(url)
      : NextResponse.next({ request: { headers } });
  result.headers.set("Content-Security-Policy", csp);
  result.headers.set("X-Content-Type-Options", "nosniff");
  result.headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
  if (process.env.ENV === "production")
    result.headers.set("Strict-Transport-Security", "max-age=31536000; includeSubDomains");
  return result;
}
export const config = { matcher: ["/((?!api/|_next/static|_next/image|favicon.ico|art/).*)"] };

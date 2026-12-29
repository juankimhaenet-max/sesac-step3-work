import { NextRequest, NextResponse } from "next/server";
import { streamChatEnabled } from "../../../chat-mode";

export const runtime = "nodejs";
export const maxDuration = 300;
const session = "haeon_session";
const authRoutes = new Set(["auth/register", "auth/login"]);

function origin() {
  return process.env.IDOL_API_URL?.trim() ||
    (process.env.NODE_ENV === "development" ? "http://127.0.0.1:8000" : null);
}

function allowed(method: string, path: string) {
  if (method === "GET") {
    return /^(?:idols(?:\/\d+(?:\/chat)?)?|schedules|auth\/me|memories|(?:profiles|photos)\/[\w-]+\.png)$/.test(path);
  }
  if (method === "POST") {
    return authRoutes.has(path) || path === "manager/schedules" || /^idols\/\d+\/chat$/.test(path) ||
      (streamChatEnabled() && /^idols\/\d+\/chat\/stream$/.test(path));
  }
  return method === "DELETE" && /^memories\/\d+$/.test(path);
}

function error(detail: string, status: number) {
  return NextResponse.json({ detail }, { status, headers: { "Cache-Control": "no-store" } });
}

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const path = (await context.params).path.join("/");
  const method = request.method;
  if (method !== "GET") {
    const browserOrigin = request.headers.get("origin");
    const expectedOrigin = new URL(request.url).origin;
    if ((browserOrigin && browserOrigin !== expectedOrigin) || request.headers.get("sec-fetch-site") === "cross-site") {
      return error("같은 사이트에서 요청해 주세요.", 403);
    }
  }
  if (path === "auth/logout" && method === "POST") {
    const response = new NextResponse(null, { status: 204 });
    response.cookies.delete(session);
    return response;
  }
  if (!allowed(method, path)) return error("요청 경로를 찾을 수 없어요.", 404);

  const backend = origin();
  if (!backend) return error("아직 대화 서버가 연결되지 않았어요.", 503);
  const token = request.cookies.get(session)?.value;
  const headers = new Headers();
  const bridge = process.env.IDOL_BRIDGE_TOKEN;
  if (bridge) headers.set("X-Idol-Bridge-Token", bridge);
  if (token && !authRoutes.has(path)) headers.set("Authorization", "Bearer " + token);
  if (method === "POST") headers.set("Content-Type", "application/json");
  if (path.endsWith("/chat/stream")) headers.set("Accept", "text/event-stream");

  try {
    const url = new URL(path, backend.replace(/\/+$/, "") + "/");
    url.search = request.nextUrl.search;
    const upstream = await fetch(url, {
      method, headers, body: method === "POST" ? await request.text() : undefined,
      cache: "no-store", redirect: "manual", signal: request.signal,
    });
    if (upstream.status >= 300 && upstream.status < 400) return error("API 주소를 확인해 주세요.", 502);
    if (path === "auth/login" && upstream.ok) {
      const result = await upstream.json();
      if (typeof result.access_token !== "string" || !result.access_token) {
        return error("로그인 응답을 확인하지 못했어요.", 502);
      }
      const response = NextResponse.json({ authenticated: true }, { headers: { "Cache-Control": "no-store" } });
      response.cookies.set(session, result.access_token, {
        httpOnly: true, secure: request.nextUrl.protocol === "https:" || !!process.env.VERCEL,
        sameSite: "lax", path: "/", maxAge: 86400,
      });
      return response;
    }
    const responseHeaders = new Headers({ "Cache-Control": "no-store" });
    const contentType = upstream.headers.get("content-type");
    if (contentType) responseHeaders.set("Content-Type", contentType);
    if (contentType?.startsWith("text/event-stream")) responseHeaders.set("X-Accel-Buffering", "no");
    responseHeaders.set("X-Content-Type-Options", "nosniff");
    const response = new NextResponse(upstream.body, { status: upstream.status, headers: responseHeaders });
    if (upstream.status === 401 && !authRoutes.has(path)) response.cookies.delete(session);
    return response;
  } catch {
    return error("대화 서버에 연결할 수 없어요. 잠시 뒤 다시 시도해 주세요.", 502);
  }
}

export { proxy as GET, proxy as POST, proxy as DELETE };
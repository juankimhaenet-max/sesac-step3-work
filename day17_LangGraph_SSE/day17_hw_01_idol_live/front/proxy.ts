import { timingSafeEqual } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";

export function proxy(request: NextRequest) {
  const password = process.env.IDOL_WEB_PASSWORD;
  if (!password) return NextResponse.next();

  const expected = Buffer.from("Basic " + Buffer.from("haeon:" + password).toString("base64"));
  const actual = Buffer.from(request.headers.get("authorization") ?? "");
  if (expected.length === actual.length && timingSafeEqual(expected, actual)) {
    return NextResponse.next();
  }

  return new NextResponse("Authentication required", {
    status: 401,
    headers: {
      "WWW-Authenticate": 'Basic realm="Haeon private test", charset="UTF-8"',
      "Cache-Control": "no-store",
    },
  });
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
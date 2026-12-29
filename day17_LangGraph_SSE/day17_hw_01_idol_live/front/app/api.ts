export type Member = { nickname: string; role: "fan" | "manager" };
export type Idol = { idol_number: number; name: string; image_url: string };
export type Profile = Idol & { world: string; catchphrase: string };
export type Schedule = { id: number; idol_number: number; title: string; starts_at: string };
export type Memory = { id: number; idol_number: number; content: string };
export type Message = { role: "user" | "assistant"; content: string; photo_url: string | null };
export type Reply = { reply: string; photo_url: string | null };

export class ApiError extends Error {
  constructor(readonly status: number, message: string) { super(message); }
}

export async function api<T>(path: string, method = "GET", body?: object): Promise<T> {
  const res = await fetch("/api/idol/" + path, {
    method, cache: "no-store", headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 204) return undefined as T;
  if (!res.headers.get("content-type")?.includes("application/json")) {
    throw new ApiError(res.status, "서버 응답을 확인할 수 없어요.");
  }
  const result = await res.json();
  if (!res.ok) {
    throw new ApiError(res.status, typeof result.detail === "string" ? result.detail : "입력 내용을 다시 확인해 주세요.");
  }
  return result as T;
}

export function media(path: string) {
  return "/api/idol" + path;
}

export function dateLabel(value: string) {
  return new Intl.DateTimeFormat("ko-KR", {
    timeZone: "Asia/Seoul", dateStyle: "medium", timeStyle: "short",
  }).format(new Date(value));
}
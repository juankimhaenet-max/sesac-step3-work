import { ApiError } from "./api";

type ChatEvent =
  | { type: "status"; tool: string; message: string }
  | { type: "delta"; text: string }
  | { type: "done"; photoUrl: string | null };

function parseEvent(event: string, data: string): ChatEvent | null {
  if (event !== "status" && event !== "delta" && event !== "done") return null;
  const payload: unknown = JSON.parse(data);
  if (!payload || typeof payload !== "object") throw new Error("Invalid SSE data");
  const value = payload as Record<string, unknown>;
  if (event === "status" && typeof value.tool === "string" && typeof value.message === "string") {
    return { type: event, tool: value.tool, message: value.message };
  }
  if (event === "delta" && typeof value.text === "string") return { type: event, text: value.text };
  if (event === "done" && (value.photo_url === null ||
    (typeof value.photo_url === "string" && /^\/photos\/[\w-]+\.png$/.test(value.photo_url)))) {
    return { type: event, photoUrl: value.photo_url };
  }
  throw new Error("Invalid SSE event");
}

export async function streamChat(
  idol: number, message: string, signal: AbortSignal,
  receive: (event: ChatEvent) => void,
): Promise<void> {
  const response = await fetch("/api/idol/idols/" + idol + "/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify({ message }),
    cache: "no-store",
    signal,
  });
  const contentType = response.headers.get("content-type") ?? "";
  if (!response.ok) {
    const error = contentType.includes("application/json") ? await response.json() : null;
    throw new ApiError(response.status, typeof error?.detail === "string" ? error.detail : "메시지를 보내지 못했어요.");
  }
  if (!response.body || !contentType.startsWith("text/event-stream")) {
    throw new Error("실시간 대화 응답을 받지 못했어요.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let event = "";
  let lines: string[] = [];
  let sawText = false;

  try {
    while (true) {
      const chunk = await reader.read();
      buffer += chunk.done ? decoder.decode() : decoder.decode(chunk.value, { stream: true });
      for (let newline = /\r\n|\n|\r/.exec(buffer); newline; newline = /\r\n|\n|\r/.exec(buffer)) {
        const next = newline.index + newline[0].length;
        if (!chunk.done && newline[0] === "\r" && next === buffer.length) break;
        const line = buffer.slice(0, newline.index);
        buffer = buffer.slice(next);
        if (line === "") {
          const received = lines.length ? parseEvent(event, lines.join("\n")) : null;
          lines = [];
          event = "";
          if (!received) continue;
          if (received.type === "done" && !sawText) throw new Error("답변 없이 대화가 끝났어요.");
          if (received.type === "delta" && received.text.trim()) sawText = true;
          receive(received);
          if (received.type === "done") return;
        } else if (line.startsWith("event:")) {
          event = line.slice(6).replace(/^ /, "");
        } else if (line.startsWith("data:")) {
          lines.push(line.slice(5).replace(/^ /, ""));
        }
      }
      if (chunk.done) throw new Error("답변이 끝나기 전에 연결이 끊겼어요.");
    }
  } finally {
    await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
}
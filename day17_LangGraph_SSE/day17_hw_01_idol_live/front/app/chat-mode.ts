export function streamChatEnabled() {
  if (process.env.VERCEL) return false;
  const configured = process.env.IDOL_CHAT_STREAM;
  return configured === undefined ? process.env.NODE_ENV === "development" : configured === "true";
}
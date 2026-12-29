import { streamChatEnabled } from "./chat-mode";
import { Studio } from "./studio";

export const dynamic = "force-dynamic";

export default function Home() {
  return <Studio streamEnabled={streamChatEnabled()} />;
}
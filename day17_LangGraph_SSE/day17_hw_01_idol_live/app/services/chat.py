import json
from datetime import datetime
from pathlib import Path
from sqlite3 import Connection

from langchain_core.messages import AIMessage, SystemMessage

from app.agents.idol import RULES
from app.agents.tools import ChatContext
from app.db import chat, memories, photos
from app.db.database import KST


def history(db: Connection, user_id: int, idol_number: int) -> list[dict]:
    return [dict(row) for row in chat.history(db, user_id, idol_number)]


def prepare_exchange(
    db: Connection, db_path: Path, photo_dir: Path, profiles_dir: Path,
    user_id: int, idol: dict, message: str,
) -> tuple[ChatContext, dict, str]:
    idol_number = idol["idol_number"]
    now = datetime.now(KST)
    recent = [dict(row) for row in chat.recent_messages(db, user_id, idol_number)]
    notes = [row["content"] for row in memories.list_idol_memories(db, user_id, idol_number)]
    ctx = ChatContext(
        db_path=db_path, user_id=user_id, idol_number=idol_number, now=now,
        reference=profiles_dir / Path(idol["image_url"]).name, photo_dir=photo_dir,
    )
    system = f"현재 한국 시각: {now.isoformat()}\n프로필: "
    system += json.dumps(idol, ensure_ascii=False)
    recent.append({
        "role": "user",
        "content": json.dumps({"기존 메모": notes, "이번 팬 메시지": message}, ensure_ascii=False),
    })
    return ctx, {"messages": [SystemMessage(content=f"{RULES}\n{system}"), *recent]}, system


def save_reply(db: Connection, ctx: ChatContext, message: str, reply: str) -> None:
    chat.save_exchange(db, ctx.user_id, ctx.idol_number, message, reply, ctx.photo_url, ctx.photo_slot)


def discard_photo(db: Connection, ctx: ChatContext) -> None:
    with ctx.photo_state_lock:
        ctx.photo_cancelled = True
        slot = ctx.photo_slot
        ctx.photo_slot = ctx.photo_url = None
    if slot is not None:
        (ctx.photo_dir / f"{slot}.png").unlink(missing_ok=True)
        photos.release_photo(db, slot)


def reply_to_fan(
    db: Connection, agent, db_path: Path, photo_dir: Path, profiles_dir: Path,
    user_id: int, idol: dict, message: str,
) -> dict:
    ctx, graph_input, _ = prepare_exchange(db, db_path, photo_dir, profiles_dir, user_id, idol, message)
    try:
        result = agent.invoke(graph_input, context=ctx)
        last = result["messages"][-1]
        reply = last.text.strip() if isinstance(last, AIMessage) else ""
        if not reply:
            raise RuntimeError("에이전트 답변이 비어 있습니다.")
        save_reply(db, ctx, message, reply)
    except Exception:
        discard_photo(db, ctx)
        raise
    return {"reply": reply, "photo_url": ctx.photo_url}

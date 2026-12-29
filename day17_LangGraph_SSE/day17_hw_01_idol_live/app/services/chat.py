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


def reply_to_fan(
    db: Connection, agent, db_path: Path, photo_dir: Path, profiles_dir: Path,
    user_id: int, idol: dict, message: str,
) -> dict:
    idol_number = idol["idol_number"]
    now = datetime.now(KST)
    recent = [dict(row) for row in chat.recent_messages(db, user_id, idol_number)]
    notes = [row["content"] for row in memories.list_idol_memories(db, user_id, idol_number)]
    ctx = ChatContext(
        db_path=db_path, user_id=user_id, idol_number=idol_number, now=now,
        reference=profiles_dir / Path(idol["image_url"]).name, photo_dir=photo_dir,
    )
    system = f"{RULES}\n현재 한국 시각: {now.isoformat()}\n프로필: "
    system += json.dumps(idol, ensure_ascii=False)
    recent.append({
        "role": "user",
        "content": json.dumps({"기존 메모": notes, "이번 팬 메시지": message}, ensure_ascii=False),
    })
    try:
        result = agent.invoke({"messages": [SystemMessage(content=system), *recent]}, context=ctx)
        last = result["messages"][-1]
        reply = last.text.strip() if isinstance(last, AIMessage) else ""
        if not reply:
            raise RuntimeError("에이전트 답변이 비어 있습니다.")
        chat.save_exchange(db, user_id, idol_number, message, reply, ctx.photo_url, ctx.photo_slot)
    except Exception:
        if ctx.photo_slot is not None:
            photos.release_photo(db, ctx.photo_slot)
            (photo_dir / f"{ctx.photo_slot}.png").unlink(missing_ok=True)
        raise
    return {"reply": reply, "photo_url": ctx.photo_url}

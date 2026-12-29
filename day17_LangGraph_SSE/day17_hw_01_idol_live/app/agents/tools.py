import logging
from _thread import LockType
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from threading import Lock
from uuid import uuid4

from langchain.tools import ToolRuntime, tool

from app.agents.photo import generate_photo
from app.db import memories, photos, schedules
from app.db.database import KST, connect

logger = logging.getLogger(__name__)


@dataclass
class ChatContext:
    db_path: Path
    user_id: int
    idol_number: int
    now: datetime
    reference: Path
    photo_dir: Path
    photo_url: str | None = None
    photo_slot: str | None = None
    photo_lock: LockType = field(default_factory=Lock)
    photo_state_lock: LockType = field(default_factory=Lock)
    photo_cancelled: bool = False


@tool
def find_schedule(runtime: ToolRuntime[ChatContext], live_only: bool = False) -> list[dict]:
    """일정을 묻는 팬에게 답하기 전에 호출합니다. 다음 라이브를 묻는다면 live_only를 true로 설정합니다."""
    ctx = runtime.context
    runtime.stream_writer({"tool": "find_schedule", "message": "일정을 찾고 있어요."})
    with closing(connect(ctx.db_path)) as db:
        rows = schedules.upcoming_schedules(db, ctx.idol_number, ctx.now.isoformat(), live_only)
    logger.info("find_schedule 완료 (%d건)", len(rows))
    return [dict(row) for row in rows]


@tool
def remember_fan(content: str, runtime: ToolRuntime[ChatContext]) -> str:
    """팬이 자신의 근황이나 취향을 말하면 답하기 전에 짧은 메모로 저장합니다. 민감한 값은 제외합니다."""
    ctx = runtime.context
    content = content.strip()
    if not content or len(content) > 500:
        logger.info("remember_fan 생략 (메모 길이)")
        return "메모를 짧게 정리해 줘."
    runtime.stream_writer({"tool": "remember_fan", "message": "이야기를 기억하고 있어요."})
    with closing(connect(ctx.db_path)) as db:
        memories.save_memory(db, ctx.user_id, ctx.idol_number, content)
    logger.info("remember_fan 완료")
    return "메모에 저장했어."


@tool
def send_photo(scene: str, runtime: ToolRuntime[ChatContext]) -> str:
    """허용되는 사진을 부탁받으면 답하기 전에 호출합니다. scene에는 인물 외의 장면만 짧게 적습니다."""
    ctx = runtime.context
    scene = scene.strip()
    if not scene or len(scene) > 500:
        logger.info("send_photo 생략 (장면 길이)")
        return "장면을 짧게 설명해 줘."
    with ctx.photo_lock:
        with ctx.photo_state_lock:
            if ctx.photo_cancelled:
                return "사진 요청이 종료됐어."
        if ctx.photo_url is not None:
            logger.info("send_photo 생략 (같은 대화에 사진 있음)")
            return "이 답변에 사진 한 장을 준비했어."
        now = datetime.now(KST)
        slot = uuid4().hex
        with closing(connect(ctx.db_path)) as db:
            reserved = photos.reserve_photo(db, ctx.user_id, now.date().isoformat(), slot, int(now.timestamp()))
        if not reserved:
            logger.info("send_photo 생략 (일일 한도)")
            return "오늘 보낼 수 있는 사진 세 장을 모두 보냈어."
        target = ctx.photo_dir / f"{slot}.png"
        accepted = False
        try:
            runtime.stream_writer({"tool": "send_photo", "message": "사진을 그리고 있어요."})
            generate_photo(ctx.reference, scene, target)
            with ctx.photo_state_lock:
                if not ctx.photo_cancelled:
                    ctx.photo_slot = slot
                    ctx.photo_url = f"/photos/{target.name}"
                    accepted = True
        except (OSError, ValueError, RuntimeError) as exc:
            logger.warning("send_photo 실패 (%s)", type(exc).__name__)
            return "이번에는 사진을 만들지 못했어. 나중에 다시 부탁해 줘."
        finally:
            if not accepted:
                try:
                    target.unlink(missing_ok=True)
                finally:
                    with closing(connect(ctx.db_path)) as db:
                        photos.release_photo(db, slot)
        if not accepted:
            return "사진 요청이 종료됐어."
        logger.info("send_photo 완료")
        return "사진을 준비했어."

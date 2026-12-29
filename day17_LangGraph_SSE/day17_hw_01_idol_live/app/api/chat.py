import logging
from collections.abc import AsyncIterator
from contextlib import aclosing
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, StringConstraints

from app.agents.tools import ChatContext
from app.core.dependencies import DATA_DIR, CurrentUser, Database
from app.services import chat, chat_stream, idols

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/idols", tags=["대화"],
    responses={401: {"description": "인증 실패"}, 404: {"description": "아이돌 없음"}},
)


class ChatInput(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ChatReply(BaseModel):
    reply: str
    photo_url: str | None


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    photo_url: str | None


def get_profile(db: Database, idol_number: int) -> dict:
    profile = idols.get_idol(db, idol_number)
    if profile is None:
        raise HTTPException(404, "아이돌을 찾을 수 없습니다.")
    return profile


@router.get("/{idol_number}/chat", response_model=list[ChatMessage])
def read_history(idol_number: int, user: CurrentUser, db: Database) -> list[dict]:
    get_profile(db, idol_number)
    return chat.history(db, user["id"], idol_number)


@router.post("/{idol_number}/chat", response_model=ChatReply)
def send_message(
    idol_number: int, body: ChatInput, request: Request, user: CurrentUser, db: Database,
) -> dict:
    profile = get_profile(db, idol_number)
    agent = request.app.state.chat_agent
    if agent is None:
        raise HTTPException(503, "대화 모델이 설정되지 않았습니다.")
    try:
        return chat.reply_to_fan(
            db, agent, request.app.state.db_path, request.app.state.photo_dir,
            DATA_DIR / "profiles", user["id"], profile, body.message,
        )
    except Exception as exc:
        logger.warning("대화 처리 실패 (%s)", type(exc).__name__)
        raise HTTPException(502, "지금은 아이돌이 답하기 어려워요. 잠시 뒤 다시 시도해 주세요.") from exc


@dataclass
class StreamInput:
    planner: Any
    model: Any
    context: ChatContext
    graph_input: dict
    system: str
    message: str


def prepare_stream(
    idol_number: int, body: ChatInput, request: Request, user: CurrentUser, db: Database,
) -> StreamInput:
    profile = get_profile(db, idol_number)
    state = request.app.state
    if state.stream_planner is None or state.final_model is None:
        raise HTTPException(503, "대화 모델이 설정되지 않았습니다.")
    context, graph_input, system = chat.prepare_exchange(
        db, state.db_path, state.photo_dir, DATA_DIR / "profiles",
        user["id"], profile, body.message,
    )
    return StreamInput(state.stream_planner, state.final_model, context, graph_input, system, body.message)


@router.post(
    "/{idol_number}/chat/stream", response_class=EventSourceResponse,
    responses={503: {"description": "대화 모델 미설정"}},
)
async def send_message_stream(
    stream: Annotated[StreamInput, Depends(prepare_stream)],
) -> AsyncIterator[ServerSentEvent]:
    async with aclosing(chat_stream.stream_reply(
        stream.planner, stream.model, stream.context, stream.graph_input, stream.system, stream.message,
    )) as events:
        async for name, data in events:
            yield ServerSentEvent(event=name, data=data)

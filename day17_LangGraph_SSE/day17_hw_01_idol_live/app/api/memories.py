from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from app.core.dependencies import CurrentUser, Database
from app.services import memories

router = APIRouter(
    prefix="/memories", tags=["메모"], responses={401: {"description": "인증 실패"}}
)


class Memory(BaseModel):
    id: int
    idol_number: int
    content: str


@router.get("", response_model=list[Memory])
def list_memories(user: CurrentUser, db: Database) -> list[dict]:
    return memories.list_memories(db, user["id"])


@router.delete(
    "/{memory_id}", status_code=204, response_class=Response,
    responses={403: {"description": "다른 팬의 메모"}, 404: {"description": "메모 없음"}},
)
def delete_memory(memory_id: int, user: CurrentUser, db: Database) -> Response:
    deleted = memories.delete_memory(db, memory_id, user["id"])
    if deleted is None:
        raise HTTPException(404, "메모를 찾을 수 없습니다.")
    if not deleted:
        raise HTTPException(403, "다른 회원의 메모는 삭제할 수 없습니다.")
    return Response(status_code=204)

from sqlite3 import Connection
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.dependencies import get_db
from app.services import idols

router = APIRouter(prefix="/idols", tags=["아이돌 조회"])


class IdolSummary(BaseModel):
    idol_number: int
    name: str
    image_url: str


class IdolProfile(IdolSummary):
    age: int
    personality: str
    speaking_style: str
    world: str
    look: str
    likes: list[str]
    catchphrase: str


@router.get("", response_model=list[IdolSummary])
def list_idols(db: Annotated[Connection, Depends(get_db)]) -> list[dict]:
    return idols.list_idols(db)


@router.get("/{idol_number}", response_model=IdolProfile, responses={404: {"description": "아이돌 없음"}})
def get_idol(idol_number: int, db: Annotated[Connection, Depends(get_db)]) -> dict:
    profile = idols.get_idol(db, idol_number)
    if profile is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.")
    return profile

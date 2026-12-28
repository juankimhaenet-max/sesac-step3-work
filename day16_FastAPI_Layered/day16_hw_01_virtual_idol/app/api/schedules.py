from sqlite3 import Connection
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.core.dependencies import get_db
from app.services import schedules

router = APIRouter(prefix="/schedules", tags=["일정 조회"])
MONTH_PATTERN = r"^(?:[1-9][0-9]{3}|0[1-9][0-9]{2}|00[1-9][0-9]|000[1-9])-(?:0[1-9]|1[0-2])$"


class Schedule(BaseModel):
    id: int
    idol_number: int
    title: str
    starts_at: str


@router.get("", response_model=list[Schedule])
def list_schedules(
    db: Annotated[Connection, Depends(get_db)],
    idol_number: int | None = None,
    month: Annotated[str | None, Query(pattern=MONTH_PATTERN)] = None,
) -> list[dict]:
    return schedules.list_schedules(db, idol_number, month)

import re
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StringConstraints, field_validator

from app.api.schedules import Schedule
from app.core.dependencies import Database, require_manager
from app.services import schedules

router = APIRouter(
    prefix="/manager", tags=["매니저"], dependencies=[Depends(require_manager)],
    responses={401: {"description": "인증 실패"}, 403: {"description": "매니저 권한 없음"}},
)
ISO_WITH_OFFSET = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
    r"(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)


class ScheduleInput(BaseModel):
    idol_number: int
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    starts_at: datetime

    @field_validator("starts_at", mode="before")
    @classmethod
    def validate_starts_at(cls, value: object) -> datetime:
        if not isinstance(value, str) or not ISO_WITH_OFFSET.fullmatch(value):
            raise ValueError("시간대가 포함된 ISO 8601 시각을 입력하세요.")
        parsed = datetime.fromisoformat(value)
        try:
            schedules.normalize_start(parsed)
        except OverflowError as exc:
            raise ValueError("한국시간으로 변환 가능한 시각을 입력하세요.") from exc
        return parsed


@router.post(
    "/schedules", status_code=201, response_model=Schedule,
    responses={404: {"description": "아이돌 없음"}, 409: {"description": "같은 시각 일정 중복"}},
)
def register_schedule(body: ScheduleInput, db: Database) -> dict:
    try:
        return schedules.register_schedule(db, body.idol_number, body.title, body.starts_at)
    except schedules.UnknownIdolError as exc:
        raise HTTPException(404, "아이돌을 찾을 수 없습니다.") from exc
    except schedules.DuplicateScheduleError as exc:
        raise HTTPException(409, "같은 시각에 이미 일정이 있습니다.") from exc

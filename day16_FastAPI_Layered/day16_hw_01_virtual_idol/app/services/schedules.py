from datetime import datetime
from sqlite3 import Connection

from app.db import idols, schedules
from app.db.database import KST


def list_schedules(db: Connection, idol_number: int | None, month: str | None) -> list[dict]:
    start = end = None
    if month is not None:
        year, month_number = map(int, month.split("-"))
        start = datetime(year, month_number, 1, tzinfo=KST).isoformat()
        if month_number < 12:
            end = datetime(year, month_number + 1, 1, tzinfo=KST).isoformat()
        elif year < 9999:
            end = datetime(year + 1, 1, 1, tzinfo=KST).isoformat()
    return [dict(row) for row in schedules.list_schedules(db, idol_number, start, end)]


class UnknownIdolError(Exception):
    pass


class DuplicateScheduleError(Exception):
    pass


def normalize_start(starts_at: datetime) -> str:
    return starts_at.astimezone(KST).isoformat()


def register_schedule(db: Connection, idol_number: int, title: str, starts_at: datetime) -> dict:
    if idols.find_idol(db, idol_number) is None:
        raise UnknownIdolError
    row = schedules.insert_schedule(db, idol_number, title, normalize_start(starts_at))
    if row is None:
        raise DuplicateScheduleError
    return dict(row)

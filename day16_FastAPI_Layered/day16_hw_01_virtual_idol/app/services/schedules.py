from datetime import datetime
from sqlite3 import Connection

from app.db import schedules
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

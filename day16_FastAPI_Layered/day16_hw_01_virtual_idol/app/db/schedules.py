from sqlite3 import Connection, Row


def list_schedules(
    db: Connection, idol_number: int | None, start: str | None, end: str | None
) -> list[Row]:
    return db.execute("""
        SELECT id, idol_number, title, starts_at
        FROM schedules
        WHERE (? IS NULL OR idol_number = ?)
          AND (? IS NULL OR starts_at >= ?)
          AND (? IS NULL OR starts_at < ?)
        ORDER BY starts_at, id
    """, (idol_number, idol_number, start, start, end, end)).fetchall()

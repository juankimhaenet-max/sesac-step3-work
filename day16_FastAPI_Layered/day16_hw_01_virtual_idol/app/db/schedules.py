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


def insert_schedule(db: Connection, idol_number: int, title: str, starts_at: str) -> Row | None:
    with db:
        return db.execute("""
            INSERT INTO schedules (idol_number, title, kind, starts_at)
            VALUES (?, ?, '일반 일정', ?)
            ON CONFLICT(idol_number, starts_at) DO NOTHING
            RETURNING id, idol_number, title, starts_at
        """, (idol_number, title, starts_at)).fetchone()

from sqlite3 import Connection, Row

from app.db import photos


def history(db: Connection, user_id: int, idol_number: int) -> list[Row]:
    return db.execute("""
        SELECT role, content, photo_url FROM chat_messages
        WHERE user_id = ? AND idol_number = ? ORDER BY id
    """, (user_id, idol_number)).fetchall()


def recent_messages(db: Connection, user_id: int, idol_number: int) -> list[Row]:
    rows = db.execute("""
        SELECT role, content FROM chat_messages
        WHERE user_id = ? AND idol_number = ? ORDER BY id DESC LIMIT 10
    """, (user_id, idol_number)).fetchall()
    return rows[::-1]


def save_exchange(
    db: Connection, user_id: int, idol_number: int, message: str, reply: str,
    photo_url: str | None, photo_slot: str | None,
) -> None:
    with db:
        db.executemany("""
            INSERT INTO chat_messages (user_id, idol_number, role, content, photo_url)
            VALUES (?, ?, ?, ?, ?)
        """, [
            (user_id, idol_number, "user", message, None),
            (user_id, idol_number, "assistant", reply, photo_url),
        ])
        if photo_slot is not None:
            photos.complete_photo(db, photo_slot)

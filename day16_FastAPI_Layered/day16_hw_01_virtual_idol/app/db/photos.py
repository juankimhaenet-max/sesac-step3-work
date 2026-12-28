from sqlite3 import Connection


def reserve_photo(db: Connection, user_id: int, day: str, slot: str, now: int) -> bool:
    # The write transaction covers both counting and reserving a slot.
    with db:
        db.execute("""
            DELETE FROM photo_deliveries
            WHERE user_id = ? AND completed = 0 AND reserved_at < ?
        """, (user_id, now - 600))
        count = db.execute("""
            SELECT COUNT(*) FROM photo_deliveries WHERE user_id = ? AND day = ?
        """, (user_id, day)).fetchone()[0]
        if count >= 3:
            return False
        db.execute("""
            INSERT INTO photo_deliveries (slot, user_id, day, reserved_at)
            VALUES (?, ?, ?, ?)
        """, (slot, user_id, day, now))
    return True


def complete_photo(db: Connection, slot: str) -> None:
    db.execute("UPDATE photo_deliveries SET completed = 1 WHERE slot = ?", (slot,))


def release_photo(db: Connection, slot: str) -> None:
    with db:
        db.execute("DELETE FROM photo_deliveries WHERE slot = ? AND completed = 0", (slot,))

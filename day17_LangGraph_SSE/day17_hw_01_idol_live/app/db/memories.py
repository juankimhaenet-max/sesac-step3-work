from sqlite3 import Connection, Row


def list_memories(db: Connection, user_id: int) -> list[Row]:
    return db.execute(
        "SELECT id, idol_number, content FROM memories WHERE user_id = ? ORDER BY id",
        (user_id,),
    ).fetchall()


def delete_memory(db: Connection, memory_id: int, user_id: int) -> bool | None:
    with db:
        deleted = db.execute(
            "DELETE FROM memories WHERE id = ? AND user_id = ?", (memory_id, user_id)
        )
        if deleted.rowcount == 1:
            return True
        exists = db.execute("SELECT 1 FROM memories WHERE id = ?", (memory_id,)).fetchone()
        return False if exists else None


def list_idol_memories(db: Connection, user_id: int, idol_number: int) -> list[Row]:
    return db.execute("""
        SELECT content FROM memories WHERE user_id = ? AND idol_number = ? ORDER BY id
    """, (user_id, idol_number)).fetchall()


def save_memory(db: Connection, user_id: int, idol_number: int, content: str) -> None:
    with db:
        db.execute("""
            INSERT INTO memories (user_id, idol_number, content)
            SELECT ?, ?, ?
            WHERE NOT EXISTS (
                SELECT 1 FROM memories WHERE user_id = ? AND idol_number = ? AND content = ?
            )
        """, (user_id, idol_number, content, user_id, idol_number, content))

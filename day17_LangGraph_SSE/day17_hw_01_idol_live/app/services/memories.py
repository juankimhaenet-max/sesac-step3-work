from sqlite3 import Connection

from app.db import memories


def list_memories(db: Connection, user_id: int) -> list[dict]:
    return [dict(row) for row in memories.list_memories(db, user_id)]


def delete_memory(db: Connection, memory_id: int, user_id: int) -> bool | None:
    return memories.delete_memory(db, memory_id, user_id)

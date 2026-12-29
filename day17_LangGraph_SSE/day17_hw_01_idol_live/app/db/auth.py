from sqlite3 import Connection, Row


def find_user(db: Connection, username: str) -> Row | None:
    return db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def insert_user(
    db: Connection, username: str, nickname: str, password_hash: str, role: str
) -> bool:
    with db:
        result = db.execute(
            "INSERT INTO users (username, nickname, password_hash, role) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(username) DO NOTHING",
            (username, nickname, password_hash, role),
        )
    return result.rowcount == 1


def insert_session(db: Connection, token_hash: str, user_id: int, expires_at: float) -> None:
    with db:
        db.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
            (token_hash, user_id, expires_at),
        )


def find_session_user(db: Connection, token_hash: str, now: float) -> Row | None:
    return db.execute("""
        SELECT users.id, users.nickname, users.role
        FROM sessions JOIN users ON users.id = sessions.user_id
        WHERE sessions.token_hash = ? AND sessions.expires_at > ?
    """, (token_hash, now)).fetchone()

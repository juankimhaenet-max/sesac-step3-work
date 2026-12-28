from datetime import datetime, timedelta, timezone
from sqlite3 import Connection

from app.core.security import hash_password, hash_token, new_token, verify_password
from app.db import auth

SESSION_LIFETIME = timedelta(hours=24)


def ensure_manager(db: Connection) -> None:
    if auth.find_user(db, "manager") is None:
        auth.insert_user(db, "manager", "매니저", hash_password("manager1234"), "manager")


def register(db: Connection, username: str, password: str, nickname: str) -> dict | None:
    if not auth.insert_user(db, username, nickname, hash_password(password), "fan"):
        return None
    return {"nickname": nickname, "role": "fan"}


def login(db: Connection, username: str, password: str) -> str | None:
    user = auth.find_user(db, username)
    if user is None or not verify_password(password, user["password_hash"]):
        return None
    token = new_token()
    expires_at = (datetime.now(timezone.utc) + SESSION_LIFETIME).timestamp()
    auth.insert_session(db, hash_token(token), user["id"], expires_at)
    return token


def get_session_user(db: Connection, token: str) -> dict | None:
    user = auth.find_session_user(db, hash_token(token), datetime.now(timezone.utc).timestamp())
    return dict(user) if user is not None else None

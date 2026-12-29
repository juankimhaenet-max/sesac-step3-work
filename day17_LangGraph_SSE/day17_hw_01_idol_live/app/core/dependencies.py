from collections.abc import Iterator
from pathlib import Path
from sqlite3 import Connection
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db.database import connect
from app.services import auth

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
DB_PATH = PROJECT_DIR / "idol.db"


def get_db() -> Iterator[Connection]:
    db = connect(DB_PATH)
    try:
        yield db
    finally:
        db.close()


Database = Annotated[Connection, Depends(get_db)]
bearer = HTTPBearer(auto_error=False)


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def get_current_user(
    db: Database,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> dict:
    if credentials is not None:
        user = auth.get_session_user(db, credentials.credentials)
        if user is not None:
            return user
    raise unauthorized("토큰이 없거나 올바르지 않거나 만료되었습니다.")


CurrentUser = Annotated[dict, Depends(get_current_user)]


def require_manager(user: CurrentUser) -> None:
    if user["role"] != "manager":
        raise HTTPException(403, "매니저만 일정을 등록할 수 있습니다.")

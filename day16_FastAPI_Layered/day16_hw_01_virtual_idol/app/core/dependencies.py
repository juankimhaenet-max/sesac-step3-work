from collections.abc import Iterator
from pathlib import Path
from sqlite3 import Connection

from app.db.database import connect

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
DB_PATH = PROJECT_DIR / "idol.db"


def get_db() -> Iterator[Connection]:
    db = connect(DB_PATH)
    try:
        yield db
    finally:
        db.close()

import json
from sqlite3 import Connection, Row

from app.db import idols


def with_image_url(row: Row) -> dict:
    result = dict(row)
    result["image_url"] = "/profiles/" + result.pop("image")
    return result


def list_idols(db: Connection) -> list[dict]:
    return [with_image_url(row) for row in idols.list_idols(db)]


def get_idol(db: Connection, idol_number: int) -> dict | None:
    row = idols.find_idol(db, idol_number)
    if row is None:
        return None
    result = with_image_url(row)
    result["likes"] = json.loads(result["likes"])
    return result

from sqlite3 import Connection, Row


def list_idols(db: Connection) -> list[Row]:
    return db.execute("SELECT idol_number, name, image FROM idols ORDER BY idol_number").fetchall()


def find_idol(db: Connection, idol_number: int) -> Row | None:
    return db.execute(
        "SELECT * FROM idols WHERE idol_number = ?", (idol_number,)
    ).fetchone()

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

KST = timezone(timedelta(hours=9))


def connect(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize(path: Path, data_dir: Path) -> None:
    idols = json.loads((data_dir / "idols.json").read_text(encoding="utf-8"))
    schedules = json.loads((data_dir / "schedules.json").read_text(encoding="utf-8"))
    with closing(connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS idols (
                idol_number INTEGER PRIMARY KEY,
                name TEXT NOT NULL, image TEXT NOT NULL, age INTEGER NOT NULL,
                personality TEXT NOT NULL, speaking_style TEXT NOT NULL,
                world TEXT NOT NULL, look TEXT NOT NULL, likes TEXT NOT NULL,
                catchphrase TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                nickname TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('fan', 'manager'))
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                content TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS memories_user_id ON memories(user_id);
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                photo_url TEXT
            );
            CREATE INDEX IF NOT EXISTS chat_user_idol ON chat_messages(user_id, idol_number, id);
            CREATE TABLE IF NOT EXISTS photo_deliveries (
                slot TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                day TEXT NOT NULL,
                reserved_at INTEGER NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS photo_user_day ON photo_deliveries(user_id, day);
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY,
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                title TEXT NOT NULL, kind TEXT NOT NULL, starts_at TEXT NOT NULL,
                UNIQUE (idol_number, starts_at)
            );
        """)
        db.executemany("""
            INSERT INTO idols VALUES (
                :idol_number, :name, :image, :age, :personality, :speaking_style,
                :world, :look, :likes, :catchphrase
            ) ON CONFLICT(idol_number) DO NOTHING
        """, [
            {**idol, "likes": json.dumps(idol["likes"], ensure_ascii=False)}
            for idol in idols
        ])
        for schedule in schedules:
            starts_at = datetime.fromisoformat(schedule["starts_at"])
            if starts_at.tzinfo is None:
                starts_at = starts_at.replace(tzinfo=KST)
            db.execute("""
                INSERT INTO schedules (id, idol_number, title, kind, starts_at)
                VALUES (:schedule_number, :idol_number, :title, :kind, :starts_at)
                ON CONFLICT(id) DO NOTHING
            """, {**schedule, "starts_at": starts_at.astimezone(KST).isoformat()})

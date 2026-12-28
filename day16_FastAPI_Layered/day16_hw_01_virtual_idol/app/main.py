import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.agents.idol import build_agent
from app.api import auth, chat, idols, manager, memories, schedules
from app.core.dependencies import DATA_DIR, DB_PATH, PROJECT_DIR
from app.core.settings import load_settings
from app.db.database import connect, initialize
from app.services.auth import ensure_manager

PHOTO_DIR = PROJECT_DIR / "photos"
logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    initialize(DB_PATH, DATA_DIR)
    with closing(connect(DB_PATH)) as db:
        ensure_manager(db)
    app.state.db_path = DB_PATH
    app.state.photo_dir = PHOTO_DIR
    PHOTO_DIR.mkdir(exist_ok=True)
    settings = load_settings()
    key = settings.upstage_api_key
    app.state.chat_agent = build_agent(key) if key and key.get_secret_value().strip() else None
    yield


app = FastAPI(title="버추얼 아이돌 API", lifespan=lifespan)
app.include_router(idols.router)
app.include_router(schedules.router)
app.include_router(auth.router)
app.include_router(memories.router)
app.include_router(manager.router)
app.include_router(chat.router)
app.mount("/photos", StaticFiles(directory=PHOTO_DIR, check_dir=False), name="photos")
app.mount("/profiles", StaticFiles(directory=DATA_DIR / "profiles"), name="profiles")

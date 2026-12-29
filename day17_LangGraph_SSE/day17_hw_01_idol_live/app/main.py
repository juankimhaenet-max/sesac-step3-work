import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing
from hmac import compare_digest

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.agents.idol import build_agent, build_model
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
    model = build_model(key) if key and key.get_secret_value().strip() else None
    app.state.chat_agent = build_agent(model) if model is not None else None
    app.state.stream_planner = build_agent(model, run_limit=5) if model is not None else None
    app.state.final_model = model
    yield


app = FastAPI(title="버추얼 아이돌 API", lifespan=lifespan)


@app.middleware("http")
async def require_bridge_key(request: Request, call_next):
    key = os.environ.get("IDOL_BRIDGE_TOKEN")
    if key:
        supplied = request.headers.get("x-idol-bridge-token", "")
        if not compare_digest(supplied.encode("utf-8"), key.encode("utf-8")):
            return JSONResponse({"detail": "허용된 웹 연결이 필요합니다."}, status_code=403)
    return await call_next(request)


app.include_router(idols.router)
app.include_router(schedules.router)
app.include_router(auth.router)
app.include_router(memories.router)
app.include_router(manager.router)
app.include_router(chat.router)
app.mount("/photos", StaticFiles(directory=PHOTO_DIR, check_dir=False), name="photos")
app.mount("/profiles", StaticFiles(directory=DATA_DIR / "profiles"), name="profiles")

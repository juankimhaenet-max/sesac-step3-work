from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import auth, idols, manager, memories, schedules
from app.core.dependencies import DATA_DIR, DB_PATH
from app.db.database import connect, initialize
from app.services.auth import ensure_manager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    initialize(DB_PATH, DATA_DIR)
    with closing(connect(DB_PATH)) as db:
        ensure_manager(db)
    yield


app = FastAPI(title="버추얼 아이돌 API", lifespan=lifespan)
app.include_router(idols.router)
app.include_router(schedules.router)
app.include_router(auth.router)
app.include_router(memories.router)
app.include_router(manager.router)
app.mount("/profiles", StaticFiles(directory=DATA_DIR / "profiles"), name="profiles")

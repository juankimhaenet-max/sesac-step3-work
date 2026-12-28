from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import idols, schedules
from app.core.dependencies import DATA_DIR, DB_PATH
from app.db.database import initialize


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    initialize(DB_PATH, DATA_DIR)
    yield


app = FastAPI(title="버추얼 아이돌 API", lifespan=lifespan)
app.include_router(idols.router)
app.include_router(schedules.router)
app.mount("/profiles", StaticFiles(directory=DATA_DIR / "profiles"), name="profiles")

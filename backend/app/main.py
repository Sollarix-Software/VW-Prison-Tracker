from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import engine, Base
from app.redis_client import get_redis, close_redis
from app.routers import agent, bosses, players, catacombs, auth, websocket, bot, status, factions
from app.routers import settings as settings_router
from app.routers import group_chats
from app.routers import admin
from app.tasks.online_status import run_online_status_poller

settings = get_settings()


_poller_task = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _poller_task
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await get_redis()
    import asyncio
    _poller_task = asyncio.create_task(run_online_status_poller())
    yield
    if _poller_task:
        _poller_task.cancel()
    await close_redis()
    await engine.dispose()


app = FastAPI(
    title=settings.app_title,
    version="0.1.0",
    description="VimeWorld Prison Tracker — Backend API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug else ["https://sollarix.su", "https://www.sollarix.su"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agent.router)
app.include_router(bosses.router)
app.include_router(players.router)
app.include_router(catacombs.router)
app.include_router(auth.router)
app.include_router(websocket.router)
app.include_router(bot.router)
app.include_router(status.router)
app.include_router(factions.router)
app.include_router(settings_router.router)
app.include_router(group_chats.router)
app.include_router(admin.router)


@app.get("/health", tags=["meta"])
async def health():
    return {"status": "ok"}

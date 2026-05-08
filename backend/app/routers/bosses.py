"""
GET /api/bosses — текущие таймеры боссов
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import timedelta

from app.database import get_db
from app.redis_client import get_redis, get_boss_kill_ts
from app.schemas import BossOut
from app.models import Boss

router = APIRouter(prefix="/api/bosses", tags=["bosses"])


@router.get("", response_model=list[BossOut])
async def get_bosses(db: AsyncSession = Depends(get_db)):
    redis = await get_redis()
    result = await db.execute(select(Boss).order_by(Boss.name))
    bosses = result.scalars().all()

    now = datetime.now(tz=timezone.utc)
    out = []
    for boss in bosses:
        # Пробуем получить время убийства из Redis (актуальнее)
        killed_ts = await get_boss_kill_ts(redis, boss.id)
        if killed_ts:
            last_killed_at = datetime.fromtimestamp(killed_ts, tz=timezone.utc)
        else:
            last_killed_at = boss.last_killed_at

        spawn_at = None
        seconds_until_spawn = None
        if last_killed_at:
            spawn_at = last_killed_at + timedelta(seconds=boss.cooldown_seconds)
            seconds_until_spawn = max(0.0, (spawn_at - now).total_seconds())

        out.append(BossOut(
            id=boss.id,
            name=boss.name,
            cooldown_seconds=boss.cooldown_seconds,
            last_killed_at=last_killed_at,
            spawn_at=spawn_at,
            seconds_until_spawn=seconds_until_spawn,
        ))

    return out

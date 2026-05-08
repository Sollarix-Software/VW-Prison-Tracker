"""
GET /api/status — общий статус системы: живой ли Log Agent, когда последние данные
"""
import time
from datetime import datetime, timezone
from fastapi import APIRouter

from app.redis_client import get_redis, get_agent_last_seen, AGENT_LAST_SEEN_TTL
from app.schemas import AgentStatusOut

router = APIRouter(prefix="/api/status", tags=["status"])


@router.get("/agent", response_model=AgentStatusOut)
async def agent_status():
    """
    Возвращает статус Log Agent:
    - `online: true`  — агент прислал событие менее чем AGENT_LAST_SEEN_TTL секунд назад
    - `online: false` — агент молчит (упал, сервер перезагрузился, потеря сети)
    - `last_seen_at`  — когда был последний сигнал (UTC datetime)
    - `seconds_ago`   — сколько секунд прошло с последнего события
    """
    redis = await get_redis()
    last_seen_ts = await get_agent_last_seen(redis)

    if last_seen_ts is None:
        return AgentStatusOut(online=False, last_seen_at=None, seconds_ago=None)

    now_ts = time.time()
    seconds_ago = now_ts - last_seen_ts
    online = seconds_ago <= AGENT_LAST_SEEN_TTL

    last_seen_at = datetime.fromtimestamp(last_seen_ts, tz=timezone.utc)

    return AgentStatusOut(
        online=online,
        last_seen_at=last_seen_at,
        seconds_ago=round(seconds_ago, 1),
    )

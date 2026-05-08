"""
Фоновая задача: опрос VimeWorld API каждые 5 минут для получения онлайн-статуса
игроков у которых есть подписки с notify_when != 'always'.

Сохраняет:  online_status:{username} -> "1" / "0"  (TTL 6 мин)

Запускается через asyncio.create_task() в FastAPI lifespan.
"""
from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

import httpx
from sqlalchemy import select

from app.config import get_settings
from app.database import AsyncSessionLocal
from app.models import TgSubscription, User
from app.redis_client import get_redis

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)
settings = get_settings()

ONLINE_STATUS_KEY = "online_status:{username}"
ONLINE_STATUS_TTL = 360  # 6 минут (чуть больше интервала)
POLL_INTERVAL = 300       # 5 минут
BATCH_SIZE = 10           # VimeWorld API принимает до 10 имён за раз


async def _fetch_online_batch(usernames: list[str]) -> dict[str, bool]:
    """Запрашивает онлайн-статус пакета игроков через VimeWorld API."""
    if not usernames:
        return {}

    names_str = ",".join(usernames)
    url = f"{settings.vimeworld_api_base}/user/name/{names_str}"
    headers = {"Accept": "application/json"}
    if settings.vimeworld_api_key:
        headers["Authorization"] = f"Bearer {settings.vimeworld_api_key}"

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code != 200:
                return {}
            data = resp.json()
            if not isinstance(data, list):
                return {}
            return {
                item["username"].lower(): bool(item.get("online", False))
                for item in data
                if "username" in item
            }
    except Exception as e:
        logger.warning("VimeWorld API error (online status batch): %s", e)
        return {}


async def _poll_once():
    """Один цикл: собираем уникальные ники → пакетный запрос → пишем в Redis."""
    async with AsyncSessionLocal() as db:
        # Ники игроков с подписками, у которых notify_when != 'always'
        result = await db.execute(
            select(User.vime_username)
            .join(TgSubscription, TgSubscription.user_id == User.id)
            .where(TgSubscription.notify_when != "always")
            .distinct()
        )
        usernames = [row[0] for row in result.all() if row[0]]

    if not usernames:
        return

    redis = await get_redis()

    # Пакетная обработка по BATCH_SIZE
    for i in range(0, len(usernames), BATCH_SIZE):
        batch = usernames[i : i + BATCH_SIZE]
        online_map = await _fetch_online_batch(batch)

        for username in batch:
            is_online = online_map.get(username.lower(), False)
            key = ONLINE_STATUS_KEY.format(username=username.lower())
            await redis.set(key, "1" if is_online else "0", ex=ONLINE_STATUS_TTL)

        # Небольшая пауза между пакетами чтобы не долбить API
        if i + BATCH_SIZE < len(usernames):
            await asyncio.sleep(0.5)

    logger.debug("Online status updated for %d players", len(usernames))


async def get_player_online(username: str) -> bool | None:
    """
    Возвращает онлайн-статус из Redis-кэша.
    None — данных нет (кэш устарел или notify_when == 'always').
    """
    redis = await get_redis()
    key = ONLINE_STATUS_KEY.format(username=username.lower())
    val = await redis.get(key)
    if val is None:
        return None
    return val == "1"


async def run_online_status_poller():
    """Бесконечный цикл — запускается в lifespan FastAPI."""
    logger.info("Online-status poller started (interval=%ds)", POLL_INTERVAL)
    while True:
        try:
            await _poll_once()
        except Exception as e:
            logger.exception("Online-status poller error: %s", e)
        await asyncio.sleep(POLL_INTERVAL)

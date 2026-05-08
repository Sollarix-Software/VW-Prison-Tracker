import json
from typing import Any
import redis.asyncio as aioredis
from app.config import get_settings

settings = get_settings()

_redis: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    return _redis


async def close_redis():
    global _redis
    if _redis:
        await _redis.aclose()
        _redis = None


BOSS_LAST_KILL_KEY = "boss:last_kill:{boss_id}"
BOSS_COOLDOWN_KEY = "boss:cooldown:{boss_id}"


async def set_boss_kill(redis: aioredis.Redis, boss_id: int, killed_at_ts: float, cooldown_sec: int):
    key = BOSS_LAST_KILL_KEY.format(boss_id=boss_id)
    await redis.set(key, killed_at_ts, ex=cooldown_sec + 60)


async def get_boss_kill_ts(redis: aioredis.Redis, boss_id: int) -> float | None:
    key = BOSS_LAST_KILL_KEY.format(boss_id=boss_id)
    val = await redis.get(key)
    return float(val) if val is not None else None


VIME_USER_CACHE_KEY = "vime:user:{username}"
VIME_CACHE_TTL = 3600


async def cache_vime_user(redis: aioredis.Redis, username: str, data: dict):
    key = VIME_USER_CACHE_KEY.format(username=username.lower())
    await redis.set(key, json.dumps(data), ex=VIME_CACHE_TTL)


async def get_cached_vime_user(redis: aioredis.Redis, username: str) -> dict | None:
    key = VIME_USER_CACHE_KEY.format(username=username.lower())
    val = await redis.get(key)
    return json.loads(val) if val else None


AGENT_LAST_SEEN_KEY = "agent:last_seen"
AGENT_LAST_SEEN_TTL = 300


async def touch_agent_last_seen(redis: aioredis.Redis, ts: float | None = None):
    import time
    value = ts if ts is not None else time.time()
    await redis.set(AGENT_LAST_SEEN_KEY, value, ex=AGENT_LAST_SEEN_TTL)


async def get_agent_last_seen(redis: aioredis.Redis) -> float | None:
    val = await redis.get(AGENT_LAST_SEEN_KEY)
    return float(val) if val is not None else None


WS_CHANNEL = "ws:broadcast"


async def publish_event(redis: aioredis.Redis, event_type: str, payload: Any):
    message = json.dumps({"type": event_type, "data": payload})
    await redis.publish(WS_CHANNEL, message)

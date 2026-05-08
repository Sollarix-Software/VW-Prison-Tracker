from __future__ import annotations

import httpx
from app.config import get_settings
from app.redis_client import cache_vime_user, get_cached_vime_user

settings = get_settings()


def _make_headers() -> dict[str, str]:
    headers: dict[str, str] = {"Accept": "application/json"}
    if settings.vimeworld_api_key:
        headers["Authorization"] = f"Bearer {settings.vimeworld_api_key}"
    return headers


async def _get(path: str) -> dict | list | None:
    url = f"{settings.vimeworld_api_base}{path}"
    async with httpx.AsyncClient(timeout=10, headers=_make_headers()) as client:
        resp = await client.get(url)
        if resp.status_code == 200:
            return resp.json()
        return None


async def verify_auth_token(token: str) -> dict | None:
    return await _get(f"/misc/token/{token}")


async def get_user_by_name(redis, username: str) -> dict | None:
    cached = await get_cached_vime_user(redis, username)
    if cached:
        return cached

    data = await _get(f"/user/name/{username}")
    if data and isinstance(data, list) and len(data) > 0:
        user_data = data[0]
        await cache_vime_user(redis, username, user_data)
        return user_data
    return None


async def get_user_by_id(redis, vime_id: int) -> dict | None:
    data = await _get(f"/user/{vime_id}")
    if data and isinstance(data, list) and len(data) > 0:
        user_data = data[0]
        username = user_data.get("username", "")
        if username:
            await cache_vime_user(redis, username, user_data)
        return user_data
    return None


def get_head_url(username: str) -> str:
    return f"{settings.vimeworld_skin_base}/helm/{username}.png"


def get_skin_url(username: str) -> str:
    return f"{settings.vimeworld_skin_base}/raw/{username}.png"

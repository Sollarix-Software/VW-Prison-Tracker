"""
Клиент для обращения к REST API бэкенда.
Все методы возвращают уже распакованные данные (dict / list).
"""
import httpx
from bot.config import get_bot_settings

settings = get_bot_settings()


def _headers() -> dict:
    """Заголовки для запросов к /api/bot/* (требует X-Api-Key)."""
    return {"X-Api-Key": settings.agent_api_key}


async def _get(path: str, params: dict | None = None, auth: bool = False) -> dict | list | None:
    async with httpx.AsyncClient(base_url=settings.backend_url, timeout=10) as client:
        resp = await client.get(path, params=params, headers=_headers() if auth else {})
        resp.raise_for_status()
        return resp.json()


async def _post(path: str, json: dict | None = None, auth: bool = False) -> dict | None:
    async with httpx.AsyncClient(base_url=settings.backend_url, timeout=10) as client:
        resp = await client.post(path, json=json, headers=_headers() if auth else {})
        resp.raise_for_status()
        return resp.json()


async def _delete(path: str, auth: bool = False) -> dict | None:
    async with httpx.AsyncClient(base_url=settings.backend_url, timeout=10) as client:
        resp = await client.delete(path, headers=_headers() if auth else {})
        resp.raise_for_status()
        return resp.json()


# ──── Боссы ──────────────────────────────────────────────────────────────────

async def fetch_bosses() -> list[dict]:
    """Возвращает список боссов с таймерами (публичный эндпоинт)."""
    data = await _get("/api/bosses")
    return data or []


# ──── Рекорды катакомб ────────────────────────────────────────────────────────

async def fetch_catacomb_records(catacomb_type: str | None = None) -> list[dict]:
    params = {"type": catacomb_type} if catacomb_type else {}
    data = await _get("/api/catacombs/records", params=params)
    return data or []


async def fetch_catacomb_types() -> list[dict]:
    data = await _get("/api/catacombs/types")
    return data or []


# ──── Активные игроки ─────────────────────────────────────────────────────────

async def fetch_active_players(limit: int = 10) -> list[dict]:
    data = await _get("/api/players/active", params={"limit": limit})
    return data or []


# ──── Подписки (защищённые /api/bot/* эндпоинты) ────────────────────────────

async def fetch_subscriptions(tg_id: int) -> list[dict]:
    data = await _get(f"/api/bot/subscriptions/{tg_id}", auth=True)
    return data or []


async def subscribe(tg_id: int, boss_id: int, notify_before_min: int = 10) -> dict:
    return await _post("/api/bot/subscribe", json={
        "tg_id": tg_id,
        "boss_id": boss_id,
        "notify_before_min": notify_before_min,
    }, auth=True)


async def unsubscribe(tg_id: int, boss_id: int) -> dict:
    return await _delete(f"/api/bot/subscriptions/{tg_id}/{boss_id}", auth=True)


async def update_notify_time(tg_id: int, boss_id: int, notify_before_min: int) -> dict:
    return await _post("/api/bot/notify_time", json={
        "tg_id": tg_id,
        "boss_id": boss_id,
        "notify_before_min": notify_before_min,
    }, auth=True)


async def link_tg_account(code: str, tg_id: int, tg_username: str | None) -> dict:
    """POST /api/auth/link-tg — привязываем tg_id к аккаунту VimeWorld через код с сайта."""
    return await _post("/api/auth/link-tg", json={
        "code": code,
        "tg_id": tg_id,
        "tg_username": tg_username,
    }, auth=True)


async def fetch_user_by_tg(tg_id: int) -> dict | None:
    """GET /api/bot/user/{tg_id} — проверяем есть ли аккаунт у этого tg_id."""
    try:
        return await _get(f"/api/bot/user/{tg_id}", auth=True)
    except Exception:
        return None


# ──── Группы ─────────────────────────────────────────────────────────────────

async def register_group(
    tg_id: int, chat_id: int, chat_title: str, chat_username: str | None
) -> dict:
    """Регистрируем группу в бэкенде (вызывается из /register в группе)."""
    return await _post("/api/bot/register-group", json={
        "tg_id": tg_id,
        "chat_id": chat_id,
        "chat_title": chat_title,
        "chat_username": chat_username,
    }, auth=True)


async def get_groups(tg_id: int) -> list[dict]:
    """Получаем список групп пользователя (для /mygroups)."""
    data = await _get(f"/api/bot/groups/{tg_id}", auth=True)
    return data or []

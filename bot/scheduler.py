"""
Планировщик уведомлений о боссах.

Логика:
- Каждые SCHEDULER_INTERVAL секунд проверяем всех боссов.
- Для каждого босса вычисляем seconds_until_spawn.
- Берём все подписки (tg_id, boss_id, notify_before_min, notify_when).
- Если осталось <= notify_before_min * 60 секунд И уведомление ещё не было отправлено
  в этот "окно" — отправляем (с учётом notify_when / онлайн-статуса).
- Аналогично для групповых чатов (simple и detailed режимы).

Для дедупликации используем Redis-ключ:
  notif_sent:{boss_id}:{tg_id}
  notif_sent_group:{boss_id}:{chat_id}
"""
import asyncio
import logging

import httpx
import redis.asyncio as aioredis
from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest

from bot.config import get_bot_settings
from bot.api_client import fetch_bosses

logger = logging.getLogger(__name__)
settings = get_bot_settings()

SENT_KEY = "notif_sent:{boss_id}:{tg_id}"
SENT_GROUP_KEY = "notif_sent_group:{boss_id}:{chat_id}"
ONLINE_STATUS_KEY = "online_status:{username}"


async def _get_all_subscriptions() -> list[dict]:
    """Получаем все личные подписки через backend API с авторизацией."""
    async with httpx.AsyncClient(base_url=settings.backend_url, timeout=10) as client:
        resp = await client.get(
            "/api/bot/all_subscriptions",
            headers={"X-Api-Key": settings.agent_api_key},
        )
        resp.raise_for_status()
        return resp.json() or []


async def _get_all_group_chats() -> list[dict]:
    """Получаем все активные групповые чаты с подписками."""
    async with httpx.AsyncClient(base_url=settings.backend_url, timeout=10) as client:
        resp = await client.get(
            "/api/bot/all_groups",
            headers={"X-Api-Key": settings.agent_api_key},
        )
        resp.raise_for_status()
        return resp.json() or []


async def _check_online(redis: aioredis.Redis, username: str | None, notify_when: str) -> bool:
    """
    Проверяет нужно ли отправлять с учётом notify_when.
    True — отправить, False — пропустить.
    """
    if notify_when == "always" or not username:
        return True

    key = ONLINE_STATUS_KEY.format(username=username.lower())
    val = await redis.get(key)
    if val is None:
        # Нет кэша — считаем что надо отправить (safe fallback)
        return True

    is_online = val == "1"
    if notify_when == "online_only":
        return is_online
    if notify_when == "offline_only":
        return not is_online
    return True


async def _mark_group_inactive(chat_id: int):
    """Помечаем группу как неактивную через backend API."""
    try:
        async with httpx.AsyncClient(base_url=settings.backend_url, timeout=5) as client:
            await client.post(
                "/api/bot/mark-group-inactive",
                json={"chat_id": chat_id},
                headers={"X-Api-Key": settings.agent_api_key},
            )
    except Exception:
        pass


async def run_scheduler(bot: Bot, redis: aioredis.Redis):
    """Основной цикл планировщика."""
    logger.info("Планировщик уведомлений запущен (интервал: %ds)", settings.scheduler_interval)

    while True:
        try:
            await _tick(bot, redis)
        except Exception as e:
            logger.exception("Ошибка в планировщике: %s", e)
        await asyncio.sleep(settings.scheduler_interval)


async def _tick(bot: Bot, redis: aioredis.Redis):
    bosses = await fetch_bosses()
    if not bosses:
        return

    boss_map = {b["id"]: b for b in bosses}

    # ── Личные уведомления ──────────────────────────────────────────────────
    try:
        all_subs = await _get_all_subscriptions()
    except Exception as e:
        logger.warning("Не удалось получить подписки: %s", e)
        all_subs = []

    for sub in all_subs:
        tg_id = sub["tg_id"]
        boss_id = sub["boss_id"]
        notify_before_min = sub.get("notify_before_min", 10)
        notify_when = sub.get("notify_when", "always")
        vime_username = sub.get("vime_username")

        boss = boss_map.get(boss_id)
        if not boss:
            continue

        seconds_until = boss.get("seconds_until_spawn")
        if seconds_until is None:
            continue

        notify_window_sec = notify_before_min * 60
        if not (0 < seconds_until <= notify_window_sec):
            continue

        redis_key = SENT_KEY.format(boss_id=boss_id, tg_id=tg_id)
        if await redis.exists(redis_key):
            continue

        # Проверяем онлайн-фильтр
        if not await _check_online(redis, vime_username, notify_when):
            continue

        try:
            mins_left = int(seconds_until // 60)
            secs_left = int(seconds_until % 60)
            time_str = f"{mins_left}м {secs_left}с" if mins_left else f"{secs_left}с"

            text = (
                f"🔔 <b>{boss['name']}</b> появится через <b>{time_str}</b>!\n"
                f"Готовьтесь к бою! ⚔️"
            )
            await bot.send_message(tg_id, text, parse_mode="HTML")
            logger.info("Уведомление tg_id=%d, boss=%s, осталось=%ds",
                        tg_id, boss["name"], seconds_until)
            await redis.set(redis_key, "1", ex=notify_window_sec + 60)

        except Exception as e:
            logger.warning("Не удалось отправить уведомление tg_id=%d: %s", tg_id, e)

    # ── Групповые уведомления ──────────────────────────────────────────────
    try:
        all_groups = await _get_all_group_chats()
    except Exception as e:
        logger.warning("Не удалось получить группы: %s", e)
        all_groups = []

    for group in all_groups:
        chat_id = group["chat_id"]
        notify_mode = group.get("notify_mode", "simple")
        group_broken = False

        if notify_mode == "simple":
            notify_before_min = group.get("notify_before_min", 10)
            for boss in bosses:
                if group_broken:
                    break
                boss_id = boss["id"]
                seconds_until = boss.get("seconds_until_spawn")
                if seconds_until is None:
                    continue
                notify_window_sec = notify_before_min * 60
                if not (0 < seconds_until <= notify_window_sec):
                    continue

                redis_key = SENT_GROUP_KEY.format(boss_id=boss_id, chat_id=chat_id)
                if await redis.exists(redis_key):
                    continue

                try:
                    mins_left = int(seconds_until // 60)
                    secs_left = int(seconds_until % 60)
                    time_str = f"{mins_left}м {secs_left}с" if mins_left else f"{secs_left}с"
                    text = (
                        f"🔔 <b>{boss['name']}</b> появится через <b>{time_str}</b>!\n"
                        f"Готовьтесь к бою! ⚔️"
                    )
                    await bot.send_message(chat_id, text, parse_mode="HTML")
                    await redis.set(redis_key, "1", ex=notify_window_sec + 60)
                except (TelegramForbiddenError, TelegramBadRequest) as e:
                    logger.warning("Группа %d недоступна, деактивируем: %s", chat_id, e)
                    await _mark_group_inactive(chat_id)
                    group_broken = True
                except Exception as e:
                    logger.warning("Ошибка отправки в группу %d: %s", chat_id, e)

        else:  # detailed
            group_subs = group.get("subscriptions", [])
            for gs in group_subs:
                if group_broken:
                    break
                if not gs.get("enabled", True):
                    continue

                boss_id = gs["boss_id"]
                notify_before_min = gs.get("notify_before_min", 10)
                thread_id = gs.get("thread_id")

                boss = boss_map.get(boss_id)
                if not boss:
                    continue

                seconds_until = boss.get("seconds_until_spawn")
                if seconds_until is None:
                    continue

                notify_window_sec = notify_before_min * 60
                if not (0 < seconds_until <= notify_window_sec):
                    continue

                redis_key = SENT_GROUP_KEY.format(boss_id=boss_id, chat_id=chat_id)
                if await redis.exists(redis_key):
                    continue

                try:
                    mins_left = int(seconds_until // 60)
                    secs_left = int(seconds_until % 60)
                    time_str = f"{mins_left}м {secs_left}с" if mins_left else f"{secs_left}с"
                    text = (
                        f"🔔 <b>{boss['name']}</b> появится через <b>{time_str}</b>!\n"
                        f"Готовьтесь к бою! ⚔️"
                    )
                    send_kwargs: dict = {"parse_mode": "HTML"}
                    if thread_id:
                        send_kwargs["message_thread_id"] = thread_id

                    await bot.send_message(chat_id, text, **send_kwargs)
                    await redis.set(redis_key, "1", ex=notify_window_sec + 60)
                except (TelegramForbiddenError, TelegramBadRequest) as e:
                    logger.warning("Группа %d недоступна: %s", chat_id, e)
                    await _mark_group_inactive(chat_id)
                    group_broken = True
                except Exception as e:
                    logger.warning("Ошибка детальной отправки в группу %d: %s", chat_id, e)


async def send_boss_killed_notification(bot: Bot, redis: aioredis.Redis, boss_id: int, boss_name: str):
    """
    Вызывается из backend (через Pub/Sub) когда босс убит.
    Уведомляет всех подписчиков о том что босс убит.
    """
    try:
        all_subs = await _get_all_subscriptions()
    except Exception as e:
        logger.warning("Не удалось получить подписки для killed: %s", e)
        return

    subs_for_boss = [s for s in all_subs if s["boss_id"] == boss_id]

    for sub in subs_for_boss:
        tg_id = sub["tg_id"]
        try:
            text = (
                f"💀 <b>{boss_name}</b> был убит!\n"
                f"Следующий спаун через КД. Таймер запущен."
            )
            await bot.send_message(tg_id, text, parse_mode="HTML")
        except Exception as e:
            logger.warning("Ошибка отправки killed-уведомления tg_id=%d: %s", tg_id, e)

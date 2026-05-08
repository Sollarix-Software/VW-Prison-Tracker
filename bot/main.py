"""
Главная точка входа бота.
Запуск: python -m bot.main  (из папки Sollarix/)
"""
import asyncio
import logging

import redis.asyncio as aioredis
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage

from bot.config import get_bot_settings
from bot.handlers import (
    start_router, bosses_router, subscribe_router,
    records_router, players_router, groups_router,
    link_router,
)
from bot.scheduler import run_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_bot_settings()


async def main():
    logger.info("Запуск Sollarix Bot...")

    # Redis для FSM-хранилища и планировщика
    redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    storage = RedisStorage(redis=aioredis.from_url(settings.redis_url))

    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=storage)

    # Регистрируем роутеры
    dp.include_router(start_router)
    dp.include_router(bosses_router)
    dp.include_router(subscribe_router)
    dp.include_router(records_router)
    dp.include_router(players_router)
    dp.include_router(groups_router)
    dp.include_router(link_router)

    # Запускаем планировщик параллельно с polling
    scheduler_task = asyncio.create_task(run_scheduler(bot, redis))

    try:
        logger.info("Bot started. Polling...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        scheduler_task.cancel()
        await redis.aclose()
        await bot.session.close()
        logger.info("Bot stopped.")


if __name__ == "__main__":
    asyncio.run(main())

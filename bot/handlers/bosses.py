"""
/bosses — текущие таймеры всех боссов.
"""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.api_client import fetch_bosses
from bot.formatters import format_bosses

router = Router(name="bosses")


@router.message(Command("bosses"))
async def cmd_bosses(message: Message):
    try:
        bosses = await fetch_bosses()
        text = format_bosses(bosses)
    except Exception as e:
        text = f"⚠️ Не удалось получить данные о боссах: {e}"
    await message.answer(text, parse_mode="HTML")

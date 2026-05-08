"""
/players — топ активных игроков чата.
"""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.api_client import fetch_active_players
from bot.formatters import format_players

router = Router(name="players")


@router.message(Command("players"))
async def cmd_players(message: Message):
    try:
        players = await fetch_active_players(limit=10)
        text = format_players(players)
    except Exception as e:
        text = f"⚠️ Не удалось получить данные об игроках: {e}"
    await message.answer(text, parse_mode="HTML")

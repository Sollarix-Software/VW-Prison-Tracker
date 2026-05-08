"""
/records [тип] — топ рекордов катакомб.
Использование:
  /records          — показать рекорды по всем катакомбам (топ-10)
  /records вампир   — рекорды по катакомбе, содержащей слово "вампир" (поиск без учёта регистра)
"""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.api_client import fetch_catacomb_records, fetch_catacomb_types
from bot.formatters import format_records

router = Router(name="records")


@router.message(Command("records"))
async def cmd_records(message: Message):
    args = (message.text or "").split(maxsplit=1)
    query = args[1].strip().lower() if len(args) > 1 else None

    try:
        if query:
            # Ищем тип катакомбы по подстроке
            types = await fetch_catacomb_types()
            matched = [t for t in types if query in t["name"].lower() or query in t["display_name"].lower()]
            if not matched:
                await message.answer(
                    f"❌ Катакомба <b>{query}</b> не найдена.\n\n"
                    f"Доступные типы:\n" +
                    "\n".join(f"• {t['display_name']}" for t in types),
                    parse_mode="HTML",
                )
                return
            cat = matched[0]
            records = await fetch_catacomb_records(cat["name"])
            text = format_records(records, cat_type=cat["display_name"])
        else:
            records = await fetch_catacomb_records()
            text = format_records(records)
    except Exception as e:
        text = f"⚠️ Ошибка при получении рекордов: {e}"

    await message.answer(text, parse_mode="HTML")

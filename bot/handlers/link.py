"""
/link <CODE> — привязка Telegram аккаунта к профилю VimeWorld на Sollarix.

Флоу:
  1. Пользователь заходит на sollarix.su/dashboard
  2. Нажимает "Привязать Telegram" → получает 6-значный код
  3. Пишет боту: /link A1B2C3
  4. Бот вызывает POST /api/auth/link-tg → бэкенд привязывает tg_id к аккаунту
"""
import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.api_client import link_tg_account

logger = logging.getLogger(__name__)
router = Router(name="link")


@router.message(Command("link"))
async def cmd_link(message: Message):
    """Привязать Telegram аккаунт через код с сайта."""
    args = (message.text or "").split(maxsplit=1)

    if len(args) < 2 or not args[1].strip():
        await message.answer(
            "🔗 <b>Привязка Telegram</b>\n\n"
            "Получи код на <a href='https://sollarix.su/dashboard'>sollarix.su/dashboard</a> "
            "и введи его:\n\n"
            "<code>/link КОД</code>\n\n"
            "Пример: <code>/link A1B2C3</code>",
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        return

    code = args[1].strip().upper()
    tg_id = message.from_user.id
    tg_username = message.from_user.username  # может быть None

    try:
        result = await link_tg_account(code, tg_id, tg_username)
        vime_username = result.get("vime_username", "игрок")
        await message.answer(
            f"✅ <b>Telegram привязан!</b>\n\n"
            f"Аккаунт <b>{vime_username}</b> теперь связан с этим Telegram.\n"
            f"Теперь ты будешь получать уведомления о боссах 🔔",
            parse_mode="HTML",
        )
        logger.info("Linked tg_id=%d (@%s) → vime=%s", tg_id, tg_username, vime_username)

    except Exception as e:
        err = str(e)
        if "404" in err or "not found" in err.lower():
            await message.answer(
                "❌ <b>Код не найден или истёк</b>\n\n"
                "Получи новый код на <a href='https://sollarix.su/dashboard'>sollarix.su/dashboard</a>.",
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
        elif "409" in err:
            await message.answer(
                "⚠️ <b>Этот Telegram уже привязан к другому аккаунту</b>\n\n"
                "Если это ошибка — напиши нам: admin@sollarix.su",
                parse_mode="HTML",
            )
        else:
            await message.answer(
                "❌ Ошибка привязки. Попробуй позже или напиши: admin@sollarix.su",
                parse_mode="HTML",
            )
            logger.warning("link_tg error tg_id=%d code=%s: %s", tg_id, code, e)

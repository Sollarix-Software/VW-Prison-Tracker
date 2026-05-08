"""
Управление групповыми чатами.

Команды (в личке бота):
  /addgroup  — инструкция как добавить группу
  /mygroups  — список зарегистрированных групп

В групповом чате:
  /register  — зарегистрировать группу (только для администраторов)
"""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, ChatMemberAdministrator, ChatMemberOwner

from bot.api_client import register_group, get_groups

router = Router(name="groups")


# ──── /addgroup (личка) ───────────────────────────────────────────────────────

@router.message(Command("addgroup"), F.chat.type == "private")
async def cmd_addgroup(message: Message):
    bot_info = await message.bot.get_me()
    text = (
        f"📋 <b>Как добавить групповой чат:</b>\n\n"
        f"1. Добавь @{bot_info.username} в свою группу как администратора\n"
        f"   (или с правом отправки сообщений)\n\n"
        f"2. Зайди в группу и напиши:\n"
        f"   <code>/register</code>\n\n"
        f"3. Бот проверит твои права администратора и зарегистрирует группу\n\n"
        f"4. После регистрации настрой уведомления на сайте в разделе\n"
        f"   <b>Личный кабинет → Групповые чаты</b>"
    )
    await message.answer(text, parse_mode="HTML")


# ──── /mygroups (личка) ──────────────────────────────────────────────────────

@router.message(Command("mygroups"), F.chat.type == "private")
async def cmd_mygroups(message: Message):
    tg_id = message.from_user.id
    try:
        groups = await get_groups(tg_id)
    except Exception as e:
        await message.answer(f"⚠️ Ошибка: {e}")
        return

    if not groups:
        await message.answer(
            "У вас нет зарегистрированных групп.\n"
            "Используйте /addgroup чтобы добавить группу.",
        )
        return

    lines = ["📋 <b>Ваши группы:</b>\n"]
    for g in groups:
        mode_label = "📝 Детальный" if g["notify_mode"] == "detailed" else "⚡ Простой"
        title = g["chat_title"]
        lines.append(f"• <b>{title}</b> — {mode_label} режим")

    lines.append("\nНастройте уведомления на сайте в <b>Личном кабинете</b>.")
    await message.answer("\n".join(lines), parse_mode="HTML")


# ──── /register (в группе) ───────────────────────────────────────────────────

@router.message(Command("register"), F.chat.type.in_({"group", "supergroup"}))
async def cmd_register_group(message: Message):
    """
    Регистрирует группу. Проверяет что вызвавший является администратором.
    """
    chat = message.chat
    user = message.from_user

    # Проверяем права через getChatMember
    try:
        member = await message.bot.get_chat_member(chat.id, user.id)
    except Exception as e:
        await message.answer(f"⚠️ Не удалось проверить права: {e}")
        return

    if not isinstance(member, (ChatMemberAdministrator, ChatMemberOwner)):
        await message.answer(
            "❌ Только администраторы группы могут регистрировать её для уведомлений."
        )
        return

    # Отправляем на бэкенд
    try:
        result = await register_group(
            tg_id=user.id,
            chat_id=chat.id,
            chat_title=chat.title or "Без названия",
            chat_username=chat.username,
        )
    except Exception as e:
        err = str(e)
        if "не привязан" in err or "Not linked" in err or "404" in err:
            await message.answer(
                "❌ Твой аккаунт VimeWorld не привязан к Telegram.\n"
                "Зайди на сайт → <b>Личный кабинет</b> и привяжи аккаунт.",
                parse_mode="HTML",
            )
        else:
            await message.answer(f"⚠️ Ошибка регистрации: {e}")
        return

    vime_username = result.get("vime_username", "неизвестно")
    await message.answer(
        f"✅ Группа <b>{chat.title}</b> успешно зарегистрирована!\n\n"
        f"Владелец: <b>{vime_username}</b>\n\n"
        f"Настройте уведомления на сайте в разделе\n"
        f"<b>Личный кабинет → Групповые чаты</b>",
        parse_mode="HTML",
    )

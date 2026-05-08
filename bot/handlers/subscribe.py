"""
Подписки на уведомления о боссах.

Команды:
  /subscribe          — показывает список боссов для подписки (инлайн-кнопки)
  /unsubscribe        — показывает список подписок для отписки
  /notify             — настроить время уведомления (за X минут)
  /mysubs             — список текущих подписок

Callback data формат:
  sub:boss_id          — подписаться на босса
  unsub:boss_id        — отписаться от босса
  notify_set:boss_id:minutes — установить время уведомления
  notify_ask:boss_id   — спросить за сколько минут уведомлять
"""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardButton, InlineKeyboardMarkup,
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.api_client import (
    fetch_bosses, fetch_subscriptions,
    subscribe, unsubscribe, update_notify_time,
)
from bot.formatters import format_subscriptions

router = Router(name="subscribe")

# Варианты времени уведомлений (в минутах)
NOTIFY_OPTIONS = [1, 3, 5, 10, 15, 30]


class NotifyState(StatesGroup):
    waiting_custom_minutes = State()  # ожидаем ввод кастомного времени


# ──── Вспомогательные функции ────────────────────────────────────────────────

def _bosses_keyboard(bosses: list[dict], action: str) -> InlineKeyboardMarkup:
    """Строит клавиатуру со списком боссов."""
    buttons = [
        [InlineKeyboardButton(
            text=f"🐲 {b['name']}",
            callback_data=f"{action}:{b['id']}"
        )]
        for b in bosses
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def _notify_keyboard(boss_id: int, current: int) -> InlineKeyboardMarkup:
    """Клавиатура выбора времени уведомлений."""
    rows = []
    row = []
    for mins in NOTIFY_OPTIONS:
        label = f"✅ {mins} мин" if mins == current else f"{mins} мин"
        row.append(InlineKeyboardButton(
            text=label,
            callback_data=f"notify_set:{boss_id}:{mins}"
        ))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    rows.append([InlineKeyboardButton(
        text="✏️ Своё значение",
        callback_data=f"notify_ask:{boss_id}"
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ──── /subscribe ─────────────────────────────────────────────────────────────

@router.message(Command("subscribe"))
async def cmd_subscribe(message: Message):
    try:
        bosses = await fetch_bosses()
        if not bosses:
            await message.answer("Список боссов пуст.")
            return

        tg_id = message.from_user.id
        subs = await fetch_subscriptions(tg_id)
        subbed_ids = {s["boss_id"] for s in subs}

        # Разделяем боссов на подписанных и нет
        available = [b for b in bosses if b["id"] not in subbed_ids]
        already = [b for b in bosses if b["id"] in subbed_ids]

        if not available:
            await message.answer(
                "✅ Вы уже подписаны на всех боссов!\n"
                "Используйте /mysubs для просмотра подписок.",
                parse_mode="HTML",
            )
            return

        already_text = ""
        if already:
            already_text = "\n<i>Уже подписаны: " + ", ".join(b["name"] for b in already) + "</i>"

        await message.answer(
            f"🔔 <b>Выберите босса для подписки:</b>{already_text}",
            reply_markup=_bosses_keyboard(available, "sub"),
            parse_mode="HTML",
        )
    except Exception as e:
        await message.answer(f"⚠️ Ошибка: {e}")


@router.callback_query(F.data.startswith("sub:"))
async def cb_subscribe(call: CallbackQuery):
    boss_id = int(call.data.split(":")[1])
    tg_id = call.from_user.id
    try:
        bosses = await fetch_bosses()
        boss = next((b for b in bosses if b["id"] == boss_id), None)
        boss_name = boss["name"] if boss else f"Босс #{boss_id}"

        await subscribe(tg_id, boss_id, notify_before_min=10)

        # После подписки предлагаем настроить время
        await call.message.edit_text(
            f"✅ Подписка на <b>{boss_name}</b> оформлена!\n\n"
            f"⏰ За сколько минут уведомлять?",
            reply_markup=_notify_keyboard(boss_id, current=10),
            parse_mode="HTML",
        )
    except Exception as e:
        await call.answer(f"Ошибка: {e}", show_alert=True)


# ──── /unsubscribe ────────────────────────────────────────────────────────────

@router.message(Command("unsubscribe"))
async def cmd_unsubscribe(message: Message):
    tg_id = message.from_user.id
    try:
        subs = await fetch_subscriptions(tg_id)
        if not subs:
            await message.answer(
                "У вас нет активных подписок.",
                parse_mode="HTML",
            )
            return

        bosses = await fetch_bosses()
        subbed_bosses = [b for b in bosses if b["id"] in {s["boss_id"] for s in subs}]

        await message.answer(
            "🔕 <b>Выберите босса для отписки:</b>",
            reply_markup=_bosses_keyboard(subbed_bosses, "unsub"),
            parse_mode="HTML",
        )
    except Exception as e:
        await message.answer(f"⚠️ Ошибка: {e}")


@router.callback_query(F.data.startswith("unsub:"))
async def cb_unsubscribe(call: CallbackQuery):
    boss_id = int(call.data.split(":")[1])
    tg_id = call.from_user.id
    try:
        bosses = await fetch_bosses()
        boss = next((b for b in bosses if b["id"] == boss_id), None)
        boss_name = boss["name"] if boss else f"Босс #{boss_id}"

        await unsubscribe(tg_id, boss_id)
        await call.message.edit_text(
            f"🔕 Вы отписались от <b>{boss_name}</b>.",
            parse_mode="HTML",
        )
    except Exception as e:
        await call.answer(f"Ошибка: {e}", show_alert=True)


# ──── /notify ─────────────────────────────────────────────────────────────────

@router.message(Command("notify"))
async def cmd_notify(message: Message):
    tg_id = message.from_user.id
    try:
        subs = await fetch_subscriptions(tg_id)
        if not subs:
            await message.answer(
                "У вас нет активных подписок.\n"
                "Используйте /subscribe для подписки.",
            )
            return

        bosses = await fetch_bosses()
        subbed_bosses = [b for b in bosses if b["id"] in {s["boss_id"] for s in subs}]

        await message.answer(
            "⏰ <b>Для какого босса настроить время уведомления?</b>",
            reply_markup=_bosses_keyboard(subbed_bosses, "notify_boss"),
            parse_mode="HTML",
        )
    except Exception as e:
        await message.answer(f"⚠️ Ошибка: {e}")


@router.callback_query(F.data.startswith("notify_boss:"))
async def cb_notify_boss(call: CallbackQuery):
    boss_id = int(call.data.split(":")[1])
    tg_id = call.from_user.id
    try:
        subs = await fetch_subscriptions(tg_id)
        sub = next((s for s in subs if s["boss_id"] == boss_id), None)
        current = sub["notify_before_min"] if sub else 10

        bosses = await fetch_bosses()
        boss = next((b for b in bosses if b["id"] == boss_id), None)
        boss_name = boss["name"] if boss else f"Босс #{boss_id}"

        await call.message.edit_text(
            f"⏰ <b>{boss_name}</b> — выберите за сколько минут уведомлять:",
            reply_markup=_notify_keyboard(boss_id, current),
            parse_mode="HTML",
        )
    except Exception as e:
        await call.answer(f"Ошибка: {e}", show_alert=True)


@router.callback_query(F.data.startswith("notify_set:"))
async def cb_notify_set(call: CallbackQuery):
    _, boss_id_str, mins_str = call.data.split(":")
    boss_id = int(boss_id_str)
    mins = int(mins_str)
    tg_id = call.from_user.id
    try:
        await update_notify_time(tg_id, boss_id, mins)
        bosses = await fetch_bosses()
        boss = next((b for b in bosses if b["id"] == boss_id), None)
        boss_name = boss["name"] if boss else f"Босс #{boss_id}"

        await call.message.edit_text(
            f"✅ Буду уведомлять за <b>{mins} мин</b> до спауна <b>{boss_name}</b>.",
            parse_mode="HTML",
        )
    except Exception as e:
        await call.answer(f"Ошибка: {e}", show_alert=True)


@router.callback_query(F.data.startswith("notify_ask:"))
async def cb_notify_ask(call: CallbackQuery, state: FSMContext):
    boss_id = int(call.data.split(":")[1])
    await state.set_state(NotifyState.waiting_custom_minutes)
    await state.update_data(boss_id=boss_id)
    await call.message.edit_text(
        "✏️ Введите количество минут (от 1 до 120):",
    )


@router.message(NotifyState.waiting_custom_minutes)
async def process_custom_minutes(message: Message, state: FSMContext):
    data = await state.get_data()
    boss_id = data["boss_id"]
    tg_id = message.from_user.id

    text = (message.text or "").strip()
    if not text.isdigit() or not (1 <= int(text) <= 120):
        await message.answer("❌ Введите целое число от 1 до 120.")
        return

    mins = int(text)
    await state.clear()

    try:
        await update_notify_time(tg_id, boss_id, mins)
        bosses = await fetch_bosses()
        boss = next((b for b in bosses if b["id"] == boss_id), None)
        boss_name = boss["name"] if boss else f"Босс #{boss_id}"

        await message.answer(
            f"✅ Буду уведомлять за <b>{mins} мин</b> до спауна <b>{boss_name}</b>.",
            parse_mode="HTML",
        )
    except Exception as e:
        await message.answer(f"⚠️ Ошибка: {e}")


# ──── /mysubs ─────────────────────────────────────────────────────────────────

@router.message(Command("mysubs"))
async def cmd_mysubs(message: Message):
    tg_id = message.from_user.id
    try:
        subs = await fetch_subscriptions(tg_id)
        bosses = await fetch_bosses()
        text = format_subscriptions(subs, bosses)
    except Exception as e:
        text = f"⚠️ Ошибка: {e}"
    await message.answer(text, parse_mode="HTML")

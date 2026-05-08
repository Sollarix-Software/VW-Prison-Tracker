"""
/start — приветствие и список команд.
"""
from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

router = Router(name="start")

WELCOME_TEXT = (
    "👋 <b>Привет! Я Sollarix Bot</b>\n\n"
    "Слежу за боссами и рекордами катакомб на <b>VimeWorld Prison</b>.\n\n"
    "<b>Команды:</b>\n"
    "🐲 /bosses — таймеры всех боссов\n"
    "🔔 /subscribe — подписаться на уведомления о боссе\n"
    "🔕 /unsubscribe — отписаться от босса\n"
    "⏰ /notify — настроить время уведомления\n"
    "🏆 /records — топ рекордов катакомб\n"
    "💬 /players — топ активных игроков\n"
    "📋 /mysubs — мои подписки\n"
    "🔗 /link — привязать Telegram к аккаунту Sollarix\n"
    "❓ /help — эта справка"
)


@router.message(CommandStart())
@router.message(Command("help"))
async def cmd_start(message: Message):
    await message.answer(WELCOME_TEXT, parse_mode="HTML")

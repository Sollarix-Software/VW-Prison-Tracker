"""
Парсер строк лог-файла Minecraft.

Обрабатывает три типа событий:
  • boss_kill      — убийство босса
  • chat_message   — сообщение в чате [G]
  • catacomb_run   — прохождение катакомб
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, date, timezone, timedelta
import time as _time


# ──── Регулярные выражения ─────────────────────────────────────────────────

# [17:32:39] [Client thread/INFO]: [CHAT] Королевский зомби был повержен за 1 минуту 52 секунды! Нападавшие получили ценные сокровища!
# [17:43:40] [Client thread/INFO]: [CHAT] Все Всадники апокалипсиса были повержены за 11 секунд! Нападавшие получили ценные сокровища!
# [13:53:33] [Client thread/INFO]: [CHAT] Рыло было повержено за 13 секунд! Нападавшие получили ценные сокровища!
# [13:57:00] [Client thread/INFO]: [CHAT] Коровка из Коровёнки была повержена за 45 секунд! Нападавшие получили ценные сокровища!
_RE_BOSS_KILL = re.compile(
    r"\[(\d{2}:\d{2}:\d{2})\] \[Client thread/INFO\]: \[CHAT\] "
    r"(?:Все )?(.+?) (?:был повержен|была повержена|было повержено|были повержены) "
    r"за .+?! Нападавшие получили ценные сокровища!"
)

# [17:46:49] [Client thread/INFO]: [CHAT] [G] <xtra> [---] AcuGero ⭐ [Lv34]: текст
# [17:46:54] [Client thread/INFO]: [CHAT] [G] <xtra> [byrmalda] 5egor2 [Белый Lv32]: текст
_RE_CHAT = re.compile(
    r"\[(?P<time>\d{2}:\d{2}:\d{2})\] \[Client thread/INFO\]: \[CHAT\] "
    r"\[G\]\s+(?:(?:<[^>]+>|\[[^\]]+\])\s+)*(?P<player>[a-zA-Z0-9_]+).*?\[(?:\S+\s+)?Lv\d+\]:\s+(?P<message>.*)"
)

# [21:36:03] [Client thread/INFO]: [CHAT] Группа игрока MISHA_MOTOBLOCK прошла Вампирские катакомбы за 16 минут 4 секунды
# [22:02:18] [Client thread/INFO]: [CHAT] Группа игрока psychomorphosis ❉ прошла Зазеркалье за 14 минут 36 секунд
_RE_CATACOMB = re.compile(
    r"\[(?P<time>\d{2}:\d{2}:\d{2})\] \[Client thread/INFO\]: \[CHAT\] "
    r"Группа игрока (?P<player>.+?) прошла (?P<dungeon>.+?) "
    r"за (?:(?P<minutes>\d+) минут\w* )?(?P<seconds>\d+) секунд\w*"
)

# [01:40:42] ... [CHAT] Центральная точка была захвачена фракцией Афро на 2 часа
# [00:11:41] ... [CHAT] Точка в Александрийской библиотеке была захвачена фракцией Афро на 6 часов
_RE_FACTION_CAPTURE = re.compile(
    r"\[(\d{2}:\d{2}:\d{2})\] \[Client thread/INFO\]: \[CHAT\] "
    r"(.+?) была захвачена фракцией (.+?) на (\d+) час"
)


# ──── Датаклассы событий ───────────────────────────────────────────────────

@dataclass
class BossKillEvent:
    boss_name: str
    killed_at: datetime


@dataclass
class ChatMessageEvent:
    player_name: str
    message: str
    sent_at: datetime


@dataclass
class CatacombRunEvent:
    player_name: str
    dungeon_name: str
    duration_sec: int
    finished_at: datetime


@dataclass
class FactionCaptureEvent:
    faction_name: str
    point_name: str
    captured_at: datetime
    duration_hours: int


@dataclass
class ChatMessageBatchEvent:
    events: list[ChatMessageEvent]


ParsedEvent = BossKillEvent | ChatMessageEvent | CatacombRunEvent | FactionCaptureEvent | ChatMessageBatchEvent


# ──── Парсер ──────────────────────────────────────────────────────────────

def _parse_time(time_str: str, log_date: date) -> datetime:
    """Конвертируем HH:MM:SS + дату лога → datetime UTC.
    
    Время в логе — локальное время машины игрока.
    Конвертируем через системный timezone (самый надёжный способ).
    """
    h, m, s = map(int, time_str.split(':'))
    # Создаём naive datetime в локальном времени
    local_dt = datetime(log_date.year, log_date.month, log_date.day, h, m, s)
    # Определяем UTC-offset текущей машины
    local_offset = _time.timezone if (_time.daylight == 0) else _time.altzone
    utc_offset = timedelta(seconds=-local_offset)
    # Помечаем как aware и конвертируем в UTC
    aware_local = local_dt.replace(tzinfo=timezone(utc_offset))
    return aware_local.astimezone(timezone.utc)


def parse_line(line: str, log_date: date | None = None) -> ParsedEvent | None:
    """
    Парсим одну строку лога.
    Возвращает событие или None если строка нас не интересует.

    :param line: строка из latest.log
    :param log_date: дата лога (по умолчанию сегодня)
    """
    if log_date is None:
        log_date = date.today()

    line = line.rstrip()

    # Быстрая отсечка — нас интересуют только [CHAT] строки
    if "[CHAT]" not in line:
        return None

    # Boss kill
    m = _RE_BOSS_KILL.search(line)
    if m:
        return BossKillEvent(
            boss_name=m.group(2).strip(),
            killed_at=_parse_time(m.group(1), log_date),
        )

    # Catacomb run (проверяем РАНЬШЕ чата, так как тоже CHAT)
    m = _RE_CATACOMB.search(line)
    if m:
        minutes = int(m.group("minutes")) if m.group("minutes") else 0
        seconds = int(m.group("seconds"))
        duration_sec = minutes * 60 + seconds
        return CatacombRunEvent(
            player_name=m.group("player").strip(),
            dungeon_name=m.group("dungeon").strip(),
            duration_sec=duration_sec,
            finished_at=_parse_time(m.group("time"), log_date),
        )

    # Chat message
    m = _RE_CHAT.search(line)
    if m:
        return ChatMessageEvent(
            player_name=m.group("player"),
            message=m.group("message"),
            sent_at=_parse_time(m.group("time"), log_date),
        )

    # Faction capture
    m = _RE_FACTION_CAPTURE.search(line)
    if m:
        return FactionCaptureEvent(
            point_name=m.group(2).strip(),
            faction_name=m.group(3).strip(),
            duration_hours=int(m.group(4)),
            captured_at=_parse_time(m.group(1), log_date),
        )

    return None

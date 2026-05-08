"""
Вспомогательные функции форматирования сообщений бота.
"""
from datetime import datetime, timezone


def fmt_seconds(total: int | float) -> str:
    """Превращает секунды в читаемую строку: 1ч 23м 45с."""
    total = int(total)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}ч {m}м {s}с"
    if m:
        return f"{m}м {s}с"
    return f"{s}с"


def boss_status_icon(seconds_until: float | None) -> str:
    if seconds_until is None:
        return "❓"
    if seconds_until <= 0:
        return "✅"
    if seconds_until < 300:
        return "🔥"
    return "⏳"


def format_bosses(bosses: list[dict]) -> str:
    if not bosses:
        return "Список боссов пуст."

    lines = ["<b>🐲 Боссы VimeWorld Prison</b>\n"]
    for b in bosses:
        icon = boss_status_icon(b.get("seconds_until_spawn"))
        name = b["name"]
        until = b.get("seconds_until_spawn")

        if until is None:
            status = "нет данных"
        elif until <= 0:
            status = "<b>ДОСТУПЕН</b> 🟢"
        else:
            status = f"через <b>{fmt_seconds(until)}</b>"

        cd_h, cd_rem = divmod(b["cooldown_seconds"], 3600)
        cd_m = cd_rem // 60
        cd_str = f"{cd_h}ч {cd_m}м" if cd_h else f"{cd_m}м"
        lines.append(f"{icon} <b>{name}</b> — {status}  <i>(КД: {cd_str})</i>")

    return "\n".join(lines)


def format_records(records: list[dict], cat_type: str | None = None) -> str:
    if not records:
        return "Рекордов пока нет."

    title = f"🏆 Рекорды — <b>{cat_type}</b>" if cat_type else "🏆 Рекорды катакомб (топ-10)"
    lines = [title + "\n"]
    medals = ["🥇", "🥈", "🥉"]
    for i, r in enumerate(records[:10]):
        medal = medals[i] if i < 3 else f"  {i+1}."
        dur = fmt_seconds(r["duration_sec"])
        player = r["player_name"]
        dungeon = r.get("catacomb_type", {}).get("display_name", "")
        dungeon_str = f" | {dungeon}" if dungeon and not cat_type else ""
        lines.append(f"{medal} <b>{player}</b> — {dur}{dungeon_str}")

    return "\n".join(lines)


def format_players(players: list[dict]) -> str:
    if not players:
        return "Нет активных игроков."

    lines = ["💬 <b>Топ активных игроков в чате</b>\n"]
    medals = ["🥇", "🥈", "🥉"]
    for i, p in enumerate(players[:10]):
        medal = medals[i] if i < 3 else f"  {i+1}."
        name = p["player_name"]
        count = p["message_count"]
        lines.append(f"{medal} <b>{name}</b> — {count} сообщ.")

    return "\n".join(lines)


def format_subscriptions(subs: list[dict], bosses: list[dict]) -> str:
    boss_map = {b["id"]: b["name"] for b in bosses}
    if not subs:
        return "У вас нет активных подписок.\nИспользуйте /subscribe для подписки на босса."

    lines = ["🔔 <b>Ваши подписки</b>\n"]
    for s in subs:
        boss_name = boss_map.get(s["boss_id"], f"Босс #{s['boss_id']}")
        mins = s["notify_before_min"]
        lines.append(f"• <b>{boss_name}</b> — за <b>{mins} мин</b> до спауна")

    return "\n".join(lines)

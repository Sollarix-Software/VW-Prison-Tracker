"""
Интерактивный CLI для управления бэкендом Sollarix.
Запускается параллельно с watcher'ом в отдельном потоке.

Команды:
  bosses                         — список боссов и их КД
  cd <boss> <секунды>            — изменить КД босса
  cd <boss> <Nh> [Nm] [Ns]      — изменить КД в формате 2h30m
  reset <boss>                   — сбросить таймер (босс жив)
  players                        — список топ игроков чата
  del player <nick>              — удалить игрока из всех топов
  del run <id>                   — удалить запись прохождения катакомбы
  users                          — список зарегистрированных пользователей
  unlink <vime_username>         — отвязать Telegram от аккаунта VimeWorld
  unlink tg <tg_id>              — отвязать по tg_id
  help                           — список команд
  exit / quit                    — выход
"""
from __future__ import annotations

import asyncio
import re
import sys
import logging
from typing import Any

import httpx

from agent.config import Config

logger = logging.getLogger(__name__)

BANNER = """
╔══════════════════════════════════════════╗
║     Sollarix Admin CLI  (type 'help')    ║
╚══════════════════════════════════════════╝"""

HELP_TEXT = """
Команды:
  bosses                    — список боссов с КД
  cd <boss> <сек>           — изменить КД (в секундах)
  cd <boss> <Xh[Ym][Zs]>   — изменить КД (2h30m, 1h, 45m, 90s)
  reset <boss>              — сбросить таймер (босс жив)
  spawn <boss> <минуты>     — установить время до респавна босса (в минутах)
  players                   — топ активных игроков чата
  del player <ник>          — удалить игрока из всех топов
  del run <id>              — удалить запись прохождения катакомбы
  users                     — список пользователей Sollarix
  unlink <vime_ник>         — отвязать Telegram от VimeWorld аккаунта
  unlink tg <tg_id>         — отвязать по Telegram ID
  debug                     — включить/выключить режим отладки (логирование)
  debug-lite                — показывать только захваченные сообщения
  help                      — эта справка
  exit / quit               — выход
"""


def _parse_duration(s: str) -> int | None:
    """Парсит '2h30m', '90s', '3600', '1h' → секунды."""
    s = s.strip().lower()
    # Чистое число
    if s.isdigit():
        return int(s)
    # Формат XhYmZs
    pattern = r'^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$'
    m = re.match(pattern, s)
    if m and any(m.groups()):
        h = int(m.group(1) or 0)
        mi = int(m.group(2) or 0)
        se = int(m.group(3) or 0)
        total = h * 3600 + mi * 60 + se
        return total if total > 0 else None
    return None


def _fmt_seconds(s: int) -> str:
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    parts = []
    if h: parts.append(f"{h}h")
    if m: parts.append(f"{m}m")
    if sec: parts.append(f"{sec}s")
    return " ".join(parts) or "0s"


def _col(text: str, code: str) -> str:
    """ANSI color helper."""
    codes = {"r": "31", "g": "32", "y": "33", "c": "36", "b": "34", "m": "35", "w": "37", "dim": "2"}
    return f"\033[{codes.get(code, '0')}m{text}\033[0m"


class AdminCLI:
    def __init__(self, config: Config):
        self._base = config.backend_url.rstrip("/")
        self._headers = {
            "X-Api-Key": config.api_key,
            "Content-Type": "application/json",
        }

    async def _get(self, path: str) -> Any:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.get(f"{self._base}{path}", headers=self._headers)
            r.raise_for_status()
            return r.json()

    async def _post(self, path: str, body: dict) -> Any:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(f"{self._base}{path}", json=body, headers=self._headers)
            r.raise_for_status()
            return r.json()

    async def _delete(self, path: str) -> Any:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.delete(f"{self._base}{path}", headers=self._headers)
            r.raise_for_status()
            return r.json()

    # ── Команды ──────────────────────────────────────────────────────────────

    async def cmd_bosses(self):
        bosses = await self._get("/api/admin/bosses")
        print()
        print(f"  {'#':<4} {'Босс':<28} {'КД':>10}  {'Последнее убийство'}")
        print("  " + "─" * 70)
        for i, b in enumerate(bosses, 1):
            last = b["last_killed_at"][:19].replace("T", " ") if b["last_killed_at"] else "—"
            cd_human = _col(b["cooldown_human"], "c")
            print(f"  {i:<4} {b['name']:<28} {cd_human:>18}  {_col(last, 'dim')}")
        print()

    async def cmd_cd(self, parts: list[str]):
        # cd <boss_word(s)> <duration>
        if len(parts) < 3:
            print(_col("  Использование: cd <boss> <сек | Xh[Ym][Zs]>", "y"))
            return
        # Последний токен — длительность, всё до него — имя босса
        duration_str = parts[-1]
        boss_name = " ".join(parts[1:-1])
        secs = _parse_duration(duration_str)
        if secs is None:
            print(_col(f"  Не могу распарсить длительность: '{duration_str}'", "r"))
            return
        res = await self._post("/api/admin/boss/cooldown", {
            "boss_name": boss_name,
            "cooldown_seconds": secs,
        })
        old = _fmt_seconds(res["old_cooldown"])
        new = _col(res["human"], "g")
        print(f"  ✅ {_col(res['boss'], 'c')}: КД {_col(old, 'dim')} → {new}")

    async def cmd_reset(self, parts: list[str]):
        if len(parts) < 2:
            print(_col("  Использование: reset <boss>", "y"))
            return
        boss_name = " ".join(parts[1:])
        res = await self._post("/api/admin/boss/reset", {"boss_name": boss_name})
        print(f"  ✅ {_col(res['boss'], 'c')} — {_col(res['status'], 'g')}")

    async def cmd_spawn(self, parts: list[str]):
        if len(parts) < 3:
            print(_col("  Использование: spawn <boss> <минуты>", "y"))
            return
        try:
            minutes = float(parts[-1].replace(',', '.'))
        except ValueError:
            print(_col("  Время должно быть числом (например, 15 или 2.5)", "r"))
            return
        boss_name = " ".join(parts[1:-1])
        res = await self._post("/api/admin/boss/respawn", {"boss_name": boss_name, "minutes": minutes})
        print(f"  ✅ {_col(res['boss'], 'c')} появится через {_col(str(res['spawns_in_minutes']), 'g')} минут")

    async def cmd_del_player(self, name: str):
        res = await self._delete(f"/api/admin/player/{name}")
        print(f"  ✅ Удалён {_col(res['player'], 'c')}: "
              f"чат={_col(str(res['chat_rows_deleted']), 'y')}, "
              f"катакомбы={_col(str(res['catacomb_runs_deleted']), 'y')}")

    async def cmd_del_run(self, run_id: str):
        if not run_id.isdigit():
            print(_col("  run_id должен быть числом", "r"))
            return
        res = await self._delete(f"/api/admin/catacomb/{run_id}")
        print(f"  ✅ Прохождение #{_col(str(res['deleted_run_id']), 'c')} удалено")

    async def cmd_users(self):
        users = await self._get("/api/admin/users")
        print()
        print(f"  {'#':<4} {'VimeWorld':<24} {'Ранг':<12} {'Telegram'}")
        print("  " + "─" * 65)
        for i, u in enumerate(users, 1):
            tg = f"@{u['tg_username']}" if u.get("tg_username") else (
                f"id:{u['tg_id']}" if u.get("tg_id") else _col("не привязан", "dim")
            )
            rank = _col(u.get("vime_rank") or "—", "m")
            print(f"  {i:<4} {_col(u['vime_username'], 'c'):<34} {rank:<20} {tg}")
        print()

    async def cmd_unlink(self, parts: list[str]):
        if len(parts) < 2:
            print(_col("  Использование: unlink <vime_ник> | unlink tg <tg_id>", "y"))
            return
        if parts[1].lower() == "tg":
            if len(parts) < 3 or not parts[2].isdigit():
                print(_col("  Использование: unlink tg <tg_id>", "y"))
                return
            body = {"vime_username": "", "tg_id": int(parts[2])}
        else:
            body = {"vime_username": " ".join(parts[1:]), "tg_id": None}

        res = await self._post("/api/admin/unlink-tg", body)
        tg_info = f"@{res['unlinked_tg_username']}" if res.get("unlinked_tg_username") else f"id:{res['unlinked_tg_id']}"
        print(f"  ✅ {_col(res['vime_username'], 'c')} — Telegram {_col(tg_info, 'y')} отвязан")

    # ── Основной цикл ─────────────────────────────────────────────────────────

    async def run(self):
        print(_col(BANNER, "c"))
        loop = asyncio.get_running_loop()

        while True:
            try:
                line = await loop.run_in_executor(None, lambda: input(_col("\n  > ", "g")))
            except (EOFError, KeyboardInterrupt):
                break

            line = line.strip()
            if not line:
                continue

            parts = line.split()
            cmd = parts[0].lower()

            try:
                if cmd in ("exit", "quit", "q"):
                    print(_col("  До свидания!", "y"))
                    break

                elif cmd == "help":
                    print(HELP_TEXT)

                elif cmd == "bosses":
                    await self.cmd_bosses()

                elif cmd == "cd":
                    await self.cmd_cd(parts)

                elif cmd == "reset":
                    await self.cmd_reset(parts)

                elif cmd == "spawn":
                    await self.cmd_spawn(parts)

                elif cmd == "del":
                    if len(parts) < 3:
                        print(_col("  Использование: del player <ник> | del run <id>", "y"))
                    elif parts[1].lower() == "player":
                        await self.cmd_del_player(parts[2])
                    elif parts[1].lower() == "run":
                        await self.cmd_del_run(parts[2])
                    else:
                        print(_col(f"  Неизвестный объект: {parts[1]}", "r"))

                elif cmd == "players":
                    data = await self._get("/api/players/active?limit=20")
                    print()
                    for i, p in enumerate(data, 1):
                        print(f"  {i:<4} {_col(p['player_name'], 'c'):<34} {_col(str(p['message_count']), 'y')} сообщений")
                    print()

                elif cmd == "users":
                    await self.cmd_users()

                elif cmd == "unlink":
                    await self.cmd_unlink(parts)

                elif cmd == "debug":
                    root = logging.getLogger()
                    if root.level == logging.DEBUG:
                        root.setLevel(logging.INFO)
                        print(_col("  [DEBUG] Режим отладки выключен (INFO)", "y"))
                    else:
                        root.setLevel(logging.DEBUG)
                        print(_col("  [DEBUG] Режим отладки включен (DEBUG)", "g"))

                elif cmd == "debug-lite":
                    import agent.config as config_mod
                    config_mod.DEBUG_LITE = not config_mod.DEBUG_LITE
                    state = "Включен" if config_mod.DEBUG_LITE else "Выключен"
                    color = "g" if config_mod.DEBUG_LITE else "y"
                    print(_col(f"  [DEBUG-LITE] {state} (показ захваченных сообщений)", color))

                else:
                    print(_col(f"  Неизвестная команда: '{cmd}'. Введи 'help'.", "r"))

            except httpx.HTTPStatusError as e:
                try:
                    detail = e.response.json().get("detail", e.response.text)
                except Exception:
                    detail = e.response.text
                print(_col(f"  ❌ HTTP {e.response.status_code}: {detail}", "r"))
            except httpx.ConnectError:
                print(_col(f"  ❌ Бэкенд недоступен ({self._base})", "r"))
            except Exception as e:
                print(_col(f"  ❌ Ошибка: {e}", "r"))
                logger.exception("CLI error")

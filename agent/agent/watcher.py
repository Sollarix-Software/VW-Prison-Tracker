"""
Watcher — следит за latest.log через watchdog.

Логика:
  1. При старте читаем файл до конца (пропускаем старые строки)
  2. При изменении файла читаем только новые строки с позиции last_pos
  3. Если файл пересоздан (rotated) — начинаем с начала нового файла
  4. Передаём каждую строку парсеру, результат — в очередь событий
"""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import date
from pathlib import Path

from watchdog.events import FileModifiedEvent, FileCreatedEvent, FileSystemEventHandler
from watchdog.observers import Observer

from agent.parser import parse_line, ParsedEvent
import agent.config as config_mod

logger = logging.getLogger(__name__)


class _LogHandler(FileSystemEventHandler):
    """watchdog event handler — ставит флаг при изменении целевого файла."""

    def __init__(self, target_path: Path, flag: asyncio.Event, loop: asyncio.AbstractEventLoop):
        super().__init__()
        self._target = str(target_path.resolve())
        self._flag = flag
        self._loop = loop

    def _notify(self):
        self._loop.call_soon_threadsafe(self._flag.set)

    def on_modified(self, event: FileModifiedEvent):
        if not event.is_directory and os.path.abspath(event.src_path) == self._target:
            self._notify()

    def on_created(self, event: FileCreatedEvent):
        if not event.is_directory and os.path.abspath(event.src_path) == self._target:
            self._notify()


class LogWatcher:
    """
    Наблюдает за лог-файлом и поставляет события в asyncio.Queue.
    """

    def __init__(self, log_path: str, queue: asyncio.Queue[ParsedEvent]):
        self._path = Path(log_path)
        self._queue = queue
        self._last_pos: int = 0
        self._last_ctime: float | None = None

    def _seek_to_end(self):
        """При старте — позиционируемся в конец файла (старые строки не нужны)."""
        try:
            stat = self._path.stat()
            self._last_pos = stat.st_size
            self._last_ctime = stat.st_ctime
            logger.info("Positioned at end of log: %s (offset=%d)", self._path, self._last_pos)
        except OSError:
            self._last_pos = 0
            self._last_ctime = None

    def _read_new_lines(self, log_date: date) -> list[ParsedEvent]:
        """Читаем новые строки, начиная с last_pos."""
        events: list[ParsedEvent] = []

        try:
            stat = self._path.stat()
            current_size = stat.st_size
            current_ctime = stat.st_ctime

            # Файл был пересоздан (ротация лога)
            if self._last_ctime is not None and current_ctime != self._last_ctime:
                logger.info("Log file rotated, resetting position")
                self._last_pos = 0
                self._last_ctime = current_ctime

            # Файл стал меньше (перезапись)
            if current_size < self._last_pos:
                logger.info("Log file truncated, resetting position")
                self._last_pos = 0

            if current_size <= self._last_pos:
                return events

            with open(self._path, encoding="utf-8", errors="replace") as f:
                f.seek(self._last_pos)
                new_content = f.read()
                self._last_pos = f.tell()

            for line in new_content.splitlines():
                event = parse_line(line, log_date)
                if event is not None:
                    events.append(event)

        except OSError as e:
            logger.warning("Could not read log file: %s", e)

        return events

    async def watch(self):
        """
        Основной цикл слежки. Запускает watchdog Observer в потоке,
        а сам работает в asyncio event loop.
        """
        if not self._path.exists():
            logger.warning("Log file does not exist yet: %s — waiting...", self._path)

        # Ждём появления файла если его нет
        while not self._path.exists():
            await asyncio.sleep(2)

        self._seek_to_end()

        loop = asyncio.get_running_loop()
        changed = asyncio.Event()

        handler = _LogHandler(self._path, changed, loop)
        observer = Observer()
        observer.schedule(handler, str(self._path.parent), recursive=False)
        observer.start()
        logger.info("[WATCH] Watching: %s", self._path)

        try:
            while True:
                # Ждём сигнала об изменении файла (с таймаутом для перепроверки)
                try:
                    await asyncio.wait_for(changed.wait(), timeout=5.0)
                except asyncio.TimeoutError:
                    pass
                changed.clear()

                today = date.today()
                events = self._read_new_lines(today)
                for event in events:
                    if config_mod.DEBUG_LITE:
                        logger.info("Captured: %s", event)
                    else:
                        logger.debug("Queued event: %s", event)
                    await self._queue.put(event)

        finally:
            observer.stop()
            observer.join()

"""
Точка входа Log Agent.

Запуск:
    python -m agent.main
    # или после pip install -e .:
    sollarix-agent
"""
from __future__ import annotations

import asyncio
import logging
import signal
import sys
from pathlib import Path

from agent.config import load_config
from agent.logging_setup import setup_logging
from agent.watcher import LogWatcher
from agent.sender import Sender
from agent.parser import ParsedEvent, ChatMessageEvent, ChatMessageBatchEvent
from agent.cli import AdminCLI

logger = logging.getLogger(__name__)


async def _consumer(queue: asyncio.Queue[ParsedEvent], sender: Sender):
    """Забираем события из очереди и отправляем на бэкенд."""
    chat_buffer: list[ChatMessageEvent] = []
    last_flush = asyncio.get_running_loop().time()

    while True:
        try:
            # Ждём с таймаутом, чтобы иметь возможность делать flush каждые 15 сек
            event = await asyncio.wait_for(queue.get(), timeout=1.0)
            
            if isinstance(event, ChatMessageEvent):
                chat_buffer.append(event)
            else:
                await sender.send(event)
            
            queue.task_done()
            
        except asyncio.TimeoutError:
            pass
        except Exception as e:
            logger.exception("Unexpected error in consumer: %s", e)

        now = asyncio.get_running_loop().time()
        if chat_buffer and (now - last_flush) >= 15.0:
            logger.info("Flushing %d chat messages to backend as a single batch", len(chat_buffer))
            batch_event = ChatMessageBatchEvent(events=list(chat_buffer))
            try:
                await sender.send(batch_event)
                logger.info("Successfully sent batch of %d messages", len(batch_event.events))
            except Exception as e:
                logger.exception("Unexpected error sending chat batch: %s", e)
            chat_buffer.clear()
            last_flush = now


async def run(config_path: str = "config.yaml", debug: bool = False):
    cfg = load_config(config_path)
    
    # Если передан флаг --debug, принудительно ставим уровень DEBUG
    log_level = "DEBUG" if debug else cfg.logging.level
    setup_logging(log_level, cfg.logging.file)

    logger.info("=" * 60)
    logger.info("  Sollarix Log Agent v0.2.0")
    if debug:
        logger.info("  Mode:    DEBUG (All events will be logged)")
    logger.info("  Log:     %s", cfg.log_path)
    logger.info("  Backend: %s", cfg.backend_url)
    logger.info("=" * 60)

    queue: asyncio.Queue[ParsedEvent] = asyncio.Queue()

    sender = Sender(cfg)
    await sender.start()

    watcher = LogWatcher(cfg.log_path, queue)
    cli = AdminCLI(cfg)

    # Graceful shutdown
    stop_event = asyncio.Event()

    def _handle_signal():
        logger.info("Shutdown signal received, stopping...")
        stop_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _handle_signal)
        except NotImplementedError:
            pass

    watcher_task  = asyncio.create_task(watcher.watch(), name="watcher")
    consumer_task = asyncio.create_task(_consumer(queue, sender), name="consumer")
    cli_task      = asyncio.create_task(cli.run(), name="cli")

    try:
        done, pending = await asyncio.wait(
            [watcher_task, consumer_task, cli_task,
             asyncio.create_task(stop_event.wait())],
            return_when=asyncio.FIRST_COMPLETED,
        )
        for task in done:
            exc = task.exception() if not task.cancelled() else None
            if exc:
                logger.error("Task failed: %s", exc)

    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt, stopping...")
    finally:
        for t in (watcher_task, consumer_task, cli_task):
            t.cancel()
        await asyncio.gather(watcher_task, consumer_task, cli_task, return_exceptions=True)
        await sender.stop()
        logger.info("Agent stopped. Goodbye!")


def main():
    # Определяем путь к конфигу
    config_path = "config.yaml"
    debug = False
    
    # Очень простой парсинг аргументов
    for arg in sys.argv[1:]:
        if arg == "--debug":
            debug = True
        elif not arg.startswith("--"):
            config_path = arg

    # Проверяем наличие конфига
    if not Path(config_path).exists():
        print(f"[ERROR] Config not found: {config_path}")
        print("Copy config.example.yaml → config.yaml and fill in your settings.")
        sys.exit(1)

    try:
        asyncio.run(run(config_path, debug))
    except (FileNotFoundError, ValueError) as e:
        print(f"[ERROR] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

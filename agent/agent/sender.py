"""
HTTP клиент для отправки событий на бэкенд.

Особенности:
  • Retry с экспоненциальной задержкой
  • Буферизация событий при недоступности бэкенда
  • Flush буфера при восстановлении соединения
"""
from __future__ import annotations

import logging
import asyncio
import time
from collections import deque
from datetime import datetime
from typing import Any

import httpx

from agent.config import Config
from agent.parser import BossKillEvent, ChatMessageEvent, CatacombRunEvent, FactionCaptureEvent, ChatMessageBatchEvent, ParsedEvent

logger = logging.getLogger(__name__)


def _event_to_payload(event: ParsedEvent) -> dict[str, Any]:
    """Преобразуем событие в JSON-payload для POST /api/agent/event."""
    if isinstance(event, BossKillEvent):
        return {
            "event_type": "boss_kill",
            "boss_kill": {
                "boss_name": event.boss_name,
                "killed_at": event.killed_at.isoformat(),
            },
        }
    elif isinstance(event, ChatMessageEvent):
        return {
            "event_type": "chat_message",
            "chat_message": {
                "player_name": event.player_name,
                "message": event.message,
                "sent_at": event.sent_at.isoformat(),
            },
        }
    elif isinstance(event, CatacombRunEvent):
        return {
            "event_type": "catacomb_run",
            "catacomb_run": {
                "player_name": event.player_name,
                "dungeon_name": event.dungeon_name,
                "duration_sec": event.duration_sec,
                "finished_at": event.finished_at.isoformat(),
            },
        }
    elif isinstance(event, FactionCaptureEvent):
        return {
            "event_type": "faction_capture",
            "faction_capture": {
                "faction_name": event.faction_name,
                "point_name": event.point_name,
                "captured_at": event.captured_at.isoformat(),
                "duration_hours": event.duration_hours,
            },
        }
    elif isinstance(event, ChatMessageBatchEvent):
        return {
            "event_type": "chat_message_batch",
            "chat_message_batch": [
                {
                    "player_name": e.player_name,
                    "message": e.message,
                    "sent_at": e.sent_at.isoformat(),
                }
                for e in event.events
            ],
        }
    else:
        raise ValueError(f"Unknown event type: {type(event)}")


class Sender:
    """Асинхронный отправщик событий на бэкенд."""

    def __init__(self, config: Config):
        self._cfg = config
        self._url = f"{config.backend_url}/api/agent/event"
        self._headers = {
            "X-Api-Key": config.api_key,
            "Content-Type": "application/json",
        }
        self._buffer: deque[ParsedEvent] = deque(maxlen=config.send.buffer_size)
        self._client: httpx.AsyncClient | None = None
        self._backend_ok = True

    async def start(self):
        self._client = httpx.AsyncClient(
            timeout=self._cfg.send.timeout,
            headers=self._headers,
        )

    async def stop(self):
        if self._client:
            await self._client.aclose()
            self._client = None

    async def send(self, event: ParsedEvent):
        """Отправить событие. При ошибке — буферизовать."""
        # Если бэкенд был недоступен — сначала попробуем флашнуть буфер
        if not self._backend_ok and self._buffer:
            await self._flush_buffer()

        payload = _event_to_payload(event)
        success = await self._post(payload)

        if not success:
            self._buffer.append(event)
            if len(self._buffer) >= self._cfg.send.buffer_size:
                logger.warning("Event buffer is full (%d), oldest events will be dropped", len(self._buffer))

    async def _flush_buffer(self):
        """Отправляем все накопленные события из буфера."""
        flushed = 0
        failed = deque()

        while self._buffer:
            event = self._buffer.popleft()
            payload = _event_to_payload(event)
            if await self._post(payload, log_retry=False):
                flushed += 1
            else:
                failed.append(event)
                break  # Бэкенд ещё недоступен — прекращаем

        # Возвращаем нефлашнутые обратно в начало буфера
        while failed:
            self._buffer.appendleft(failed.pop())

        if flushed:
            logger.info("Flushed %d buffered events to backend", flushed)

    async def _post(self, payload: dict, *, log_retry: bool = True) -> bool:
        """POST запрос с retry. Возвращает True если успешно."""
        assert self._client is not None, "Sender not started"

        delay = self._cfg.send.retry_delay
        for attempt in range(1, self._cfg.send.retries + 1):
            try:
                resp = await self._client.post(self._url, json=payload)
                resp.raise_for_status()
                if not self._backend_ok:
                    logger.info("✅ Backend is back online")
                    self._backend_ok = True
                return True

            except httpx.HTTPStatusError as e:
                logger.error(
                    "Backend returned %d for event (attempt %d/%d): %s",
                    e.response.status_code, attempt, self._cfg.send.retries, payload.get("event_type"),
                )
                # 4xx — не ретраим, это наша ошибка данных
                if 400 <= e.response.status_code < 500:
                    return False

            except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError) as e:
                if log_retry:
                    logger.warning(
                        "Backend unavailable (attempt %d/%d): %s",
                        attempt, self._cfg.send.retries, e,
                    )
                self._backend_ok = False

            if attempt < self._cfg.send.retries:
                await asyncio.sleep(delay)
                delay = min(delay * 2, 30.0)  # экспоненциальный backoff, макс 30с

        return False

"""
WS /api/ws — WebSocket для real-time обновлений фронта
"""
import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import redis.asyncio as aioredis

from app.redis_client import get_redis, WS_CHANNEL

router = APIRouter(tags=["websocket"])

# Список активных WebSocket соединений
_active_connections: list[WebSocket] = []


@router.websocket("/api/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    _active_connections.append(websocket)

    redis = await get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe(WS_CHANNEL)

    try:
        async def _reader():
            async for message in pubsub.listen():
                if message["type"] == "message":
                    data = message["data"]
                    try:
                        await websocket.send_text(data)
                    except Exception:
                        break

        reader_task = asyncio.create_task(_reader())

        # Держим соединение, ждём отключения клиента
        while True:
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=30)
            except asyncio.TimeoutError:
                # Пингуем клиента
                await websocket.send_json({"type": "ping"})

    except WebSocketDisconnect:
        pass
    finally:
        reader_task.cancel()
        await pubsub.unsubscribe(WS_CHANNEL)
        if websocket in _active_connections:
            _active_connections.remove(websocket)

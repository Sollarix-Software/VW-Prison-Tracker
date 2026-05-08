"""
POST /api/agent/event  — приём событий от Log Agent
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.dependencies import verify_agent_key
from app.redis_client import get_redis, set_boss_kill, publish_event, touch_agent_last_seen
from app.schemas import AgentEvent, OkResponse
from app.models import Boss, BossKill, CatacombType, CatacombRun, ChatActivity, FactionCapture

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/event", response_model=OkResponse, dependencies=[Depends(verify_agent_key)])
async def receive_event(event: AgentEvent, db: AsyncSession = Depends(get_db)):
    redis = await get_redis()

    if event.event_type == "boss_kill":
        await _handle_boss_kill(event.boss_kill, db, redis)

    elif event.event_type == "chat_message":
        await _handle_chat_message(event.chat_message, db, redis)

    elif event.event_type == "chat_message_batch":
        for msg in event.chat_message_batch:
            await _handle_chat_message(msg, db, redis)

    elif event.event_type == "catacomb_run":
        await _handle_catacomb_run(event.catacomb_run, db, redis)

    elif event.event_type == "faction_capture":
        await _handle_faction_capture(event.faction_capture, db, redis)

    else:
        raise HTTPException(status_code=400, detail="Unknown event type")

    await db.commit()

    # Обновляем метку времени последнего события от агента
    await touch_agent_last_seen(redis)

    return OkResponse()


async def _handle_boss_kill(payload, db: AsyncSession, redis):
    # Ищем босса по имени (лог-имя)
    result = await db.execute(
        select(Boss).where(Boss.log_name == payload.boss_name)
    )
    boss = result.scalar_one_or_none()

    if boss is None:
        # Автосоздание нового босса если не зарегистрирован
        boss = Boss(
            name=payload.boss_name,
            log_name=payload.boss_name,
            cooldown_seconds=3600,  # дефолтный КД 1 час
        )
        db.add(boss)
        await db.flush()

    # Обновляем время последнего убийства
    boss.last_killed_at = payload.killed_at
    db.add(boss)

    # Добавляем запись в историю
    kill = BossKill(
        boss_id=boss.id,
        killed_at=payload.killed_at,
        killed_by=payload.killed_by,
    )
    db.add(kill)

    # Redis: сохраняем timestamp
    await set_boss_kill(redis, boss.id, payload.killed_at.timestamp(), boss.cooldown_seconds)

    # Pub/Sub: уведомляем WebSocket-клиентов
    spawn_at = payload.killed_at.timestamp() + boss.cooldown_seconds
    await publish_event(redis, "boss_kill", {
        "boss_id": boss.id,
        "boss_name": boss.name,
        "killed_at": payload.killed_at.isoformat(),
        "spawn_at": datetime.fromtimestamp(spawn_at, tz=timezone.utc).isoformat(),
    })


async def _handle_chat_message(payload, db: AsyncSession, redis):
    result = await db.execute(
        select(ChatActivity).where(ChatActivity.player_name == payload.player_name)
    )
    activity = result.scalar_one_or_none()

    if activity is None:
        activity = ChatActivity(
            player_name=payload.player_name,
            message_count=1,
            last_seen_at=payload.sent_at,
            last_message=payload.message,
        )
        db.add(activity)
    else:
        activity.message_count += 1
        activity.last_seen_at = payload.sent_at
        activity.last_message = payload.message
        db.add(activity)

    await publish_event(redis, "chat_message", {
        "player_name": payload.player_name,
        "message": payload.message,
        "sent_at": payload.sent_at.isoformat(),
    })


async def _handle_catacomb_run(payload, db: AsyncSession, redis):
    # Авто-создание типа катакомбы если новый
    result = await db.execute(
        select(CatacombType).where(CatacombType.name == payload.dungeon_name)
    )
    cat_type = result.scalar_one_or_none()

    if cat_type is None:
        cat_type = CatacombType(
            name=payload.dungeon_name,
            display_name=payload.dungeon_name,
        )
        db.add(cat_type)
        await db.flush()

    # Ищем существующий рекорд этого игрока в этой катакомбе
    result = await db.execute(
        select(CatacombRun).where(
            CatacombRun.player_name == payload.player_name,
            CatacombRun.catacomb_type_id == cat_type.id
        )
    )
    existing_run = result.scalar_one_or_none()

    is_new_record = False
    if existing_run is None:
        run = CatacombRun(
            player_name=payload.player_name,
            catacomb_type_id=cat_type.id,
            duration_sec=payload.duration_sec,
            finished_at=payload.finished_at,
        )
        db.add(run)
        is_new_record = True
    else:
        # Обновляем, только если новое время лучше (меньше)
        if payload.duration_sec < existing_run.duration_sec:
            existing_run.duration_sec = payload.duration_sec
            existing_run.finished_at = payload.finished_at
            db.add(existing_run)
            is_new_record = True

    # Публикуем ивент только если это новый личный рекорд
    if is_new_record:
        await publish_event(redis, "catacomb_run", {
            "player_name": payload.player_name,
            "dungeon_name": payload.dungeon_name,
            "duration_sec": payload.duration_sec,
        })


async def _handle_faction_capture(payload, db: AsyncSession, redis):
    capture = FactionCapture(
        faction_name=payload.faction_name,
        point_name=payload.point_name,
        captured_at=payload.captured_at,
        duration_hours=payload.duration_hours,
    )
    db.add(capture)

    await publish_event(redis, "faction_capture", {
        "faction_name": payload.faction_name,
        "point_name": payload.point_name,
        "duration_hours": payload.duration_hours,
        "captured_at": payload.captured_at.isoformat(),
    })

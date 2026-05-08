"""
Admin API — защищённые команды для CLI агента.

POST /api/admin/boss/cooldown      — изменить КД босса
POST /api/admin/boss/reset         — сбросить таймер босса
GET  /api/admin/bosses             — список боссов с КД
DELETE /api/admin/player/{name}    — удалить игрока из топов (чат/катакомбы)
DELETE /api/admin/catacomb/{id}    — удалить запись прохождения
POST /api/admin/unlink-tg          — отвязать Telegram от аккаунта VimeWorld
GET  /api/admin/users              — список пользователей
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from pydantic import BaseModel

from app.database import get_db
from app.dependencies import verify_agent_key
from app.models import Boss, ChatActivity, CatacombRun, User
from app.redis_client import get_redis, set_boss_kill, BOSS_LAST_KILL_KEY

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(verify_agent_key)])


# ── Schemas ────────────────────────────────────────────────────────────────────

class BossCooldownIn(BaseModel):
    boss_name: str
    cooldown_seconds: int

class BossResetIn(BaseModel):
    boss_name: str

class BossRespawnIn(BaseModel):
    boss_name: str
    minutes: float

class UnlinkTgIn(BaseModel):
    vime_username: str  # либо username, либо tg_id
    tg_id: int | None = None


# ── Боссы ─────────────────────────────────────────────────────────────────────

@router.get("/bosses")
async def list_bosses(db: AsyncSession = Depends(get_db)):
    """Список всех боссов с текущим КД."""
    result = await db.execute(select(Boss).order_by(Boss.name))
    bosses = result.scalars().all()
    return [
        {
            "id": b.id,
            "name": b.name,
            "log_name": b.log_name,
            "cooldown_seconds": b.cooldown_seconds,
            "cooldown_human": _fmt_seconds(b.cooldown_seconds),
            "last_killed_at": b.last_killed_at.isoformat() if b.last_killed_at else None,
        }
        for b in bosses
    ]


@router.post("/boss/cooldown")
async def set_boss_cooldown(body: BossCooldownIn, db: AsyncSession = Depends(get_db)):
    """Изменить кулдаун босса (секунды)."""
    result = await db.execute(select(Boss).where(Boss.name.ilike(f"%{body.boss_name}%")))
    boss = result.scalar_one_or_none()
    if not boss:
        raise HTTPException(404, f"Boss '{body.boss_name}' not found")

    old = boss.cooldown_seconds
    boss.cooldown_seconds = body.cooldown_seconds
    db.add(boss)
    await db.commit()

    # Обновляем TTL в Redis если есть активный таймер
    if boss.last_killed_at:
        redis = await get_redis()
        await set_boss_kill(redis, boss.id, boss.last_killed_at.timestamp(), boss.cooldown_seconds)

    return {
        "ok": True,
        "boss": boss.name,
        "old_cooldown": old,
        "new_cooldown": body.cooldown_seconds,
        "human": _fmt_seconds(body.cooldown_seconds),
    }


@router.post("/boss/reset")
async def reset_boss_timer(body: BossResetIn, db: AsyncSession = Depends(get_db)):
    """Сбросить таймер босса (пометить как живого прямо сейчас)."""
    result = await db.execute(select(Boss).where(Boss.name.ilike(f"%{body.boss_name}%")))
    boss = result.scalar_one_or_none()
    if not boss:
        raise HTTPException(404, f"Boss '{body.boss_name}' not found")

    boss.last_killed_at = None
    db.add(boss)
    await db.commit()

    # Удаляем из Redis
    redis = await get_redis()
    await redis.delete(BOSS_LAST_KILL_KEY.format(boss_id=boss.id))

    return {"ok": True, "boss": boss.name, "status": "timer reset — boss is now ALIVE"}


@router.post("/boss/respawn")
async def set_boss_respawn(body: BossRespawnIn, db: AsyncSession = Depends(get_db)):
    """Установить оставшееся время до возрождения босса (в минутах)."""
    from datetime import datetime, timezone, timedelta
    from app.redis_client import publish_event
    
    result = await db.execute(select(Boss).where(Boss.name.ilike(f"%{body.boss_name}%")))
    boss = result.scalar_one_or_none()
    if not boss:
        raise HTTPException(404, f"Boss '{body.boss_name}' not found")

    now = datetime.now(timezone.utc)
    spawn_at = now + timedelta(minutes=body.minutes)
    killed_at = spawn_at - timedelta(seconds=boss.cooldown_seconds)

    boss.last_killed_at = killed_at
    db.add(boss)
    await db.commit()

    redis = await get_redis()
    await set_boss_kill(redis, boss.id, killed_at.timestamp(), boss.cooldown_seconds)

    # Публикуем событие чтобы обновить фронтенд
    await publish_event(redis, "boss_kill", {
        "boss_id": boss.id,
        "boss_name": boss.name,
        "killed_at": killed_at.isoformat(),
        "spawn_at": spawn_at.isoformat(),
    })

    return {"ok": True, "boss": boss.name, "spawns_in_minutes": body.minutes}

# ── Игроки ────────────────────────────────────────────────────────────────────

@router.delete("/player/{name}")
async def delete_player(name: str, db: AsyncSession = Depends(get_db)):
    """Удалить игрока из чат-рейтинга и всех рекордов катакомб."""
    # Удаляем из чат-активности
    chat_del = await db.execute(
        delete(ChatActivity).where(ChatActivity.player_name.ilike(name))
    )
    # Удаляем все прохождения катакомб
    cat_del = await db.execute(
        delete(CatacombRun).where(CatacombRun.player_name.ilike(name))
    )
    await db.commit()

    return {
        "ok": True,
        "player": name,
        "chat_rows_deleted": chat_del.rowcount,
        "catacomb_runs_deleted": cat_del.rowcount,
    }


@router.delete("/catacomb/{run_id}")
async def delete_catacomb_run(run_id: int, db: AsyncSession = Depends(get_db)):
    """Удалить конкретное прохождение катакомбы по ID."""
    run = await db.get(CatacombRun, run_id)
    if not run:
        raise HTTPException(404, f"Run #{run_id} not found")
    await db.delete(run)
    await db.commit()
    return {"ok": True, "deleted_run_id": run_id}


# ── Пользователи / Telegram ───────────────────────────────────────────────────

@router.get("/users")
async def list_users(db: AsyncSession = Depends(get_db)):
    """Список всех зарегистрированных пользователей."""
    result = await db.execute(select(User).order_by(User.vime_username))
    users = result.scalars().all()
    return [
        {
            "id": u.id,
            "vime_id": u.vime_id,
            "vime_username": u.vime_username,
            "vime_rank": u.vime_rank,
            "tg_id": u.tg_id,
            "tg_username": u.tg_username,
        }
        for u in users
    ]


@router.post("/unlink-tg")
async def unlink_tg(body: UnlinkTgIn, db: AsyncSession = Depends(get_db)):
    """Отвязать Telegram от аккаунта VimeWorld."""
    if body.tg_id:
        result = await db.execute(select(User).where(User.tg_id == body.tg_id))
    else:
        result = await db.execute(select(User).where(User.vime_username.ilike(body.vime_username)))

    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")

    old_tg = user.tg_id
    old_uname = user.tg_username
    user.tg_id = None
    user.tg_username = None
    db.add(user)
    await db.commit()

    return {
        "ok": True,
        "vime_username": user.vime_username,
        "unlinked_tg_id": old_tg,
        "unlinked_tg_username": old_uname,
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _fmt_seconds(s: int) -> str:
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    parts = []
    if h: parts.append(f"{h}h")
    if m: parts.append(f"{m}m")
    if sec: parts.append(f"{sec}s")
    return " ".join(parts) or "0s"

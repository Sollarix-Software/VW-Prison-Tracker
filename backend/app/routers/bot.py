"""
/api/bot/* — эндпоинты для Telegram бота.
Подписки, отписки, настройка времени уведомлений.
Zashищены агентским API-ключом (тем же, что и /api/agent/event).
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from pydantic import BaseModel

from app.database import get_db
from app.dependencies import verify_agent_key
from app.models import TgSubscription, Boss, User, TgGroupChat
from app.schemas import RegisterGroupRequest

router = APIRouter(
    prefix="/api/bot",
    tags=["bot"],
    dependencies=[Depends(verify_agent_key)],
)


# ──── Схемы ───────────────────────────────────────────────────────────────────

class SubscribeRequest(BaseModel):
    tg_id: int
    boss_id: int
    notify_before_min: int = 10


class NotifyTimeRequest(BaseModel):
    tg_id: int
    boss_id: int
    notify_before_min: int


class SubscriptionOut(BaseModel):
    id: int
    tg_id: int
    boss_id: int
    notify_before_min: int

    model_config = {"from_attributes": True}


# ──── Эндпоинты ──────────────────────────────────────────────────────────────

@router.get("/subscriptions/{tg_id}", response_model=list[SubscriptionOut])
async def get_subscriptions(tg_id: int, db: AsyncSession = Depends(get_db)):
    """Все подписки пользователя по его tg_id."""
    result = await db.execute(
        select(TgSubscription).where(TgSubscription.tg_id == tg_id)
    )
    return result.scalars().all()


@router.get("/all_subscriptions")
async def get_all_subscriptions(db: AsyncSession = Depends(get_db)):
    """Все подписки всех пользователей (для планировщика бота)."""
    from app.models import User as UserModel
    result = await db.execute(
        select(TgSubscription, UserModel.vime_username)
        .outerjoin(UserModel, UserModel.id == TgSubscription.user_id)
    )
    rows = result.all()
    return [
        {
            "id": sub.id,
            "tg_id": sub.tg_id,
            "boss_id": sub.boss_id,
            "notify_before_min": sub.notify_before_min,
            "notify_when": sub.notify_when,
            "vime_username": username,
        }
        for sub, username in rows
    ]


@router.post("/subscribe", response_model=SubscriptionOut, status_code=status.HTTP_201_CREATED)
async def subscribe(req: SubscribeRequest, db: AsyncSession = Depends(get_db)):
    """Подписать пользователя на босса. Если подписка уже есть — обновляет notify_before_min."""
    # Проверяем существование босса
    boss = await db.get(Boss, req.boss_id)
    if not boss:
        raise HTTPException(status_code=404, detail="Boss not found")

    # Ищем существующую подписку
    existing = await db.execute(
        select(TgSubscription).where(
            TgSubscription.tg_id == req.tg_id,
            TgSubscription.boss_id == req.boss_id,
        )
    )
    sub = existing.scalar_one_or_none()

    if sub:
        sub.notify_before_min = req.notify_before_min
    else:
        sub = TgSubscription(
            tg_id=req.tg_id,
            boss_id=req.boss_id,
            notify_before_min=req.notify_before_min,
        )
        db.add(sub)

    await db.commit()
    await db.refresh(sub)
    return sub


@router.delete("/subscriptions/{tg_id}/{boss_id}")
async def unsubscribe(tg_id: int, boss_id: int, db: AsyncSession = Depends(get_db)):
    """Отписать пользователя от босса."""
    result = await db.execute(
        delete(TgSubscription).where(
            TgSubscription.tg_id == tg_id,
            TgSubscription.boss_id == boss_id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Subscription not found")
    await db.commit()
    return {"ok": True}


@router.post("/notify_time")
async def set_notify_time(req: NotifyTimeRequest, db: AsyncSession = Depends(get_db)):
    """Обновить время уведомления для существующей подписки."""
    result = await db.execute(
        select(TgSubscription).where(
            TgSubscription.tg_id == req.tg_id,
            TgSubscription.boss_id == req.boss_id,
        )
    )
    sub = result.scalar_one_or_none()
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found")

    sub.notify_before_min = req.notify_before_min
    await db.commit()
    return {"ok": True, "notify_before_min": req.notify_before_min}


@router.get("/user/{tg_id}")
async def get_user_by_tg(tg_id: int, db: AsyncSession = Depends(get_db)):
    """Проверяем привязан ли tg_id к аккаунту VimeWorld."""
    result = await db.execute(select(User).where(User.tg_id == tg_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Not linked")
    return {"vime_username": user.vime_username, "vime_rank": user.vime_rank, "user_id": user.id}


# ──── Group Chats ──────────────────────────────────────────────────────────────────────

@router.post("/register-group")
async def register_group(
    body: RegisterGroupRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Бот вызывает этот эндпоинт после проверки прав getChatMember.
    Находим user_id по tg_id, создаём/обновляем TgGroupChat.
    """
    result = await db.execute(select(User).where(User.tg_id == body.tg_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=404,
            detail="Аккаунт VimeWorld не привязан к этому Telegram ID"
        )

    # Проверяем не зарегистрирована ли уже эта группа
    existing = await db.execute(
        select(TgGroupChat).where(TgGroupChat.chat_id == body.chat_id)
    )
    group = existing.scalar_one_or_none()

    if group:
        # Если группа уже есть — обновляем титул и помечаем как активную
        group.chat_title = body.chat_title
        group.chat_username = body.chat_username
        group.is_active = True
        db.add(group)
    else:
        group = TgGroupChat(
            user_id=user.id,
            chat_id=body.chat_id,
            chat_title=body.chat_title,
            chat_username=body.chat_username,
            registered_by_tg_id=body.tg_id,
        )
        db.add(group)

    await db.commit()
    await db.refresh(group)
    return {
        "ok": True,
        "group_id": group.id,
        "chat_title": group.chat_title,
        "vime_username": user.vime_username,
    }


@router.get("/groups/{tg_id}")
async def get_groups_by_tg(tg_id: int, db: AsyncSession = Depends(get_db)):
    """Список групп пользователя для команды /mygroups в боте."""
    result = await db.execute(select(User).where(User.tg_id == tg_id))
    user = result.scalar_one_or_none()
    if not user:
        return []
    groups = await db.execute(
        select(TgGroupChat).where(TgGroupChat.user_id == user.id, TgGroupChat.is_active.is_(True))
    )
    return [
        {"chat_id": g.chat_id, "chat_title": g.chat_title, "notify_mode": g.notify_mode}
        for g in groups.scalars().all()
    ]


@router.post("/mark-group-inactive")
async def mark_group_inactive(body: dict, db: AsyncSession = Depends(get_db)):
    """Бот вызывает если получил Forbidden/ChatNotFound при отправке."""
    chat_id = body.get("chat_id")
    if not chat_id:
        raise HTTPException(status_code=400, detail="chat_id required")
    result = await db.execute(select(TgGroupChat).where(TgGroupChat.chat_id == chat_id))
    group = result.scalar_one_or_none()
    if group:
        group.is_active = False
        db.add(group)
        await db.commit()
    return {"ok": True}


@router.get("/all_groups")
async def get_all_groups(db: AsyncSession = Depends(get_db)):
    """
    Все активные группы со всеми их подписками — для планировщика бота.
    Для simple режима: subscriptions = [].
    Для detailed режима: subscriptions = список GroupSubscription.
    """
    from sqlalchemy.orm import selectinload
    groups_result = await db.execute(
        select(TgGroupChat)
        .options(selectinload(TgGroupChat.group_subscriptions))
        .where(TgGroupChat.is_active.is_(True))
    )
    groups = groups_result.scalars().all()

    output = []
    for g in groups:
        item = {
            "chat_id": g.chat_id,
            "notify_mode": g.notify_mode,
            "notify_before_min": g.notify_before_min,
            "subscriptions": [],
        }
        if g.notify_mode == "detailed":
            item["subscriptions"] = [
                {
                    "boss_id": gs.boss_id,
                    "enabled": gs.enabled,
                    "notify_before_min": gs.notify_before_min,
                    "thread_id": gs.thread_id,
                }
                for gs in g.group_subscriptions
            ]
        output.append(item)

    return output

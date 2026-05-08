"""
GET    /api/settings/groups                              — мои группы
PATCH  /api/settings/groups/{id}                        — обновить режим/настройки
DELETE /api/settings/groups/{id}                        — удалить группу
GET    /api/settings/groups/{id}/subscriptions          — детальные подписки группы
POST   /api/settings/groups/{id}/subscriptions          — upsert подписки босса
DELETE /api/settings/groups/{id}/subscriptions/{boss_id}
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Boss, TgGroupChat, GroupSubscription
from app.schemas import (
    TgGroupChatOut, TgGroupChatPatch,
    GroupSubscriptionOut, GroupSubscriptionIn,
)

router = APIRouter(prefix="/api/settings/groups", tags=["group-chats"])


def _assert_owner(group: TgGroupChat, user: User):
    """Только владелец может управлять группой."""
    if group.user_id != user.id:
        raise HTTPException(status_code=403, detail="Not your group")


# ──── Список групп ────────────────────────────────────────────────────────────

@router.get("", response_model=list[TgGroupChatOut])
async def get_my_groups(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Список групп текущего пользователя."""
    if not current_user.tg_id:
        return []
    result = await db.execute(
        select(TgGroupChat).where(TgGroupChat.user_id == current_user.id)
        .order_by(TgGroupChat.created_at.desc())
    )
    return result.scalars().all()


# ──── Обновить настройки группы ──────────────────────────────────────────────

@router.patch("/{group_id}", response_model=TgGroupChatOut)
async def patch_group(
    group_id: int,
    body: TgGroupChatPatch,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Обновить режим и/или время уведомлений группы."""
    group = await db.get(TgGroupChat, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _assert_owner(group, current_user)

    if body.notify_mode is not None:
        if body.notify_mode not in ("simple", "detailed"):
            raise HTTPException(status_code=400, detail="notify_mode must be 'simple' or 'detailed'")
        group.notify_mode = body.notify_mode
    if body.notify_before_min is not None:
        group.notify_before_min = body.notify_before_min

    db.add(group)
    await db.commit()
    await db.refresh(group)
    return group


# ──── Удалить группу ──────────────────────────────────────────────────────────

@router.delete("/{group_id}")
async def delete_group(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    group = await db.get(TgGroupChat, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _assert_owner(group, current_user)
    await db.delete(group)
    await db.commit()
    return {"ok": True}


# ──── Детальные подписки группы ───────────────────────────────────────────────

@router.get("/{group_id}/subscriptions", response_model=list[GroupSubscriptionOut])
async def get_group_subscriptions(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    group = await db.get(TgGroupChat, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _assert_owner(group, current_user)

    result = await db.execute(
        select(GroupSubscription, Boss)
        .join(Boss, Boss.id == GroupSubscription.boss_id)
        .where(GroupSubscription.group_chat_id == group_id)
    )
    rows = result.all()
    return [
        GroupSubscriptionOut(
            id=gs.id,
            boss_id=gs.boss_id,
            boss_name=boss.name,
            enabled=gs.enabled,
            notify_before_min=gs.notify_before_min,
            thread_id=gs.thread_id,
        )
        for gs, boss in rows
    ]


@router.post("/{group_id}/subscriptions", response_model=GroupSubscriptionOut)
async def upsert_group_subscription(
    group_id: int,
    body: GroupSubscriptionIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    group = await db.get(TgGroupChat, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _assert_owner(group, current_user)

    boss = await db.get(Boss, body.boss_id)
    if not boss:
        raise HTTPException(status_code=404, detail="Boss not found")

    result = await db.execute(
        select(GroupSubscription).where(
            GroupSubscription.group_chat_id == group_id,
            GroupSubscription.boss_id == body.boss_id,
        )
    )
    gs = result.scalar_one_or_none()
    if gs is None:
        gs = GroupSubscription(
            group_chat_id=group_id,
            boss_id=body.boss_id,
            enabled=body.enabled,
            notify_before_min=body.notify_before_min,
            thread_id=body.thread_id,
        )
        db.add(gs)
    else:
        gs.enabled = body.enabled
        gs.notify_before_min = body.notify_before_min
        gs.thread_id = body.thread_id
        db.add(gs)

    await db.commit()
    await db.refresh(gs)
    return GroupSubscriptionOut(
        id=gs.id,
        boss_id=gs.boss_id,
        boss_name=boss.name,
        enabled=gs.enabled,
        notify_before_min=gs.notify_before_min,
        thread_id=gs.thread_id,
    )


@router.delete("/{group_id}/subscriptions/{boss_id}")
async def delete_group_subscription(
    group_id: int,
    boss_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    group = await db.get(TgGroupChat, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _assert_owner(group, current_user)

    await db.execute(
        delete(GroupSubscription).where(
            GroupSubscription.group_chat_id == group_id,
            GroupSubscription.boss_id == boss_id,
        )
    )
    await db.commit()
    return {"ok": True}

"""
GET  /api/settings/subscriptions             — мои подписки (авторизованный)
POST /api/settings/subscriptions             — подписаться/обновить
DELETE /api/settings/subscriptions/{boss_id} — отписаться
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Boss, TgSubscription
from app.schemas import SubscriptionIn, SubscriptionOut

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("/subscriptions", response_model=list[SubscriptionOut])
async def get_subscriptions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Список подписок текущего пользователя."""
    if not current_user.tg_id:
        return []

    result = await db.execute(
        select(TgSubscription, Boss)
        .join(Boss, Boss.id == TgSubscription.boss_id)
        .where(TgSubscription.tg_id == current_user.tg_id)
    )
    rows = result.all()
    return [
        SubscriptionOut(
            boss_id=sub.boss_id,
            boss_name=boss.name,
            notify_before_min=sub.notify_before_min,
            notify_when=sub.notify_when,
        )
        for sub, boss in rows
    ]


@router.post("/subscriptions", response_model=SubscriptionOut)
async def upsert_subscription(
    body: SubscriptionIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Подписаться или обновить время уведомления."""
    if not current_user.tg_id:
        raise HTTPException(status_code=400, detail="Привяжи Telegram аккаунт сначала")

    if body.notify_when not in ("always", "offline_only", "online_only"):
        raise HTTPException(status_code=400, detail="notify_when должен быть always/offline_only/online_only")

    boss = await db.get(Boss, body.boss_id)
    if not boss:
        raise HTTPException(status_code=404, detail="Boss not found")

    result = await db.execute(
        select(TgSubscription).where(
            TgSubscription.tg_id == current_user.tg_id,
            TgSubscription.boss_id == body.boss_id,
        )
    )
    sub = result.scalar_one_or_none()

    if sub is None:
        sub = TgSubscription(
            tg_id=current_user.tg_id,
            boss_id=body.boss_id,
            notify_before_min=body.notify_before_min,
            notify_when=body.notify_when,
            user_id=current_user.id,
        )
        db.add(sub)
    else:
        sub.notify_before_min = body.notify_before_min
        sub.notify_when = body.notify_when
        db.add(sub)

    await db.commit()
    return SubscriptionOut(
        boss_id=boss.id,
        boss_name=boss.name,
        notify_before_min=sub.notify_before_min,
        notify_when=sub.notify_when,
    )


@router.delete("/subscriptions/{boss_id}")
async def delete_subscription(
    boss_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Отписаться от босса."""
    if not current_user.tg_id:
        raise HTTPException(status_code=400, detail="Нет привязанного Telegram")

    result = await db.execute(
        select(TgSubscription).where(
            TgSubscription.tg_id == current_user.tg_id,
            TgSubscription.boss_id == boss_id,
        )
    )
    sub = result.scalar_one_or_none()
    if sub:
        await db.delete(sub)
        await db.commit()
    return {"ok": True}

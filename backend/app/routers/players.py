"""
GET /api/players/active — топ активных игроков по количеству сообщений
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.schemas import PlayerActivityOut
from app.models import ChatActivity

router = APIRouter(prefix="/api/players", tags=["players"])


@router.get("/active", response_model=list[PlayerActivityOut])
async def get_active_players(
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ChatActivity)
        .order_by(ChatActivity.message_count.desc())
        .limit(limit)
    )
    return result.scalars().all()

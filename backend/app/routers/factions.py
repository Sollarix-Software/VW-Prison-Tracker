"""
GET /api/factions — статистика захватов точек фракциями
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc

from app.database import get_db
from app.schemas import FactionCaptureOut, FactionStatsOut
from app.models import FactionCapture

router = APIRouter(prefix="/api/factions", tags=["factions"])


@router.get("/captures", response_model=list[FactionCaptureOut])
async def get_captures(
    faction: str | None = Query(None, description="Фильтр по фракции"),
    point: str | None = Query(None, description="Фильтр по точке"),
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db),
):
    """Лента захватов точек — от новых к старым."""
    q = select(FactionCapture).order_by(desc(FactionCapture.captured_at)).limit(limit)
    if faction:
        q = q.where(FactionCapture.faction_name == faction)
    if point:
        q = q.where(FactionCapture.point_name == point)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/stats", response_model=list[FactionStatsOut])
async def get_faction_stats(db: AsyncSession = Depends(get_db)):
    """Топ фракций по кол-ву захватов."""
    result = await db.execute(
        select(
            FactionCapture.faction_name,
            func.count(FactionCapture.id).label("capture_count"),
            func.max(FactionCapture.captured_at).label("last_captured_at"),
        )
        .group_by(FactionCapture.faction_name)
        .order_by(desc("capture_count"))
    )
    rows = result.all()
    return [
        FactionStatsOut(
            faction_name=r.faction_name,
            capture_count=r.capture_count,
            last_captured_at=r.last_captured_at,
        )
        for r in rows
    ]


@router.get("/points", response_model=list[str])
async def get_points(db: AsyncSession = Depends(get_db)):
    """Список всех известных точек."""
    result = await db.execute(
        select(FactionCapture.point_name).distinct().order_by(FactionCapture.point_name)
    )
    return [r[0] for r in result.all()]


@router.get("/current", response_model=list[FactionCaptureOut])
async def get_current_status(db: AsyncSession = Depends(get_db)):
    """Текущий владелец каждой точки (последний захват)."""
    subq = select(func.max(FactionCapture.id)).group_by(FactionCapture.point_name)
    result = await db.execute(
        select(FactionCapture).where(FactionCapture.id.in_(subq))
    )
    return result.scalars().all()

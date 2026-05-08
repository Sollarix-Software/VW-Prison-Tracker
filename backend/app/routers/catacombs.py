"""
GET /api/catacombs/records  — рекорды по скорости (топ-1 на каждый тип или топ-N глобально)
GET /api/catacombs/types    — список типов катакомб
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.schemas import CatacombRecordOut, CatacombTypeOut
from app.models import CatacombRun, CatacombType

router = APIRouter(prefix="/api/catacombs", tags=["catacombs"])


@router.get("/types", response_model=list[CatacombTypeOut])
async def get_catacomb_types(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CatacombType).order_by(CatacombType.display_name))
    return result.scalars().all()


@router.get("/records", response_model=list[CatacombRecordOut])
async def get_records(
    type: str | None = Query(default=None, description="Фильтр по имени типа катакомбы"),
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(CatacombRun)
        .options(selectinload(CatacombRun.catacomb_type))
        .order_by(CatacombRun.duration_sec.asc())
        .limit(limit)
    )

    if type:
        # Присоединяем CatacombType для фильтра по имени
        query = (
            select(CatacombRun)
            .join(CatacombRun.catacomb_type)
            .options(selectinload(CatacombRun.catacomb_type))
            .where(CatacombType.name == type)
            .order_by(CatacombRun.duration_sec.asc())
            .limit(limit)
        )

    result = await db.execute(query)
    return result.scalars().all()

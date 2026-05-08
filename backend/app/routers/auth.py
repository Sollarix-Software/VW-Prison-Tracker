"""
POST /api/auth/login      — авторизация через VimeWorld /api auth токен
GET  /api/auth/me         — текущий пользователь + привязка TG
DELETE /api/auth/me       — удаление аккаунта
POST /api/auth/tg-code    — запросить код привязки Telegram (→ бот)
POST /api/auth/link-tg    — (internal) бот вызывает после /link CODE
"""
from datetime import datetime, timezone, timedelta
import secrets
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import jwt

from app.database import get_db
from app.config import get_settings
from app.dependencies import get_current_user, verify_agent_key
from app.redis_client import get_redis
from app.schemas import LoginRequest, TokenOut, UserOut
from app.models import User
from app import vimeworld

router = APIRouter(prefix="/api/auth", tags=["auth"])
settings = get_settings()

_TG_CODE_TTL = 600  # 10 минут


async def _check_rate_limit(key: str, limit: int, period: int = 60):
    redis = await get_redis()
    current = await redis.incr(key)
    if current == 1:
        await redis.expire(key, period)
    if current > limit:
        raise HTTPException(status_code=429, detail="Too Many Requests")


async def _verify_vime_token(token: str) -> dict:
    """Проверяем токен через VimeWorld API."""
    data = await vimeworld.verify_auth_token(token)

    if data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="VimeWorld API error or invalid token",
        )

    if data.get("type") != "AUTH":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only AUTH tokens are accepted (use /api auth in-game)",
        )

    return data


def _create_jwt(user_id: int, vime_username: str) -> str:
    expire = datetime.now(tz=timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": str(user_id),
        "username": vime_username,
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


@router.post("/login", response_model=TokenOut)
async def login(request: Request, body: LoginRequest, db: AsyncSession = Depends(get_db)):
    ip = request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown")
    await _check_rate_limit(f"rl:login:{ip}", limit=5, period=60)

    vime_data = await _verify_vime_token(body.vime_token)

    owner = vime_data.get("owner", {})
    vime_id = owner.get("id")
    vime_username = owner.get("username", "unknown")
    vime_rank = owner.get("rank", None)

    if not vime_id:
        raise HTTPException(status_code=400, detail="Could not extract owner from VimeWorld token")

    result = await db.execute(select(User).where(User.vime_id == vime_id))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            vime_id=vime_id,
            vime_username=vime_username,
            vime_rank=vime_rank,
        )
        db.add(user)
    else:
        user.vime_username = vime_username
        user.vime_rank = vime_rank
        user.last_login_at = datetime.now(tz=timezone.utc)
        db.add(user)

    await db.commit()
    await db.refresh(user)

    token = _create_jwt(user.id, user.vime_username)
    return TokenOut(access_token=token)


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.delete("/me")
async def delete_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Удаляем аккаунт + все подписки + группы (каскад через FK ondelete=CASCADE)."""
    user = await db.get(User, current_user.id)
    if user:
        await db.delete(user)
        await db.commit()
    return {"ok": True}


@router.post("/tg-code")
async def request_tg_code(current_user: User = Depends(get_current_user)):
    """Генерирует 6-значный код для привязки Telegram в боте."""
    await _check_rate_limit(f"rl:tg_code:{current_user.id}", limit=3, period=60)
    
    redis = await get_redis()
    code = secrets.token_hex(3).upper()  # 6 символов hex
    await redis.setex(f"tg_link:{code}", _TG_CODE_TTL, str(current_user.id))
    return {
        "code": code,
        "expires_in": _TG_CODE_TTL,
        "instruction": f"Напиши боту: /link {code}",
    }


@router.post("/link-tg", dependencies=[Depends(verify_agent_key)])
async def link_tg(
    body: dict,
    db: AsyncSession = Depends(get_db),
):
    """
    Вызывается ботом: { code, tg_id, tg_username }.
    Проверяет код в Redis, привязывает tg_id к пользователю.
    """
    code = (body.get("code") or "").upper()
    tg_id = body.get("tg_id")
    tg_username = body.get("tg_username")

    if not code or not tg_id:
        raise HTTPException(status_code=400, detail="code and tg_id required")

    redis = await get_redis()
    user_id_str = await redis.get(f"tg_link:{code}")
    if not user_id_str:
        raise HTTPException(status_code=404, detail="Code not found or expired")

    user_id = int(user_id_str)

    # Удаляем код — одноразовый
    await redis.delete(f"tg_link:{code}")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Проверяем что этот tg_id не занят другим аккаунтом
    existing = await db.execute(select(User).where(User.tg_id == tg_id, User.id != user_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="This Telegram account is already linked to another user")

    user.tg_id = tg_id
    user.tg_username = tg_username
    db.add(user)
    await db.commit()

    return {"ok": True, "vime_username": user.vime_username}

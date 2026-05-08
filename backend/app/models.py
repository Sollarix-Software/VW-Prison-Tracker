from datetime import datetime
from sqlalchemy import (
    Integer, String, BigInteger, DateTime, Boolean,
    ForeignKey, Text, Float, UniqueConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Boss(Base):
    __tablename__ = "bosses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    log_name: Mapped[str] = mapped_column(String(256), nullable=False)
    cooldown_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    last_killed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    kills: Mapped[list["BossKill"]] = relationship("BossKill", back_populates="boss")


class BossKill(Base):
    __tablename__ = "boss_kills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    boss_id: Mapped[int] = mapped_column(ForeignKey("bosses.id"), nullable=False)
    killed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    killed_by: Mapped[str | None] = mapped_column(String(128), nullable=True)

    boss: Mapped["Boss"] = relationship("Boss", back_populates="kills")


class CatacombType(Base):
    __tablename__ = "catacombs_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(256), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(256), nullable=False)
    color: Mapped[str] = mapped_column(String(16), default="#a78bfa")

    runs: Mapped[list["CatacombRun"]] = relationship("CatacombRun", back_populates="catacomb_type")


class CatacombRun(Base):
    __tablename__ = "catacombs_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_name: Mapped[str] = mapped_column(String(128), nullable=False)
    catacomb_type_id: Mapped[int] = mapped_column(ForeignKey("catacombs_types.id"), nullable=False)
    duration_sec: Mapped[int] = mapped_column(Integer, nullable=False)
    finished_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    catacomb_type: Mapped["CatacombType"] = relationship("CatacombType", back_populates="runs")


class ChatActivity(Base):
    __tablename__ = "chat_activity"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_name: Mapped[str] = mapped_column(String(128), nullable=False)
    message_count: Mapped[int] = mapped_column(Integer, default=0)
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (UniqueConstraint("player_name", name="uq_chat_activity_player"),)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vime_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    vime_username: Mapped[str] = mapped_column(String(128), nullable=False)
    vime_rank: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tg_id: Mapped[int | None] = mapped_column(BigInteger, unique=True, nullable=True)
    tg_username: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_login_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    subscriptions: Mapped[list["TgSubscription"]] = relationship(
        "TgSubscription", back_populates="user"
    )
    group_chats: Mapped[list["TgGroupChat"]] = relationship(
        "TgGroupChat", back_populates="user"
    )


class TgSubscription(Base):
    __tablename__ = "tg_subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    boss_id: Mapped[int] = mapped_column(ForeignKey("bosses.id"), nullable=False)
    notify_before_min: Mapped[int] = mapped_column(Integer, default=10)
    notify_when: Mapped[str] = mapped_column(String(16), default="always")
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    boss: Mapped["Boss"] = relationship("Boss")
    user: Mapped["User | None"] = relationship("User", back_populates="subscriptions")

    __table_args__ = (
        UniqueConstraint("tg_id", "boss_id", name="uq_tg_subscription"),
    )


class TgGroupChat(Base):
    __tablename__ = "tg_group_chats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    chat_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    chat_title: Mapped[str] = mapped_column(String(256), nullable=False)
    chat_username: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_admin_verified: Mapped[bool] = mapped_column(Boolean, default=True)
    registered_by_tg_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    notify_mode: Mapped[str] = mapped_column(String(16), default="simple")
    notify_before_min: Mapped[int] = mapped_column(Integer, default=10)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped["User"] = relationship("User", back_populates="group_chats")
    group_subscriptions: Mapped[list["GroupSubscription"]] = relationship(
        "GroupSubscription", back_populates="group_chat", cascade="all, delete-orphan"
    )


class GroupSubscription(Base):
    __tablename__ = "group_subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    group_chat_id: Mapped[int] = mapped_column(
        ForeignKey("tg_group_chats.id", ondelete="CASCADE"), nullable=False
    )
    boss_id: Mapped[int] = mapped_column(ForeignKey("bosses.id", ondelete="CASCADE"), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_before_min: Mapped[int] = mapped_column(Integer, default=10)
    thread_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    boss: Mapped["Boss"] = relationship("Boss")
    group_chat: Mapped["TgGroupChat"] = relationship("TgGroupChat", back_populates="group_subscriptions")

    __table_args__ = (
        UniqueConstraint("group_chat_id", "boss_id", name="uq_group_sub"),
    )


class FactionCapture(Base):
    __tablename__ = "faction_captures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    faction_name: Mapped[str] = mapped_column(String(128), nullable=False)
    point_name: Mapped[str] = mapped_column(String(256), nullable=False)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    duration_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=2)

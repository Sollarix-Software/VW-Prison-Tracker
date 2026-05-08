from datetime import datetime
from pydantic import BaseModel, Field


class OkResponse(BaseModel):
    ok: bool = True


class BossOut(BaseModel):
    id: int
    name: str
    cooldown_seconds: int
    last_killed_at: datetime | None
    spawn_at: datetime | None = None
    seconds_until_spawn: float | None = None

    model_config = {"from_attributes": True}


class EventBossKill(BaseModel):
    boss_name: str
    killed_at: datetime
    killed_by: str | None = None


class EventChatMessage(BaseModel):
    player_name: str
    message: str
    sent_at: datetime


class EventCatacombRun(BaseModel):
    player_name: str
    dungeon_name: str
    duration_sec: int
    finished_at: datetime


class EventFactionCapture(BaseModel):
    faction_name: str
    point_name: str
    captured_at: datetime
    duration_hours: int = 2


class AgentEvent(BaseModel):
    event_type: str = Field(..., pattern="^(boss_kill|chat_message|chat_message_batch|catacomb_run|faction_capture)$")
    boss_kill: EventBossKill | None = None
    chat_message: EventChatMessage | None = None
    chat_message_batch: list[EventChatMessage] | None = None
    catacomb_run: EventCatacombRun | None = None
    faction_capture: EventFactionCapture | None = None


class PlayerActivityOut(BaseModel):
    player_name: str
    message_count: int
    last_seen_at: datetime
    last_message: str | None

    model_config = {"from_attributes": True}


class CatacombTypeOut(BaseModel):
    id: int
    name: str
    display_name: str
    color: str

    model_config = {"from_attributes": True}


class CatacombRecordOut(BaseModel):
    player_name: str
    duration_sec: int
    finished_at: datetime
    catacomb_type: CatacombTypeOut

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    vime_token: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    vime_id: int
    vime_username: str
    vime_rank: str | None
    tg_id: int | None = None
    tg_username: str | None = None

    model_config = {"from_attributes": True}


class SubscriptionOut(BaseModel):
    boss_id: int
    boss_name: str
    notify_before_min: int
    notify_when: str = "always"
    enabled: bool = True


class SubscriptionIn(BaseModel):
    boss_id: int
    notify_before_min: int = 10
    notify_when: str = "always"


class TgGroupChatOut(BaseModel):
    id: int
    chat_id: int
    chat_title: str
    chat_username: str | None
    notify_mode: str
    notify_before_min: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TgGroupChatPatch(BaseModel):
    notify_mode: str | None = None
    notify_before_min: int | None = None


class GroupSubscriptionOut(BaseModel):
    id: int
    boss_id: int
    boss_name: str
    enabled: bool
    notify_before_min: int
    thread_id: int | None

    model_config = {"from_attributes": True}


class GroupSubscriptionIn(BaseModel):
    boss_id: int
    enabled: bool = True
    notify_before_min: int = 10
    thread_id: int | None = None


class RegisterGroupRequest(BaseModel):
    tg_id: int
    chat_id: int
    chat_title: str
    chat_username: str | None = None


class AgentStatusOut(BaseModel):
    online: bool
    last_seen_at: datetime | None
    seconds_ago: float | None


class FactionCaptureOut(BaseModel):
    id: int
    faction_name: str
    point_name: str
    captured_at: datetime
    duration_hours: int

    model_config = {"from_attributes": True}


class FactionStatsOut(BaseModel):
    faction_name: str
    capture_count: int
    last_captured_at: datetime | None

from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class BotSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../backend/.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Telegram
    bot_token: str = "CHANGE_ME"

    # API-ключ для запросов к /api/bot/* (тот же что AGENT_API_KEY в бэкенде)
    agent_api_key: str = "change-me-agent-key"

    # Backend API (внутри Docker-сети или localhost)
    backend_url: str = "http://localhost:8000"

    # Redis (для Pub/Sub уведомлений)
    redis_url: str = "redis://localhost:6379/0"

    # Интервал опроса планировщика (в секундах)
    scheduler_interval: int = 30


@lru_cache
def get_bot_settings() -> BotSettings:
    return BotSettings()

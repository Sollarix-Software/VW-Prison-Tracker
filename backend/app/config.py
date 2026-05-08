from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


JWT_EXPIRE_DAYS = 7

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_title: str = "Sollarix Backend"
    debug: bool = False
    secret_key: str = "change-me-in-production"
    agent_api_key: str = "change-me-agent-key"

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/sollarix"

    redis_url: str = "redis://localhost:6379/0"

    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = JWT_EXPIRE_DAYS * 24 * 60

    vimeworld_api_base: str = "https://api.vimeworld.com"
    vimeworld_skin_base: str = "https://skin.vimeworld.com"
    vimeworld_api_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()

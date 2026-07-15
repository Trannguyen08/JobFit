from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    app_name: str = "JobFit FastAPI"
    debug: bool = True

    # Database
    database_url: str = "postgresql+asyncpg://jobfit:jobfit_secret@localhost:5432/jobfit"

    # Redis / Celery
    redis_url: str = "redis://localhost:6379/0"

    # Anthropic
    anthropic_api_key: str = ""

    # Google Gemini (Free tier available)
    gemini_api_key: str = ""

    # Internal auth (shared with Django)
    internal_api_secret: str = "dev-internal-secret"

    # Crawler settings
    crawler_delay_seconds: float = 2.0
    max_jobs_per_source: int = 20

    # Telegram (optional)
    telegram_bot_token: str = ""

    # Uploads path (shared volume with Django)
    uploads_path: str = "/uploads"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()

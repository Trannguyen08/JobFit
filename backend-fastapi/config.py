import os
from functools import lru_cache

try:
    from pydantic_settings import BaseSettings

    class Settings(BaseSettings):
        # App
        app_name: str = "JobFit FastAPI"
        debug: bool = True

        # Database
        database_url: str = "postgresql+asyncpg://jobfit:jobfit_secret@localhost:5432/jobfit"

        # Redis / Celery
        redis_url: str = "redis://localhost:6379/0"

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

        # ── Backend URLs ─────────────────────────────────────────────────────────
        django_backend_url: str = "http://django-backend:8000"
        fastapi_base_url: str = "http://fastapi-backend:8001"

        # ── Crawler API URLs ─────────────────────────────────────────────────────
        careerviet_base_url: str = "https://careerviet.vn"
        careerviet_api_url: str = "https://careerviet.vn/api/v1/jobs/search"
        vietnamworks_base_url: str = "https://www.vietnamworks.com"
        vietnamworks_api_url: str = "https://ms.vietnamworks.com/job-search/v1.0/page"
        remotive_api_url: str = "https://remotive.com/api/remote-jobs"
        jobicy_api_url: str = "https://jobicy.com/api/v2/remote-jobs"
        arbeitnow_api_url: str = "https://www.arbeitnow.com/api/job-board-api"
        remoteok_api_url: str = "https://remoteok.com/api"
        topcv_base_url: str = "https://www.topcv.vn"
        itviec_base_url: str = "https://itviec.com"

        class Config:
            env_file = ".env"
            extra = "ignore"

except Exception as e:
    # Fallback dataclass for standalone local test scripts or environments without pydantic v2
    from dataclasses import dataclass

    @dataclass
    class Settings:
        app_name: str = "JobFit FastAPI"
        debug: bool = True
        database_url: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://jobfit:jobfit_secret@localhost:5432/jobfit")
        redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
        internal_api_secret: str = os.getenv("INTERNAL_API_SECRET", "dev-internal-secret")
        crawler_delay_seconds: float = float(os.getenv("CRAWLER_DELAY_SECONDS", "2.0"))
        max_jobs_per_source: int = int(os.getenv("MAX_JOBS_PER_SOURCE", "20"))
        telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
        uploads_path: str = os.getenv("UPLOADS_PATH", "/uploads")
        django_backend_url: str = os.getenv("DJANGO_BACKEND_URL", "http://django-backend:8000")
        fastapi_base_url: str = os.getenv("FASTAPI_BASE_URL", "http://fastapi-backend:8001")
        careerviet_base_url: str = os.getenv("CAREERVIET_BASE_URL", "https://careerviet.vn")
        careerviet_api_url: str = os.getenv("CAREERVIET_API_URL", "https://careerviet.vn/api/v1/jobs/search")
        vietnamworks_base_url: str = os.getenv("VIETNAMWORKS_BASE_URL", "https://www.vietnamworks.com")
        vietnamworks_api_url: str = os.getenv("VIETNAMWORKS_API_URL", "https://ms.vietnamworks.com/job-search/v1.0/page")
        remotive_api_url: str = os.getenv("REMOTIVE_API_URL", "https://remotive.com/api/remote-jobs")
        jobicy_api_url: str = os.getenv("JOBICY_API_URL", "https://jobicy.com/api/v2/remote-jobs")
        arbeitnow_api_url: str = os.getenv("ARBEITNOW_API_URL", "https://www.arbeitnow.com/api/job-board-api")
        remoteok_api_url: str = os.getenv("REMOTEOK_API_URL", "https://remoteok.com/api")
        topcv_base_url: str = os.getenv("TOPCV_BASE_URL", "https://www.topcv.vn")
        itviec_base_url: str = os.getenv("ITVIEC_BASE_URL", "https://itviec.com")


@lru_cache()
def get_settings() -> Settings:
    return Settings()

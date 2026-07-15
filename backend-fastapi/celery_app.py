from celery import Celery
from config import get_settings

settings = get_settings()

celery_app = Celery(
    "jobfit",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["tasks.celery_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Ho_Chi_Minh",
    enable_utc=True,
    task_routes={
        "tasks.celery_tasks.crawl_source_task": {"queue": "crawl"},
        "tasks.celery_tasks.parse_jd_task": {"queue": "parse"},
        "tasks.celery_tasks.match_jd_task": {"queue": "match"},
        "tasks.celery_tasks.process_session_task": {"queue": "crawl"},
    },
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

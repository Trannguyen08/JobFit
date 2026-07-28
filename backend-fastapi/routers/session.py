from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
from typing import Optional

from config import get_settings
from tasks.celery_tasks import process_session_task, _save_task_id

settings = get_settings()
router = APIRouter()

internal_key_header = APIKeyHeader(name="X-Internal-Secret", auto_error=False)


def verify_internal(key: str = Depends(internal_key_header)):
    if key != settings.internal_api_secret:
        raise HTTPException(status_code=403, detail="Unauthorized")


class ProcessSessionRequest(BaseModel):
    session_id: str
    cv_file_path: str
    job_query: str
    level: str
    callback_url: Optional[str] = None


class SessionStatusResponse(BaseModel):
    session_id: str
    task_id: Optional[str]
    status: str


@router.post("/process")
async def process_session(
    payload: ProcessSessionRequest,
    _: None = Depends(verify_internal),
):
    """Trigger async Celery pipeline: crawl → parse JDs → match → feedback."""
    task = process_session_task.apply_async(
        kwargs={
            "session_id": payload.session_id,
            "cv_file_path": payload.cv_file_path,
            "job_query": payload.job_query,
            "level": payload.level,
            "callback_url": payload.callback_url,
        },
        queue="crawl",
    )
    _save_task_id(payload.session_id, task.id)
    return {"session_id": payload.session_id, "task_id": task.id, "status": "queued"}


@router.get("/{session_id}/status")
async def get_session_status(
    session_id: str,
    _: None = Depends(verify_internal),
):
    """Poll processing status for a session via Celery task result."""
    from celery_app import celery_app
    from celery.result import AsyncResult

    # Look up the task in Redis by session_id key
    import redis
    r = redis.from_url(settings.redis_url)
    task_id = r.get(f"session_task:{session_id}")

    if not task_id:
        return {"session_id": session_id, "status": "not_found"}

    task_id = task_id.decode()
    result = AsyncResult(task_id, app=celery_app)
    return {
        "session_id": session_id,
        "task_id": task_id,
        "status": result.status,
        "info": result.info if isinstance(result.info, dict) else str(result.info),
    }

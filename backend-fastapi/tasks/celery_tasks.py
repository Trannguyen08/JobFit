"""
Celery tasks for the JobFit AI pipeline.
Pipeline per session:
  1. parse_cv_task        — PDF → structured CV profile
  2. crawl_source_task    — fetch jobs from one source (runs in parallel)
  3. parse_jd_task        — raw job → structured JD JSON
  4. match_jd_task        — CV vs JD → score + feedback
  5. process_session_task — orchestrator that chains all above
"""
import asyncio
import json
import os
import httpx
import redis as redis_lib

from celery_app import celery_app
from config import get_settings

settings = get_settings()


def _run_async(coro):
    """Run an async coroutine in a sync Celery task context."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def _save_task_id(session_id: str, task_id: str):
    """Store task ID in Redis so frontend can poll status."""
    r = redis_lib.from_url(settings.redis_url)
    r.setex(f"session_task:{session_id}", 3600, task_id)  # TTL 1 hour


def _notify_django(callback_url: str, data: dict):
    """Notify Django backend of session status update."""
    if not callback_url:
        return
    try:
        httpx.patch(
            callback_url,
            json=data,
            headers={"X-Internal-Secret": settings.internal_api_secret},
            timeout=5.0,
        )
    except Exception as e:
        print(f"[Tasks] Django callback failed: {e}")


@celery_app.task(bind=True, name="tasks.celery_tasks.process_session_task", queue="crawl")
def process_session_task(
    self,
    session_id: str,
    cv_file_path: str,
    job_query: str,
    level: str,
    callback_url: str = None,
):
    """
    Main orchestrator task.
    1. Parse CV
    2. Crawl all enabled sources in parallel (chord)
    3. For each job: parse JD → match → store results
    4. Update session status
    """
    from celery import group, chord

    _save_task_id(session_id, self.request.id)
    _notify_django(callback_url, {"status": "processing"})

    self.update_state(state="PROGRESS", meta={"step": "parsing_cv", "session_id": session_id})

    # Step 1: Parse CV
    cv_result = _parse_cv_sync(cv_file_path)

    self.update_state(state="PROGRESS", meta={"step": "crawling", "session_id": session_id})

    # Step 2: Get enabled sources from Django (or use defaults)
    enabled_sources = _get_enabled_sources()

    # Step 3: Crawl all sources + process each job
    all_results = []
    for source_adapter in enabled_sources:
        try:
            self.update_state(
                state="PROGRESS",
                meta={"step": f"crawling_{source_adapter}", "session_id": session_id},
            )
            raw_jobs = _crawl_source_sync(source_adapter, job_query, level)
            for raw_job in raw_jobs:
                try:
                    jd_parsed = _parse_jd_sync(raw_job)
                    match_result = _match_sync(cv_result, jd_parsed)
                    all_results.append({
                        "source_platform": source_adapter,
                        "raw_job": raw_job,
                        "jd_parsed": jd_parsed,
                        "match": match_result,
                    })
                except Exception as e:
                    print(f"[Tasks] Error processing job from {source_adapter}: {e}")
        except Exception as e:
            print(f"[Tasks] Error crawling {source_adapter}: {e}")

    # Step 4: Store results in Django DB via API
    total_jobs = _store_results(session_id, cv_result, all_results, callback_url)

    # Step 5: Final status update
    _notify_django(callback_url, {"status": "completed", "total_jobs_found": total_jobs})

    return {"status": "completed", "session_id": session_id, "total_jobs": total_jobs}


def _resolve_cv_path(cv_file_path: str) -> str:
    """Resolve cv_file_path to absolute path in Celery container.
    Django sends a relative path like 'cvs/abc.pdf'.
    Celery mounts the shared volume at /uploads/, so we prepend that.
    If the path is already absolute and exists, return as-is.
    """
    if os.path.isabs(cv_file_path) and os.path.exists(cv_file_path):
        return cv_file_path
    # Try /uploads/ mount point (celery-worker container)
    candidate = os.path.join("/uploads", cv_file_path)
    if os.path.exists(candidate):
        return candidate
    # Fallback: try /app/uploads/ (in case path points to django container layout)
    candidate2 = os.path.join("/app/uploads", cv_file_path)
    if os.path.exists(candidate2):
        return candidate2
    # Return best guess so the error is descriptive
    return candidate


def _parse_cv_sync(cv_file_path: str) -> dict:
    """Synchronous wrapper for CV parsing."""
    from parsers.cv_parser import parse_cv_from_bytes
    try:
        resolved = _resolve_cv_path(cv_file_path)
        print(f"[Tasks] Parsing CV from: {resolved}")
        with open(resolved, "rb") as f:
            content = f.read()
        result = _run_async(parse_cv_from_bytes(content, os.path.basename(resolved)))
        return result.get("parsed", {})
    except Exception as e:
        print(f"[Tasks] CV parse error ({cv_file_path}): {e}")
        return {}


def _get_enabled_sources() -> list[str]:
    """Fetch enabled adapter types from Django API."""
    try:
        django_url = settings.fastapi_base_url.replace("8001", "8000") if "8001" in settings.fastapi_base_url else "http://django-backend:8000"
        resp = httpx.get(
            f"{django_url}/api/job-sources/",
            headers={"X-Internal-Secret": settings.internal_api_secret},
            timeout=5.0,
        )
        sources = resp.json()
        if isinstance(sources, list):
            return [s["adapter_type"] for s in sources if s.get("enabled")]
        return ["topcv", "itviec", "careerviet", "vietnamworks"]
    except Exception:
        return ["topcv", "itviec", "careerviet", "vietnamworks"]


def _crawl_source_sync(adapter_type: str, keyword: str, level: str) -> list:
    """Synchronous crawl for one source."""
    from crawlers import get_enabled_crawlers
    crawlers = get_enabled_crawlers([adapter_type])
    if not crawlers:
        return []
    crawler = crawlers[0]
    raw_jobs = _run_async(crawler.fetch_jobs(keyword, level))
    return [
        {
            "source_platform": rj.source_platform,
            "source_url": rj.source_url,
            "title": rj.title,
            "company": rj.company,
            "raw_text": rj.raw_text,
            "salary": rj.salary,
            "location": rj.location,
            "posted_at": rj.posted_at,
        }
        for rj in raw_jobs
    ]


def _parse_jd_sync(raw_job: dict) -> dict:
    """Synchronous wrapper for JD parsing."""
    from parsers.jd_parser import parse_jd
    from crawlers.base import RawJob
    rj = RawJob(**{k: v for k, v in raw_job.items() if k in RawJob.__dataclass_fields__})
    return _run_async(parse_jd(rj))


def _match_sync(cv_profile: dict, jd_parsed: dict) -> dict:
    """Synchronous matching: embedding + LLM scorer."""
    from matchers.embedding import compute_cv_jd_similarity
    from matchers.llm_scorer import score_and_feedback, compute_final_score

    embedding_score = compute_cv_jd_similarity(cv_profile, jd_parsed)
    score_result = _run_async(score_and_feedback(cv_profile, jd_parsed, embedding_score))
    llm_score = score_result.get("match_score", embedding_score * 100)
    final_score = compute_final_score(embedding_score, llm_score)
    score_result["final_score"] = final_score
    return score_result


def _store_results(session_id: str, cv_result: dict, all_results: list, callback_url: str) -> int:
    """
    Persist results to Django DB via internal API call.
    Returns total jobs stored.
    """
    django_base = "http://django-backend:8000"
    try:
        # Store CV profile
        httpx.post(
            f"{django_base}/api/sessions/{session_id}/store-cv/",
            json={"parsed_json": cv_result, "raw_text": ""},
            headers={"X-Internal-Secret": settings.internal_api_secret},
            timeout=10.0,
        )
    except Exception as e:
        print(f"[Tasks] Store CV error: {e}")

    stored = 0
    for i, result in enumerate(sorted(all_results, key=lambda x: -x["match"]["final_score"])):
        try:
            httpx.post(
                f"{django_base}/api/sessions/{session_id}/store-job/",
                json={
                    "source_platform": result["source_platform"],
                    "raw_job": result["raw_job"],
                    "jd_parsed": result["jd_parsed"],
                    "match": result["match"],
                    "ranked_position": i + 1,
                },
                headers={"X-Internal-Secret": settings.internal_api_secret},
                timeout=10.0,
            )
            stored += 1
        except Exception as e:
            print(f"[Tasks] Store job error: {e}")

    return stored


# ─── Individual sub-tasks (can be used standalone) ──────────────────────────

@celery_app.task(name="tasks.celery_tasks.crawl_source_task", queue="crawl")
def crawl_source_task(adapter_type: str, keyword: str, level: str) -> list:
    """Crawl a single source and return raw jobs."""
    return _crawl_source_sync(adapter_type, keyword, level)


@celery_app.task(name="tasks.celery_tasks.parse_jd_task", queue="parse")
def parse_jd_task(raw_job: dict) -> dict:
    """Parse a single raw job dict into structured JD."""
    return _parse_jd_sync(raw_job)


@celery_app.task(name="tasks.celery_tasks.match_jd_task", queue="match")
def match_jd_task(cv_profile: dict, jd_parsed: dict) -> dict:
    """Match CV against JD and return score + feedback."""
    return _match_sync(cv_profile, jd_parsed)

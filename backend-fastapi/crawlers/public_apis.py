"""
Public API crawler adapters.

These sources expose job data without API keys, which makes them useful as
stable fallback sources when HTML-heavy job boards change markup or block bots.
All API URLs are loaded from settings / env variables.
"""
import re
from html import unescape
from typing import Iterable, List

import httpx

from .base import BaseCrawler, RawJob
from config import get_settings

settings = get_settings()


def _clean_html(value: str | None) -> str:
    if not value:
        return ""
    value = unescape(str(value))
    text = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", text).strip()


def _as_text(value) -> str:
    if isinstance(value, list):
        return " ".join(str(item) for item in value)
    return str(value or "")


def _keyword_terms(keyword: str) -> list[str]:
    return [term for term in re.split(r"[\s,+/.-]+", keyword.lower()) if len(term) >= 2]


def _matches_keyword(keyword: str, fields: Iterable[str | None]) -> bool:
    terms = _keyword_terms(keyword)
    if not terms:
        return True
    haystack = " ".join(_as_text(field) for field in fields).lower()
    return any(term in haystack for term in terms)


class RemotiveCrawler(BaseCrawler):
    ENABLED = True
    PLATFORM = "remotive"

    HEADERS = {"User-Agent": "JobFit/1.0"}

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        api_url = settings.remotive_api_url
        params = {"search": keyword, "limit": self.max_jobs}
        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True, timeout=20) as client:
            resp = await client.get(api_url, params=params)
            resp.raise_for_status()
            jobs = resp.json().get("jobs", [])

        results: list[RawJob] = []
        for item in jobs:
            title = item.get("title") or ""
            company = item.get("company_name") or "N/A"
            description = _clean_html(item.get("description"))
            if not title or not _matches_keyword(keyword, [title, company, description, item.get("category")]):
                continue
            results.append(
                RawJob(
                    source_platform="Remotive",
                    source_url=item.get("url") or "",
                    title=title,
                    company=company,
                    raw_text=f"{title} | {company} | {description}",
                    salary=item.get("salary") or None,
                    location=item.get("candidate_required_location") or "Remote",
                    posted_at=item.get("publication_date") or None,
                    extra={"category": item.get("category"), "tags": item.get("tags") or []},
                )
            )
        return results[: self.max_jobs]


class JobicyCrawler(BaseCrawler):
    ENABLED = True
    PLATFORM = "jobicy"

    HEADERS = {"User-Agent": "JobFit/1.0"}

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        api_url = settings.jobicy_api_url
        params = {"count": self.max_jobs, "tag": keyword.split()[0].lower() if keyword else "developer"}
        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True, timeout=20) as client:
            resp = await client.get(api_url, params=params)
            resp.raise_for_status()
            jobs = resp.json().get("jobs", [])

        results: list[RawJob] = []
        for item in jobs:
            title = item.get("jobTitle") or ""
            company = item.get("companyName") or "N/A"
            description = _clean_html(item.get("jobDescription"))
            if not title or not _matches_keyword(keyword, [title, company, description, item.get("jobIndustry")]):
                continue
            results.append(
                RawJob(
                    source_platform="Jobicy",
                    source_url=item.get("url") or item.get("jobUrl") or "",
                    title=title,
                    company=company,
                    raw_text=f"{title} | {company} | {description}",
                    salary=item.get("annualSalaryMin") or None,
                    location=item.get("jobGeo") or "Remote",
                    posted_at=item.get("pubDate") or None,
                    extra={"job_type": item.get("jobType"), "industry": item.get("jobIndustry")},
                )
            )
        return results[: self.max_jobs]


class ArbeitnowCrawler(BaseCrawler):
    ENABLED = True
    PLATFORM = "arbeitnow"

    HEADERS = {"User-Agent": "JobFit/1.0"}

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        api_url = settings.arbeitnow_api_url
        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True, timeout=20) as client:
            resp = await client.get(api_url, params={"search": keyword})
            resp.raise_for_status()
            jobs = resp.json().get("data", [])

        results: list[RawJob] = []
        for item in jobs:
            title = item.get("title") or ""
            company = item.get("company_name") or "N/A"
            description = _clean_html(item.get("description"))
            tags = item.get("tags") or []
            if not title or not _matches_keyword(keyword, [title, company, description, " ".join(tags)]):
                continue
            results.append(
                RawJob(
                    source_platform="Arbeitnow",
                    source_url=item.get("url") or "",
                    title=title,
                    company=company,
                    raw_text=f"{title} | {company} | {description}",
                    location=item.get("location") or None,
                    posted_at=str(item.get("created_at") or "") or None,
                    extra={"remote": item.get("remote"), "tags": tags},
                )
            )
        return results[: self.max_jobs]


class RemoteOKCrawler(BaseCrawler):
    ENABLED = True
    PLATFORM = "remoteok"

    HEADERS = {"User-Agent": "JobFit/1.0", "Accept": "application/json"}

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        api_url = settings.remoteok_api_url
        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True, timeout=20) as client:
            resp = await client.get(api_url)
            resp.raise_for_status()
            jobs = resp.json()

        results: list[RawJob] = []
        for item in jobs:
            if not isinstance(item, dict) or "position" not in item:
                continue
            title = item.get("position") or ""
            company = item.get("company") or "N/A"
            description = _clean_html(item.get("description"))
            tags = item.get("tags") or []
            if not title or not _matches_keyword(keyword, [title, company, description, " ".join(tags)]):
                continue
            salary = None
            if item.get("salary_min") or item.get("salary_max"):
                salary = f"{item.get('salary_min') or ''}-{item.get('salary_max') or ''}".strip("-")
            results.append(
                RawJob(
                    source_platform="RemoteOK",
                    source_url=item.get("url") or "",
                    title=title,
                    company=company,
                    raw_text=f"{title} | {company} | {description}",
                    salary=salary,
                    location=item.get("location") or "Remote",
                    posted_at=item.get("date") or None,
                    extra={"tags": tags},
                )
            )
            if len(results) >= self.max_jobs:
                break
        return results[: self.max_jobs]

"""
VietnamWorks crawler adapter.
VietnamWorks exposes a JSON API endpoint — more stable than HTML scraping.
Check robots.txt: https://www.vietnamworks.com/robots.txt
"""
import asyncio
from typing import List
from urllib.parse import quote_plus

import httpx

from .base import BaseCrawler, RawJob


class VietnamWorksCrawler(BaseCrawler):
    ENABLED = True
    PLATFORM = "vietnamworks"

    BASE_URL = "https://www.vietnamworks.com"
    API_URL = "https://ms.vietnamworks.com/job-search/v1.0/page"
    HEADERS = {
        "User-Agent": "JobFit-Bot/1.0 (internal tool; contact: admin@jobfit.internal)",
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Referer": "https://www.vietnamworks.com/",
    }

    # VietnamWorks level IDs (approximate mapping)
    LEVEL_MAP = {
        "intern": [7],          # Intern/Student
        "fresher": [6],         # Entry Level
        "junior": [5, 6],       # Junior/Entry
        "middle": [4, 5],       # Mid-Senior
        "senior": [3, 4],       # Senior
        "tech_lead": [2, 3],    # Manager/Director
    }

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        level_ids = self.LEVEL_MAP.get(level, [])

        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True, timeout=15) as client:
            for page in range(0, 3):  # 0-indexed pages
                if len(jobs) >= self.max_jobs:
                    break
                try:
                    payload = {
                        "query": keyword,
                        "filter": [],
                        "ranges": [],
                        "order": [],
                        "hitsPerPage": 20,
                        "page": page,
                        "retrieveFields": [
                            "jobTitle", "companyName", "salary", "location",
                            "onlineOn", "jobUrl", "requirementSkills",
                        ],
                    }
                    if level_ids:
                        payload["filter"].append({"field": "jobLevel", "values": level_ids})

                    resp = await client.post(self.API_URL, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    new_jobs = self._parse_response(data)
                    jobs.extend(new_jobs)
                    if not new_jobs:
                        break
                    await asyncio.sleep(self.delay_seconds)
                except Exception as e:
                    print(f"[VietnamWorks] Error on page {page}: {e}")
                    break

        return jobs[: self.max_jobs]

    def _parse_response(self, data: dict) -> List[RawJob]:
        results = []
        hits = data.get("data", {}).get("hits", data.get("hits", []))

        for hit in hits:
            try:
                title = hit.get("jobTitle", "")
                company = hit.get("companyName", "N/A")
                salary = hit.get("salary", None)
                location = hit.get("location", {})
                if isinstance(location, dict):
                    location = location.get("name", "")
                job_url = hit.get("jobUrl", "")
                if job_url and not job_url.startswith("http"):
                    job_url = f"{self.BASE_URL}/{job_url}"
                posted_at = hit.get("onlineOn", None)
                skills = hit.get("requirementSkills", [])

                raw_text = (
                    f"{title} | {company} | {salary or ''} | "
                    f"{location} | Skills: {', '.join(skills) if skills else ''}"
                )

                if title:
                    results.append(RawJob(
                        source_platform="VietnamWorks",
                        source_url=job_url,
                        title=title,
                        company=company,
                        raw_text=raw_text,
                        salary=str(salary) if salary else None,
                        location=str(location) if location else None,
                        posted_at=str(posted_at) if posted_at else None,
                        extra={"skills": skills},
                    ))
            except Exception:
                continue

        return results

"""
TopCV crawler adapter.
Respectful crawling: custom User-Agent, delay between requests, caches results.
Check robots.txt: https://www.topcv.vn/robots.txt before enabling.
"""
import asyncio
import re
from typing import List
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup

from .base import BaseCrawler, RawJob


class TopCVCrawler(BaseCrawler):
    ENABLED = True
    PLATFORM = "topcv"

    BASE_URL = "https://www.topcv.vn"
    HEADERS = {
        "User-Agent": "JobFit-Bot/1.0 (internal tool; contact: admin@jobfit.internal)",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
    }

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        query = quote_plus(keyword)

        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True, timeout=15) as client:
            for page in range(1, 4):  # Max 3 pages
                if len(jobs) >= self.max_jobs:
                    break
                try:
                    url = f"{self.BASE_URL}/tim-viec-lam-{query}?keyword={query}&page={page}"
                    resp = await client.get(url)
                    resp.raise_for_status()
                    new_jobs = self._parse_listing(resp.text, keyword)
                    jobs.extend(new_jobs)
                    if not new_jobs:
                        break
                    await asyncio.sleep(self.delay_seconds)
                except Exception as e:
                    print(f"[TopCV] Error on page {page}: {e}")
                    break

        # Filter by level keyword in title/text
        jobs = self._filter_by_level(jobs, level)
        return jobs[: self.max_jobs]

    def _parse_listing(self, html: str, keyword: str) -> List[RawJob]:
        soup = BeautifulSoup(html, "lxml")
        results = []

        # TopCV job cards have class "job-item-search-result"
        cards = soup.select(".job-item-search-result, .job-item, [data-job-id]")

        for card in cards:
            try:
                title_el = card.select_one(".title, h3 a, .job-title a")
                company_el = card.select_one(".company, .company-name, .name-company")
                salary_el = card.select_one(".salary, .job-salary")
                url_el = card.select_one("a[href*='/viec-lam/']")
                posted_el = card.select_one(".time, .posted-date, .job-updated-date")

                title = title_el.get_text(strip=True) if title_el else keyword
                company = company_el.get_text(strip=True) if company_el else "N/A"
                salary = salary_el.get_text(strip=True) if salary_el else None
                href = url_el["href"] if url_el else ""
                job_url = href if href.startswith("http") else f"{self.BASE_URL}{href}"
                posted = posted_el.get_text(strip=True) if posted_el else None

                raw_text = card.get_text(separator=" ", strip=True)

                if title and company:
                    results.append(RawJob(
                        source_platform="TopCV",
                        source_url=job_url,
                        title=title,
                        company=company,
                        raw_text=raw_text,
                        salary=salary,
                        posted_at=posted,
                    ))
            except Exception:
                continue

        return results

    def _filter_by_level(self, jobs: List[RawJob], level: str) -> List[RawJob]:
        """Loose filter — keep jobs where level hint appears in text."""
        level_hints = {
            "intern": ["intern", "thực tập", "internship"],
            "fresher": ["fresher", "fresh", "mới ra trường", "0-1"],
            "junior": ["junior", "1-2 năm", "entry"],
            "middle": ["middle", "mid", "2-4 năm", "3 năm"],
            "senior": ["senior", "sr.", "4+ năm", "5 năm"],
            "tech_lead": ["lead", "tech lead", "team lead", "manager"],
        }
        hints = level_hints.get(level, [])
        if not hints:
            return jobs

        filtered = []
        for job in jobs:
            text_lower = (job.title + " " + job.raw_text).lower()
            if any(h in text_lower for h in hints):
                filtered.append(job)

        # If filter is too strict, return all jobs (let LLM decide)
        return filtered if len(filtered) >= 3 else jobs

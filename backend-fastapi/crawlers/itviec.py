"""
ITviec crawler adapter.
ITviec focuses on IT/tech jobs in Vietnam — excellent for software engineering roles.
Check robots.txt: https://itviec.com/robots.txt
"""
import asyncio
from typing import List
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup

from .base import BaseCrawler, RawJob
from config import get_settings

settings = get_settings()


class ITviecCrawler(BaseCrawler):
    ENABLED = True
    PLATFORM = "itviec"

    @property
    def BASE_URL(self) -> str:
        return settings.itviec_base_url

    HEADERS = {
        "User-Agent": "JobFit-Bot/1.0 (internal tool; contact: admin@jobfit.internal)",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
    }

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        query = quote_plus(keyword.replace(" ", "-").lower())

        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True, timeout=15) as client:
            for page in range(1, 4):
                if len(jobs) >= self.max_jobs:
                    break
                try:
                    url = f"{self.BASE_URL}/it-jobs/{query}?page={page}"
                    resp = await client.get(url)
                    resp.raise_for_status()
                    new_jobs = self._parse_listing(resp.text)
                    jobs.extend(new_jobs)
                    if not new_jobs:
                        break
                    await asyncio.sleep(self.delay_seconds)
                except Exception as e:
                    print(f"[ITviec] Error on page {page}: {e}")
                    break

        return jobs[: self.max_jobs]

    def _parse_listing(self, html: str) -> List[RawJob]:
        soup = BeautifulSoup(html, "html.parser")
        results = []

        # ITviec uses .job_content or similar job card classes
        cards = soup.select(".job_content, .job-content, article.job, [class*='job-card']")
        if not cards:
            # Fallback: generic approach
            cards = soup.select("div[data-job-id], li[data-job-id]")

        for card in cards:
            try:
                title_el = card.select_one("h2 a, h3 a, .job-title a, a[class*='title']")
                company_el = card.select_one(".employer-name, .company-name, a[class*='company']")
                salary_el = card.select_one(".salary-text, [class*='salary']")
                url_el = card.select_one("a[href*='/job/'], a[href*='/viec-lam/']")
                location_el = card.select_one(".location, [class*='location']")

                title = title_el.get_text(strip=True) if title_el else ""
                company = company_el.get_text(strip=True) if company_el else "N/A"
                salary = salary_el.get_text(strip=True) if salary_el else None
                location = location_el.get_text(strip=True) if location_el else None
                href = url_el["href"] if url_el else ""
                job_url = href if href.startswith("http") else f"{self.BASE_URL}{href}"

                raw_text = card.get_text(separator=" ", strip=True)

                if title:
                    results.append(RawJob(
                        source_platform="ITviec",
                        source_url=job_url,
                        title=title,
                        company=company,
                        raw_text=raw_text,
                        salary=salary,
                        location=location,
                    ))
            except Exception:
                continue

        return results

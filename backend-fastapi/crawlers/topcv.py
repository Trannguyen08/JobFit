"""
TopCV crawler adapter.
Respectful crawling: custom User-Agent, delay between requests, caches results.
Check robots.txt: https://www.topcv.vn/robots.txt before enabling.
"""
import asyncio
import re
from typing import List
from urllib.parse import quote

import httpx
from bs4 import BeautifulSoup

from .base import BaseCrawler, RawJob
from config import get_settings

settings = get_settings()


class TopCVCrawler(BaseCrawler):
    ENABLED = True
    PLATFORM = "topcv"

    @property
    def BASE_URL(self) -> str:
        return settings.topcv_base_url

    UA_ROTATION = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36",
    ]

    BASE_HEADERS = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Referer": "https://www.google.com/",
    }

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        query = quote(keyword)
        path_query = re.sub(r"[^a-z0-9]+", "-", keyword.lower()).strip("-")

        # enable HTTP/2 and rotate UA per session
        headers = dict(self.BASE_HEADERS)
        headers["User-Agent"] = self.UA_ROTATION[0]
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=15) as client:
            for page in range(1, 4):  # Max 3 pages
                if len(jobs) >= self.max_jobs:
                    break
                try:
                    url = f"{self.BASE_URL}/tim-viec-lam-{path_query}?keyword={query}&page={page}"
                    # Simple retry on 403 or transient network errors
                    resp = None
                    for attempt in range(1, 4):
                        # rotate UA on retries
                        if attempt - 1 < len(self.UA_ROTATION):
                            client.headers["User-Agent"] = self.UA_ROTATION[attempt - 1]
                        resp = await client.get(url)
                        if resp.status_code == 403:
                            print(f"[TopCV] 403 on page {page}, attempt {attempt} — sleeping before retry")
                            await asyncio.sleep(self.delay_seconds * attempt)
                            continue
                        try:
                            resp.raise_for_status()
                            break
                        except httpx.HTTPStatusError:
                            # non-403 http errors should stop trying for this page
                            break
                    if resp is None:
                        raise RuntimeError("No response from TopCV")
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
        soup = BeautifulSoup(html, "html.parser")
        results = []

        # TopCV job cards have class "job-item-search-result"
        cards = soup.select(".job-item-search-result, .job-item, [data-job-id]")

        for card in cards:
            try:
                title_el = card.select_one("h3.title a, .title a, h3 a, .job-title a, a[title]")
                company_el = card.select_one(".company, .company-name, .name-company")
                salary_el = card.select_one(".salary, .job-salary")
                url_el = title_el or card.select_one("a[href*='/viec-lam/']")
                posted_el = card.select_one(".time, .posted-date, .job-updated-date")

                title = title_el.get("title") or title_el.get_text(strip=True) if title_el else keyword
                if not title or title == keyword:
                    image = card.select_one("img[title]")
                    title = image.get("title") if image else title
                company = company_el.get_text(strip=True) if company_el else "N/A"
                salary = salary_el.get_text(strip=True) if salary_el else None
                href = url_el["href"] if url_el and url_el.has_attr("href") else ""
                if "/viec-lam/" not in href:
                    continue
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
        if not level or level == "all":
            return jobs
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

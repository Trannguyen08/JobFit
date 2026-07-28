"""
VietnamWorks crawler adapter.
VietnamWorks exposes a JSON API endpoint — more stable than HTML scraping.
Check robots.txt: https://www.vietnamworks.com/robots.txt
"""
import asyncio
import json
import re
from typing import List
from urllib.parse import quote_plus, urljoin

import httpx
from bs4 import BeautifulSoup

from .base import BaseCrawler, RawJob
from config import get_settings

settings = get_settings()


class VietnamWorksCrawler(BaseCrawler):
    ENABLED = True
    PLATFORM = "vietnamworks"

    @property
    def BASE_URL(self) -> str:
        return settings.vietnamworks_base_url

    @property
    def API_URL(self) -> str:
        return settings.vietnamworks_api_url

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
        "Referer": "https://www.vietnamworks.com/",
    }

    # VietnamWorks level IDs (approximate mapping)
    LEVEL_MAP = {
        "all": [],
        "intern": [7],          # Intern/Student
        "fresher": [6],         # Entry Level
        "junior": [5, 6],       # Junior/Entry
        "middle": [4, 5],       # Mid-Senior
        "senior": [3, 4],       # Senior
        "tech_lead": [2, 3],    # Manager/Director
    }

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        seen_urls = set()
        level_ids = self.LEVEL_MAP.get(level, [])

        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True, timeout=15) as client:
            for page in range(0, 3):
                if len(jobs) >= self.max_jobs:
                    break
                try:
                    new_jobs = await self._fetch_api_page(client, keyword, level_ids, page)
                    if not new_jobs:
                        new_jobs = await self._fetch_html_fallback(client, keyword, page)

                    added = 0
                    for job in new_jobs:
                        key = job.source_url or f"{job.title}:{job.company}"
                        if key in seen_urls:
                            continue
                        seen_urls.add(key)
                        jobs.append(job)
                        added += 1
                        if len(jobs) >= self.max_jobs:
                            break
                    if not new_jobs:
                        break
                    if added:
                        await asyncio.sleep(self.delay_seconds)
                except Exception as e:
                    print(f"[VietnamWorks] Error on page {page}: {e}")

        return jobs[: self.max_jobs]

    async def _fetch_api_page(
        self,
        client: httpx.AsyncClient,
        keyword: str,
        level_ids: List[int],
        page: int,
    ) -> List[RawJob]:
        filter_data = []
        if level_ids:
            filter_data.append({"field": "jobLevel", "values": level_ids})

        payloads = [
            {
                "query": keyword,
                "filter": filter_data,
                "ranges": [],
                "order": [],
                "hitsPerPage": 20,
                "page": page,
                "retrieveFields": [
                    "jobTitle", "companyName", "salary", "location",
                    "onlineOn", "jobUrl", "requirementSkills", "skills",
                ],
            },
            {
                "keyword": keyword,
                "page": page,
                "size": 20,
                "jobLevel": level_ids,
            },
        ]

        for payload in payloads:
            try:
                resp = await client.post(
                    self.API_URL,
                    json=payload,
                    headers={**self.HEADERS, "Content-Type": "application/json"},
                )
                if resp.status_code in {403, 404, 429}:
                    continue
                resp.raise_for_status()
                return self._parse_response(resp.json())
            except Exception as e:
                print(f"[VietnamWorks] API attempt failed on page {page}: {e}")
        return []

    def _parse_response(self, data: dict) -> List[RawJob]:
        results = []
        hits = (
            data.get("data", {}).get("hits")
            or data.get("data", {}).get("jobs")
            or data.get("jobs")
            or data.get("hits")
            or data.get("result")
            or []
        )

        for hit in hits:
            try:
                title = self._pick(hit, "jobTitle", "title", "job_title", "name")
                company = self._pick(hit, "companyName", "company", "company_name") or "N/A"
                if isinstance(company, dict):
                    company = self._pick(company, "name", "companyName") or "N/A"
                salary = self._pick(hit, "salary", "salaryRange", "salary_range")
                location = self._pick(hit, "location", "locations", "jobLocations")
                if isinstance(location, dict):
                    location = self._pick(location, "name", "cityName", "address")
                elif isinstance(location, list):
                    location = ", ".join(
                        str(self._pick(item, "name", "cityName", "address") or item)
                        for item in location[:3]
                    )
                job_url = self._pick(hit, "jobUrl", "url", "canonicalUrl", "slug")
                job_url = self._normalize_url(job_url)
                posted_at = self._pick(hit, "onlineOn", "postedDate", "posted_at", "createdOn")
                skills = self._pick(hit, "requirementSkills", "skills", "tags") or []
                if isinstance(skills, list):
                    skill_text = ", ".join(str(item.get("name", item)) if isinstance(item, dict) else str(item) for item in skills)
                else:
                    skill_text = str(skills)

                raw_text = (
                    f"{title} | {company} | {salary or ''} | "
                    f"{location or ''} | Skills: {skill_text}"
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

    async def _fetch_html_fallback(self, client: httpx.AsyncClient, keyword: str, page: int) -> List[RawJob]:
        """Fallback to scraping VietnamWorks public HTML search results when API is unavailable."""
        results: List[RawJob] = []
        page_num = page + 1
        query = quote_plus(keyword)
        urls = [
            f"{self.BASE_URL}/tim-viec-lam/tat-ca-viec-lam?g=5&q={query}&page={page_num}",
            f"{self.BASE_URL}/viec-lam?q={query}&page={page_num}",
            f"{self.BASE_URL}/tim-kiem?keyword={query}&page={page_num}",
        ]
        for search_url in urls:
            try:
                resp = await client.get(search_url)
                if resp.status_code in {403, 404, 429}:
                    continue
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "html.parser")
                parsed = self._parse_embedded_json(soup) or self._parse_html_cards(soup)
                results.extend(parsed)
                if results:
                    break
            except Exception as e:
                print(f"[VietnamWorks] HTML fallback failed for {search_url}: {e}")

        return results

    def _parse_embedded_json(self, soup: BeautifulSoup) -> List[RawJob]:
        jobs = []
        script = soup.select_one("script#__NEXT_DATA__")
        if script and script.string:
            try:
                payload = json.loads(script.string)
                jobs.extend(self._parse_response({"jobs": self._find_job_dicts(payload)}))
            except Exception:
                pass

        if jobs:
            return jobs

        for script in soup.select("script[type='application/ld+json']"):
            try:
                payload = json.loads(script.string or "{}")
                items = payload if isinstance(payload, list) else [payload]
                for item in items:
                    if item.get("@type") != "JobPosting":
                        continue
                    hiring = item.get("hiringOrganization") or {}
                    location = item.get("jobLocation") or {}
                    if isinstance(location, list):
                        location = location[0] if location else {}
                    address = location.get("address", {}) if isinstance(location, dict) else {}
                    jobs.append(RawJob(
                        source_platform="VietnamWorks",
                        source_url=self._normalize_url(item.get("url", "")),
                        title=item.get("title", ""),
                        company=hiring.get("name", "N/A") if isinstance(hiring, dict) else "N/A",
                        raw_text=BeautifulSoup(item.get("description", ""), "html.parser").get_text(" ", strip=True),
                        salary=str(item.get("baseSalary")) if item.get("baseSalary") else None,
                        location=address.get("addressLocality") if isinstance(address, dict) else None,
                        posted_at=item.get("datePosted"),
                    ))
            except Exception:
                continue
        return jobs

    def _find_job_dicts(self, value) -> List[dict]:
        found = []
        if isinstance(value, dict):
            keys = set(value.keys())
            has_title = bool({"jobTitle", "title", "job_title"} & keys)
            has_company = bool({"companyName", "company", "company_name"} & keys)
            has_url = bool({"jobUrl", "url", "canonicalUrl", "slug"} & keys)
            if has_title and (has_company or has_url):
                found.append(value)
            for child in value.values():
                found.extend(self._find_job_dicts(child))
        elif isinstance(value, list):
            for child in value:
                found.extend(self._find_job_dicts(child))
        return found

    def _parse_html_cards(self, soup: BeautifulSoup) -> List[RawJob]:
        results: List[RawJob] = []
        cards = soup.select(".job-card, .job-item, .list-jobs li, [data-job-id], article")
        if not cards:
            cards = self._cards_from_job_links(soup)

        for card in cards:
            try:
                a = card.select_one(
                    "h2 a[href], h3 a[href], a[href*='/viec-lam/'], "
                    "a[href*='/jobs/'], a[href*='/job/']"
                )
                if not a:
                    continue
                href = a.get("href", "")
                title = self._clean_text(a.get("title") or a.get_text(" ", strip=True))
                company_el = card.select_one(".company, .company-name, .job-company, [class*='company']")
                company = self._clean_text(company_el.get_text(" ", strip=True)) if company_el else "N/A"
                raw_text = card.get_text(separator=" ", strip=True)
                job_url = self._normalize_url(href)
                if title and job_url:
                    results.append(RawJob(
                        source_platform="VietnamWorks",
                        source_url=job_url,
                        title=title,
                        company=company,
                        raw_text=raw_text,
                    ))
            except Exception:
                continue
        return results

    def _cards_from_job_links(self, soup: BeautifulSoup) -> List:
        cards = []
        seen = set()
        for link in soup.select("a[href]"):
            href = link.get("href", "")
            if not re.search(r"viec-lam|job", href, re.I):
                continue
            text = self._clean_text(link.get_text(" ", strip=True) or link.get("title", ""))
            if len(text) < 8:
                continue
            container = link
            for _ in range(4):
                if container.parent is None:
                    break
                container = container.parent
                if len(container.get_text(" ", strip=True)) > 80:
                    break
            key = id(container)
            if key not in seen:
                seen.add(key)
                cards.append(container)
        return cards

    def _pick(self, data: dict, *keys):
        for key in keys:
            if key in data and data[key] not in (None, ""):
                return data[key]
        return None

    def _normalize_url(self, url: str) -> str:
        if not url:
            return ""
        if re.match(r"^https?://", url):
            return url
        return urljoin(self.BASE_URL, url if url.startswith("/") else f"/{url}")

    def _clean_text(self, value: str) -> str:
        return re.sub(r"\s+", " ", value or "").strip()

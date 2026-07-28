"""
CareerViet crawler adapter.
Check robots.txt: https://careerviet.vn/robots.txt

Strategy:
  1. Try the official JSON API (internal-api endpoint).
  2. Fallback to HTML scraping on careerviet.vn search pages.
"""
import asyncio
import re
import unicodedata
from typing import List
from urllib.parse import quote, quote_plus, urljoin

import httpx
from bs4 import BeautifulSoup

from .base import BaseCrawler, RawJob
from config import get_settings

settings = get_settings()


class CareerVietCrawler(BaseCrawler):
    ENABLED = True
    PLATFORM = "careerviet"

    # Loaded from settings / env — override via CAREERVIET_* env vars
    @property
    def BASE_URL(self) -> str:
        return settings.careerviet_base_url

    # CareerViet exposes several internal API endpoints; we try multiple
    API_CANDIDATES = [
        "https://careerviet.vn/api/v1/jobs/search",
        "https://careerviet.vn/api/jobs",
        "https://internal-api.careerviet.vn/api/v1/js/jsk/jobs/public",
    ]

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
        "Referer": "https://careerviet.vn/",
    }

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        seen_urls: set = set()

        async with httpx.AsyncClient(
            headers=self.HEADERS, follow_redirects=True, timeout=20
        ) as client:
            # --- Try JSON API candidates first ---
            api_succeeded = False
            for api_url in self.API_CANDIDATES:
                if api_succeeded:
                    break
                for page in range(1, 4):
                    if len(jobs) >= self.max_jobs:
                        break
                    try:
                        new_jobs = await self._fetch_api_page(client, api_url, keyword, page)
                        added = self._append_unique(jobs, new_jobs, seen_urls)
                        if new_jobs:
                            api_succeeded = True
                        if added:
                            await asyncio.sleep(self.delay_seconds)
                        if not new_jobs:
                            break
                    except Exception as e:
                        print(f"[CareerViet] API {api_url} page {page} error: {e}")
                        break

            if api_succeeded and len(jobs) >= 3:
                return jobs[: self.max_jobs]

            # --- Fallback to HTML scraping ---
            print(f"[CareerViet] Falling back to HTML scraping for '{keyword}'")
            for url in self._search_urls(keyword):
                if len(jobs) >= self.max_jobs:
                    break
                try:
                    resp = await client.get(url, timeout=20)
                    resp.raise_for_status()
                    new_jobs = self._parse_listing(resp.text)
                    added = self._append_unique(jobs, new_jobs, seen_urls)
                    print(f"[CareerViet] HTML {url} → {added} new jobs")
                    if added:
                        await asyncio.sleep(self.delay_seconds)
                except Exception as e:
                    print(f"[CareerViet] Error fetching {url}: {e}")

        return jobs[: self.max_jobs]

    # ── Helpers ────────────────────────────────────────────────────────────

    def _append_unique(self, jobs: List[RawJob], new_jobs: List[RawJob], seen_urls: set) -> int:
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
        return added

    async def _fetch_api_page(
        self, client: httpx.AsyncClient, api_url: str, keyword: str, page: int
    ) -> List[RawJob]:
        """Try multiple query parameter schemas for the CareerViet API."""
        param_sets = [
            {"keyword": keyword, "page": page, "limit": self.max_jobs, "sort": "dv"},
            {"q": keyword, "page": page, "per_page": self.max_jobs},
            {"search": keyword, "page": page, "size": self.max_jobs},
        ]
        headers = {
            **self.HEADERS,
            "Accept": "application/json",
            "x-lang": "vi",
        }
        for params in param_sets:
            try:
                resp = await client.get(api_url, params=params, headers=headers, timeout=10)
                if resp.status_code in {400, 403, 404, 429, 503}:
                    continue
                resp.raise_for_status()
                content_type = resp.headers.get("content-type", "")
                if "json" not in content_type:
                    continue
                payload = resp.json()
                results = self._parse_api_response(payload)
                if results:
                    return results
            except Exception as e:
                print(f"[CareerViet] API param set failed: {e}")
                continue
        return []

    def _parse_api_response(self, payload: dict) -> List[RawJob]:
        # Handle multiple possible response shapes
        items = (
            payload.get("data")
            or payload.get("items")
            or payload.get("jobs")
            or payload.get("result")
            or []
        )
        if isinstance(items, dict):
            items = (
                items.get("jobs")
                or items.get("items")
                or items.get("data")
                or []
            )
        if not isinstance(items, list):
            return []

        results: List[RawJob] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            title = self._clean_text(
                item.get("job_title") or item.get("title") or item.get("name") or ""
            )
            company = self._clean_text(
                item.get("emp_name") or item.get("company_name") or item.get("company") or "N/A"
            )
            url = item.get("job_link") or item.get("url") or item.get("link") or ""
            salary = item.get("job_salary_string") or item.get("salary") or None
            locations = (
                item.get("location_name")
                or item.get("location_name_en")
                or item.get("locations")
                or item.get("location")
            )
            if isinstance(locations, list):
                location = ", ".join(str(loc) for loc in locations if loc)
            else:
                location = str(locations) if locations else None

            benefits = item.get("benefit_name_vn") or item.get("benefit_name_en") or []
            experience = item.get("job_experience")
            to_experience = item.get("job_to_experience")

            raw_text = " | ".join(
                part
                for part in [
                    title,
                    company,
                    str(salary or ""),
                    str(location or ""),
                    (
                        f"Kinh nghiệm: {experience}-{to_experience} năm"
                        if experience or to_experience
                        else ""
                    ),
                    (
                        "Phúc lợi: " + ", ".join(benefits[:6])
                        if isinstance(benefits, list) and benefits
                        else ""
                    ),
                ]
                if part
            )
            if title and url:
                results.append(
                    RawJob(
                        source_platform="CareerViet",
                        source_url=urljoin(self.BASE_URL, url),
                        title=title,
                        company=company,
                        raw_text=raw_text,
                        salary=str(salary) if salary else None,
                        location=location,
                        posted_at=item.get("job_active_date") or item.get("date_view"),
                        extra={"job_id": item.get("job_id"), "benefits": benefits},
                    )
                )
        return results

    def _search_urls(self, keyword: str) -> List[str]:
        """Generate multiple search URL candidates for HTML fallback."""
        slug = self._slugify(keyword)
        title_slug = "-".join(part.capitalize() for part in slug.split("-") if part)
        query = quote_plus(keyword)
        encoded = quote(keyword)
        urls = [
            f"{self.BASE_URL}/viec-lam/tim-kiem?keyword={query}",
            f"{self.BASE_URL}/viec-lam?keyword={encoded}",
            f"{self.BASE_URL}/viec-lam/{title_slug}-kc1-vi.html",
            f"{self.BASE_URL}/viec-lam/{slug}-k-vi.html",
            f"https://vieclamit.careerviet.vn/viec-lam/{slug}-k-vi.html",
        ]
        for page in range(2, 4):
            urls.append(f"{self.BASE_URL}/viec-lam/tim-kiem?keyword={query}&page={page}")
            urls.append(f"{self.BASE_URL}/viec-lam/{title_slug}-kc1-vi-trang-{page}.html")
            urls.append(f"{self.BASE_URL}/viec-lam/{slug}-k-vi-trang-{page}.html")
        return urls

    def _slugify(self, value: str) -> str:
        normalized = unicodedata.normalize("NFKD", value)
        ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
        slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
        return slug or quote(value.lower())

    def _parse_listing(self, html: str) -> List[RawJob]:
        soup = BeautifulSoup(html, "html.parser")
        results = []

        cards = soup.select(
            ".job-item, .job_item, .box-item, .jobs-side-list .job, "
            ".job-list-item, .job-list .item, [class*='job-list'] li, "
            "[class*='job-item'], [data-job-id]"
        )
        if not cards:
            cards = self._cards_from_job_links(soup)

        for card in cards:
            try:
                title_el = card.select_one(
                    "h2 a[href*='/viec-lam/'], h3 a[href*='/viec-lam/'], "
                    "h2 a[href*='/tim-viec-lam/'], h3 a[href*='/tim-viec-lam/'], "
                    ".title a[href*='/viec-lam/'], [class*='job-title'] a[href*='/viec-lam/'], "
                    "a[href*='/tim-viec-lam/'][title], a[href*='/viec-lam/'][title]"
                )
                company_el = card.select_one(".company, .company-name, [class*='company'] a")
                salary_el = card.select_one(".salary, [class*='salary']")
                location_el = card.select_one(".location, [class*='location']")
                url_el = title_el or card.select_one(
                    "a[href*='/viec-lam/'], a[href*='/tim-viec-lam/']"
                )

                title = (
                    self._clean_text(title_el.get("title") or title_el.get_text(" ", strip=True))
                    if title_el
                    else ""
                )
                company = (
                    self._clean_text(company_el.get_text(" ", strip=True))
                    if company_el
                    else self._infer_company(card, title_el)
                )
                salary = salary_el.get_text(strip=True) if salary_el else None
                location = location_el.get_text(strip=True) if location_el else None
                href = url_el["href"] if url_el and url_el.has_attr("href") else ""
                job_url = urljoin(self.BASE_URL, href)
                raw_text = card.get_text(separator=" ", strip=True)

                if (
                    title
                    and ("/viec-lam/" in job_url or "/tim-viec-lam/" in job_url)
                    and not self._is_filter_link(job_url, title)
                ):
                    results.append(
                        RawJob(
                            source_platform="CareerViet",
                            source_url=job_url,
                            title=title,
                            company=company,
                            raw_text=raw_text,
                            salary=salary,
                            location=location,
                        )
                    )
            except Exception:
                continue

        return results

    def _cards_from_job_links(self, soup: BeautifulSoup) -> List:
        cards = []
        seen = set()
        for link in soup.select("a[href*='/viec-lam/'], a[href*='/tim-viec-lam/']"):
            text = self._clean_text(link.get_text(" ", strip=True) or link.get("title", ""))
            href = link.get("href", "")
            if self._is_filter_link(href, text):
                continue
            if not text or text.lower() in {"ứng tuyển ngay", "viec lam", "việc làm"}:
                continue
            if not re.search(r"\.html($|\?)", href):
                continue
            container = link
            for _ in range(4):
                if container.parent is None:
                    break
                container = container.parent
                raw = container.get_text(" ", strip=True)
                if len(raw) > 80:
                    break
            key = id(container)
            if key not in seen:
                seen.add(key)
                cards.append(container)
        return cards

    def _infer_company(self, card, title_el) -> str:
        if title_el:
            for link in card.select("a[href]"):
                if link == title_el:
                    continue
                text = self._clean_text(link.get_text(" ", strip=True))
                if text and len(text) > 2 and "ứng tuyển" not in text.lower():
                    return text
        return "N/A"

    def _clean_text(self, value: str) -> str:
        return re.sub(r"\s+", " ", value or "").strip()

    def _is_filter_link(self, href: str, title: str = "") -> bool:
        if re.search(r"-k[stne]\d", href, re.I):
            return True
        lowered = self._clean_text(title).lower()
        return lowered.startswith("việc làm ") and any(
            marker in lowered
            for marker in [" từ ", "theo mức lương", "theo kinh nghiệm", "nhân viên chính thức"]
        )

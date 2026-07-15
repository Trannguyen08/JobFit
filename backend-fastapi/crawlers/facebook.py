"""
Facebook adapter — DISABLED.
Only public fanpages can be scraped; private groups are prohibited.
Pending ToS review and explicit approval from project owner.
Status: DISABLED
"""
from typing import List
from .base import BaseCrawler, RawJob


class FacebookCrawler(BaseCrawler):
    ENABLED = False
    PLATFORM = "facebook"

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        raise NotImplementedError("Facebook adapter is disabled. See crawlers/facebook.py.")

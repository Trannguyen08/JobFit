"""
Zalo adapter — DISABLED.
Pending confirmation of public channel access and ToS compliance.
Status: DISABLED
"""
from typing import List
from .base import BaseCrawler, RawJob


class ZaloCrawler(BaseCrawler):
    ENABLED = False
    PLATFORM = "zalo"

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        raise NotImplementedError("Zalo adapter is disabled. See crawlers/zalo.py.")

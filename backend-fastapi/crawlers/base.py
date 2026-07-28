"""
Crawler base interface.
Every adapter must implement BaseCrawler.fetch_jobs().
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import date


@dataclass
class RawJob:
    """Normalized raw job data returned by each crawler adapter."""
    source_platform: str
    source_url: str
    title: str
    company: str
    raw_text: str
    salary: Optional[str] = None
    location: Optional[str] = None
    posted_at: Optional[str] = None
    applicants_count: Optional[int] = None
    extra: dict = field(default_factory=dict)


class BaseCrawler(ABC):
    """Abstract base class for all crawler adapters."""

    # Set to False in disabled/placeholder adapters
    ENABLED: bool = True

    # Platform identifier (must match JobSource.adapter_type)
    PLATFORM: str = ""

    def __init__(self, delay_seconds: float = 2.0, max_jobs: int = 20):
        self.delay_seconds = delay_seconds
        self.max_jobs = max_jobs

    @abstractmethod
    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        """
        Fetch job postings matching keyword and level.

        Args:
            keyword: Job title / search term (e.g. "Software Engineer")
            level: One of intern|fresher|junior|middle|senior|tech_lead

        Returns:
            List of RawJob objects (up to max_jobs)
        """
        ...

    def _level_to_query(self, level: str) -> str:
        """Map internal level names to common search terms."""
        if not level or level == "all":
            return ""
        mapping = {
            "intern": "intern thực tập sinh",
            "fresher": "fresher junior mới ra trường",
            "junior": "junior 1-2 năm kinh nghiệm",
            "middle": "middle 2-4 năm kinh nghiệm",
            "senior": "senior 4+ năm kinh nghiệm",
            "tech_lead": "tech lead team lead",
        }
        return mapping.get(level, level)

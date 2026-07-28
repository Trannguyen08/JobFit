"""
Crawler registry — discovers and returns all enabled adapters.
Add new adapters here to register them in the pipeline.
"""
from config import get_settings
from .base import BaseCrawler
from .topcv import TopCVCrawler
from .itviec import ITviecCrawler
from .careerviet import CareerVietCrawler
from .vietnamworks import VietnamWorksCrawler
from .public_apis import ArbeitnowCrawler, JobicyCrawler, RemoteOKCrawler, RemotiveCrawler
from .linkedin import LinkedInCrawler
from .facebook import FacebookCrawler
from .zalo import ZaloCrawler
from .telegram import TelegramCrawler

settings = get_settings()

# All registered adapters
ALL_ADAPTERS: list[type[BaseCrawler]] = [
    TopCVCrawler,
    ITviecCrawler,
    CareerVietCrawler,
    VietnamWorksCrawler,
    RemotiveCrawler,
    JobicyCrawler,
    ArbeitnowCrawler,
    RemoteOKCrawler,
    LinkedInCrawler,
    FacebookCrawler,
    ZaloCrawler,
    TelegramCrawler,
]


def get_enabled_crawlers(enabled_adapter_types: list[str] | None = None) -> list[BaseCrawler]:
    """
    Return instances of all enabled crawlers.

    Args:
        enabled_adapter_types: If provided, only include adapters whose
                               PLATFORM is in this list (from DB job_sources).
    """
    crawlers = []
    for adapter_cls in ALL_ADAPTERS:
        if not adapter_cls.ENABLED:
            continue
        if enabled_adapter_types is not None:
            if adapter_cls.PLATFORM not in enabled_adapter_types:
                continue
        crawlers.append(
            adapter_cls(
                delay_seconds=settings.crawler_delay_seconds,
                max_jobs=settings.max_jobs_per_source,
            )
        )
    return crawlers

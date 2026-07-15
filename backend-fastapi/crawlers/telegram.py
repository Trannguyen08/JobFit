"""
Telegram adapter — DISABLED.
Requires TELEGRAM_BOT_TOKEN and bot must be added to public recruitment channels.
Implementation would use python-telegram-bot or Telethon.
Status: DISABLED — set ENABLED = True and provide TELEGRAM_BOT_TOKEN to activate.
"""
from typing import List
from .base import BaseCrawler, RawJob


class TelegramCrawler(BaseCrawler):
    ENABLED = False
    PLATFORM = "telegram"

    # List of public Telegram channels to monitor when enabled
    PUBLIC_CHANNELS = [
        # "https://t.me/tuyendungitviet",
        # "https://t.me/jobsforvietnam",
        # Add more channels here
    ]

    async def fetch_jobs(self, keyword: str, level: str) -> List[RawJob]:
        """
        To implement:
        1. Set TELEGRAM_BOT_TOKEN in .env
        2. pip install python-telegram-bot
        3. Use Bot.get_updates() or Telethon for channel message scraping
        4. Filter messages by keyword and level
        """
        raise NotImplementedError(
            "Telegram adapter is disabled. "
            "Set TELEGRAM_BOT_TOKEN and ENABLED=True to activate."
        )

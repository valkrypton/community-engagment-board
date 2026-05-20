import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.processor import ingest_file
from scrapers.constants import GITHUB_RAW_PATH, REDDIT_RAW_PATH
from scrapers.reddit import fetch_reddit
from scrapers.github import fetch_github

log = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(timezone="UTC")


async def _scrape_and_ingest_job() -> None:
    loop = asyncio.get_running_loop()
    try:

        reddit_result = await loop.run_in_executor(None, fetch_reddit)
        log.info("reddit scraped: %d new posts", reddit_result["total_new_posts"])
        stats = await loop.run_in_executor(None, ingest_file, REDDIT_RAW_PATH)
        log.info("reddit ingest: %s", stats)

        github_result = await loop.run_in_executor(None, fetch_github)
        log.info("github scraped: %d new posts", github_result["total_new_posts"])
        stats = await loop.run_in_executor(None, ingest_file, GITHUB_RAW_PATH)
        log.info("github ingest: %s", stats)
    except Exception:
        log.exception("scrape and ingest job failed")


scheduler.add_job(_scrape_and_ingest_job, CronTrigger(hour=0, minute=0))

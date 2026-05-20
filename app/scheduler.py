import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.processor import ingest_file
from scrapers.constants import REDDIT_RAW_DIR

log = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(timezone="UTC")


async def _reddit_scrape_job() -> None:
    loop = asyncio.get_running_loop()
    try:
        from scrapers.reddit import fetch_reddit

        result = await loop.run_in_executor(None, fetch_reddit)
        raw_path = REDDIT_RAW_DIR / f"{result['run_iso']}.json"
        stats = await loop.run_in_executor(None, ingest_file, raw_path)
        log.info(
            "reddit job done: %d new posts, ingest=%s", result["total_new_posts"], stats
        )
    except Exception:
        log.exception("reddit scrape job failed")


scheduler.add_job(_reddit_scrape_job, CronTrigger(hour=0, minute=0))

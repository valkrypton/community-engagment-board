"""
Entry point for scraping and ingesting community threads from all sources.

Seeds the database on first run, scrapes new posts, and ingests them.

Usage:
    python -m scrapers.run              # scrape + ingest all sources
    python -m scrapers.run reddit       # reddit only
    python -m scrapers.run github       # github only
"""

from __future__ import annotations

import logging
import sys

from app.db.models import PostSource
from app.db.seed_communities import seed
from app.db.session import init_db
from app.processor import ingest_file
from scrapers.constants import GITHUB_RAW_PATH, REDDIT_RAW_PATH

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s  %(message)s",
)
log = logging.getLogger("scrapers")


def main() -> int:
    all_sources = {s.value for s in PostSource}
    sources = {s.lower() for s in sys.argv[1:]} or all_sources

    invalid = sources - all_sources
    if invalid:
        log.error("unknown sources: %s (valid: %s)", invalid, all_sources)
        return 1

    init_db()
    seed()

    failed = False

    if PostSource.REDDIT.value in sources:
        try:
            from scrapers.reddit import fetch_reddit
            result = fetch_reddit()
            log.info("reddit scraped: %d new posts", result["total_new_posts"])
            stats = ingest_file(REDDIT_RAW_PATH)
            log.info("reddit ingest: %s", stats)
        except Exception:
            log.exception("reddit scrape/ingest failed")
            failed = True

    if PostSource.GITHUB.value in sources:
        try:
            from scrapers.github import fetch_github
            result = fetch_github()
            log.info("github scraped: %d new posts", result["total_new_posts"])
            stats = ingest_file(GITHUB_RAW_PATH)
            log.info("github ingest: %s", stats)
        except Exception:
            log.exception("github scrape/ingest failed")
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

"""
Entry point for scraping community threads from all sources.

Usage:
    python -m scrapers.run              # scrape all sources
    python -m scrapers.run reddit       # reddit only
    python -m scrapers.run github       # github only
"""

from __future__ import annotations

import logging
import sys

from app.db.models import PostSource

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

    failed = False

    if PostSource.REDDIT.value in sources:
        try:
            from scrapers.reddit import fetch_reddit
            result = fetch_reddit()
            log.info("reddit: %d new posts", result["total_new_posts"])
        except Exception:
            log.exception("reddit scraper failed")
            failed = True

    if PostSource.GITHUB.value in sources:
        try:
            from scrapers.github import fetch_github
            result = fetch_github()
            log.info("github: %d new posts", result["total_new_posts"])
        except Exception:
            log.exception("github scraper failed")
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

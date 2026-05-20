from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Shared
REQUEST_TIMEOUT = 20
MAX_RETRIES = 4
USER_AGENT = "community-engagement-board/0.1"

# Post-processor inputs (references to per-source raw paths below)
SCRAPER_OUTPUT_PATHS: list[Path] = []

# Reddit
REDDIT_RAW_DIR = ROOT / "data" / "raw" / "reddit"
REDDIT_RAW_PATH = REDDIT_RAW_DIR / "reddit.json"
SCRAPER_OUTPUT_PATHS.append(REDDIT_RAW_PATH)
REDDIT_SEEN_PATH = REDDIT_RAW_DIR / "seen.json"
REDDIT_USER_AGENTS = [
    f"{USER_AGENT} (contact: community-board-bot)",
    f"{USER_AGENT} (community-engagement-scraper)",
    f"{USER_AGENT} (open-source-tracker)",
    f"{USER_AGENT} (data-collection-bot)",
]
MAX_POST_AGE_DAYS = 7
LISTING_LIMIT = 100
SLEEP_BETWEEN_POSTS = 2.0
SLEEP_BETWEEN_SUBS = 3.0
TOP_COMMENTS_LIMIT = 10
MIN_COMMENTS_THRESHOLD = 5
ANSWER_MIN_SCORE = 2
ANSWER_MIN_LENGTH = 50

# GitHub
GITHUB_RAW_DIR = ROOT / "data" / "raw" / "github"
GITHUB_RAW_PATH = GITHUB_RAW_DIR / "github.json"
SCRAPER_OUTPUT_PATHS.append(GITHUB_RAW_PATH)
GITHUB_SEEN_PATH = GITHUB_RAW_DIR / "seen.json"
GITHUB_GQL_URL = "https://api.github.com/graphql"
GITHUB_HEADERS_BASE = {"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT}
GITHUB_DEFAULT_SETTINGS = {
    "discussions_per_repo": 100,
    "comments_per_discussion": 50,
    "replies_per_comment": 50,
    "order_by": "CREATED_AT",
    "max_post_age_days": 30,
    "skip_answered": True,
}

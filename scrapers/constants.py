from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Shared
REQUEST_TIMEOUT = 20
USER_AGENT = "community-engagement-board/0.1"

# Reddit
REDDIT_RAW_DIR = ROOT / "data" / "raw" / "reddit"
REDDIT_SEEN_PATH = REDDIT_RAW_DIR / "seen.json"
REDDIT_HEADERS = {"User-Agent": f"{USER_AGENT} (by /u/anonymous)"}
MAX_POST_AGE_DAYS = 7
LISTING_LIMIT = 100
SLEEP_BETWEEN_POSTS = 2.0
SLEEP_BETWEEN_SUBS = 3.0
TOP_COMMENTS_LIMIT = 10
MIN_COMMENTS_THRESHOLD = 2
ANSWER_MIN_SCORE = 2
ANSWER_MIN_LENGTH = 50

# GitHub
GITHUB_RAW_DIR = ROOT / "data" / "raw" / "github"
GITHUB_GQL_URL = "https://api.github.com/graphql"
GITHUB_HEADERS_BASE = {"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT}
GITHUB_DEFAULT_SETTINGS = {
    "discussions_per_repo": 25,
    "comments_per_discussion": 50,
    "replies_per_comment": 50,
    "order_by": "UPDATED_AT",
    "max_post_age_days": 30,
    "skip_answered": True,
}

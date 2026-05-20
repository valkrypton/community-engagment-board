"""
Reddit fetcher using public .json endpoints (no PRAW, no API key).

Fetches new posts from enabled subreddits, optionally fetching top comments
only for question-type posts to determine if they are already answered.

Output: a single JSON file per run under data/raw/reddit/<timestamp>.json
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Any

import requests

from scrapers.utils import load_communities, load_seen, prune_seen, save_seen, write_run_output
from app.db.models import PostSource
from scrapers.constants import (
    ANSWER_MIN_LENGTH,
    ANSWER_MIN_SCORE,
    LISTING_LIMIT,
    MAX_POST_AGE_DAYS,
    MAX_RETRIES,
    MIN_COMMENTS_THRESHOLD,
    REDDIT_USER_AGENTS,
    REDDIT_RAW_PATH as RAW_PATH,
    REDDIT_SEEN_PATH as SEEN_PATH,
    REQUEST_TIMEOUT,
    SLEEP_BETWEEN_POSTS,
    SLEEP_BETWEEN_SUBS,
    TOP_COMMENTS_LIMIT,
)

log = logging.getLogger(__name__)

_ua_index = 0


def _next_ua() -> dict[str, str]:
    global _ua_index
    _ua_index = (_ua_index + 1) % len(REDDIT_USER_AGENTS)
    ua = REDDIT_USER_AGENTS[_ua_index]
    log.info("rotating user-agent to: %s", ua)
    return {"User-Agent": ua}


def _current_headers() -> dict[str, str]:
    return {"User-Agent": REDDIT_USER_AGENTS[_ua_index]}


def get_json(url: str) -> Any:
    timeout = (REQUEST_TIMEOUT, REQUEST_TIMEOUT)
    headers = _current_headers()
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.get(url, headers=headers, timeout=timeout)
        except requests.exceptions.Timeout:
            log.warning("request timed out (attempt %d/%d)", attempt + 1, MAX_RETRIES)
            if attempt < MAX_RETRIES - 1:
                headers = _next_ua()
                time.sleep(60 * (attempt + 1))
                continue
            raise
        if resp.status_code != 429:
            break
        retry_after = int(resp.headers.get("Retry-After", 60))
        wait = max(retry_after, 60) * (attempt + 1)
        log.warning("rate limited (attempt %d), backing off %ds", attempt + 1, wait)
        headers = _next_ua()
        time.sleep(wait)
    resp.raise_for_status()
    return resp.json()


def flatten_comments(children: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for child in children:
        if child.get("kind") != "t1":
            continue
        d = child.get("data", {}) or {}
        replies_obj = d.get("replies")
        reply_children = (
            (replies_obj or {}).get("data", {}).get("children", [])
            if isinstance(replies_obj, dict)
            else []
        )
        out.append({
            "id": d.get("id"),
            "author": d.get("author"),
            "body": d.get("body"),
            "score": d.get("score"),
            "created_utc": d.get("created_utc"),
            "permalink": d.get("permalink"),
            "replies": flatten_comments(reply_children),
        })
    return out


def is_question(post_data: dict[str, Any]) -> bool:
    flair = (post_data.get("link_flair_text") or "").lower()
    title = (post_data.get("title") or "")
    return "question" in flair or "?" in title


def fetch_post_comments(permalink: str) -> list[dict[str, Any]]:
    url = f"https://www.reddit.com{permalink}.json?limit=500&depth=10"
    data = get_json(url)
    if not isinstance(data, list) or len(data) < 2:
        return []
    children = data[1].get("data", {}).get("children", []) or []
    all_comments = flatten_comments(children)
    all_comments.sort(key=lambda c: c.get("score") or 0, reverse=True)
    return all_comments[:TOP_COMMENTS_LIMIT]


def is_likely_answered(comments: list[dict[str, Any]]) -> bool:
    return any(
        (c.get("score") or 0) >= ANSWER_MIN_SCORE
        and len(c.get("body") or "") >= ANSWER_MIN_LENGTH
        for c in comments
    )


def post_to_record(post_data: dict[str, Any], comments: list[dict[str, Any]]) -> dict[str, Any]:
    edited = post_data.get("edited")
    updated_iso = (
        datetime.fromtimestamp(edited, timezone.utc).isoformat()
        if isinstance(edited, (int, float)) and edited
        else None
    )
    created_ts = post_data.get("created_utc", 0)
    question = is_question(post_data)
    return {
        "source": "reddit",
        "id": post_data.get("id"),
        "community": post_data.get("subreddit"),
        "title": post_data.get("title"),
        "author": post_data.get("author"),
        "category": post_data.get("link_flair_text"),
        "body": post_data.get("selftext"),
        "url": post_data.get("url"),
        "permalink": f"https://reddit.com{post_data.get('permalink', '')}",
        "score": post_data.get("score"),
        "upvote_ratio": post_data.get("upvote_ratio"),
        "num_comments": post_data.get("num_comments"),
        "created_iso": datetime.fromtimestamp(created_ts, timezone.utc).isoformat(),
        "updated_iso": updated_iso,
        "is_question": question,
        "is_likely_answered": is_likely_answered(comments) if question else None,
        "comments": comments if question else [],
        "comment_count_fetched": len(comments) if question else 0,
    }


def fetch_subreddit_posts(sub: str, seen: dict[str, str], cutoff_ts: float) -> list[dict[str, Any]]:
    listing_url = f"https://www.reddit.com/r/{sub}/new/.json?limit={LISTING_LIMIT}"
    log.info("r/%s: fetching listing", sub)
    listing = get_json(listing_url)
    posts = listing.get("data", {}).get("children", []) or []

    now_iso = datetime.now(timezone.utc).isoformat()
    fresh: list[dict[str, Any]] = []
    skipped_old = skipped_seen = 0

    for post in posts:
        d = post.get("data", {}) or {}
        pid = d.get("id")
        created_ts = d.get("created_utc", 0)

        if not pid:
            continue
        if created_ts < cutoff_ts:
            skipped_old += 1
            continue
        if pid in seen:
            skipped_seen += 1
            continue

        num_comments = d.get("num_comments") or 0
        question = is_question(d)

        comments: list[dict[str, Any]] = []
        if question and num_comments >= MIN_COMMENTS_THRESHOLD:
            try:
                log.info("r/%s: fetching comments for %s", sub, pid)
                comments = fetch_post_comments(d.get("permalink", ""))
                log.info("r/%s: got %d comments for %s", sub, len(comments), pid)
            except Exception as e:
                log.warning("r/%s: comments fetch failed for %s: %s", sub, pid, e)

        fresh.append(post_to_record(d, comments))
        seen[pid] = now_iso
        time.sleep(SLEEP_BETWEEN_POSTS)

    log.info("r/%s: %d new, %d seen, %d too old", sub, len(fresh), skipped_seen, skipped_old)
    return fresh


def fetch_reddit() -> dict[str, Any]:
    seen = load_seen(SEEN_PATH)
    cutoff_ts = (datetime.now(timezone.utc) - timedelta(days=MAX_POST_AGE_DAYS)).timestamp()

    subreddits = load_communities(PostSource.REDDIT)
    if not subreddits:
        log.warning("no enabled Reddit communities in DB")
        return {"total_new_posts": 0, "posts": []}

    all_posts: list[dict[str, Any]] = []
    per_sub_counts: dict[str, int] = {}

    for i, sub in enumerate(subreddits):
        try:
            new_posts = fetch_subreddit_posts(sub, seen, cutoff_ts)
        except Exception as e:
            log.error("r/%s: listing failed: %s", sub, e)
            new_posts = []

        all_posts.extend(new_posts)
        per_sub_counts[sub] = len(new_posts)

        if i < len(subreddits) - 1:
            time.sleep(SLEEP_BETWEEN_SUBS)

    output = {
        "source": "reddit",
        "communities": subreddits,
        "max_post_age_days": MAX_POST_AGE_DAYS,
        "new_posts_per_community": per_sub_counts,
        "total_new_posts": len(all_posts),
        "seen_count_after": len(seen),
        "posts": all_posts,
    }

    out_path = write_run_output(output, RAW_PATH)
    output["output_path"] = str(out_path)
    seen = prune_seen(seen, MAX_POST_AGE_DAYS)
    save_seen(seen, SEEN_PATH)
    log.info("reddit done: %d new posts across %d subs → %s", len(all_posts), len(subreddits), out_path)
    return output

"""
GitHub Discussions fetcher via GraphQL API.

Requires GITHUB_TOKEN env var.
Output: a single JSON file per run under data/raw/github/<timestamp>.json
"""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timedelta, timezone
from typing import Any

import requests

from app.db.models import PostSource
from scrapers.constants import (
    GITHUB_DEFAULT_SETTINGS as DEFAULT_SETTINGS,
    GITHUB_GQL_URL as GITHUB_GQL,
    GITHUB_HEADERS_BASE,
    GITHUB_RAW_PATH as RAW_PATH,
    GITHUB_SEEN_PATH as SEEN_PATH,
    MAX_RETRIES,
    REQUEST_TIMEOUT,
)
from scrapers.utils import load_communities, load_seen, prune_seen, save_seen, write_run_output

log = logging.getLogger(__name__)

DISCUSSIONS_QUERY = """
query($owner:String!, $name:String!, $first:Int!, $commentsFirst:Int!, $repliesFirst:Int!, $orderBy:DiscussionOrderField!) {
  repository(owner:$owner, name:$name) {
    discussions(first:$first, orderBy:{field:$orderBy, direction:DESC}) {
      nodes {
        id
        number
        title
        bodyText
        url
        createdAt
        updatedAt
        upvoteCount
        locked
        answerChosenAt
        author { login }
        category { name emoji }
        labels(first:10) { nodes { name } }
        comments(first:$commentsFirst) {
          totalCount
          nodes {
            id
            bodyText
            url
            createdAt
            upvoteCount
            isAnswer
            author { login }
            replies(first:$repliesFirst) {
              totalCount
              nodes {
                id
                bodyText
                url
                createdAt
                upvoteCount
                author { login }
              }
            }
          }
        }
      }
    }
  }
}
"""


def _gh_headers(token: str) -> dict[str, str]:
    return {**GITHUB_HEADERS_BASE, "Authorization": f"Bearer {token}"}


def gh_graphql(query: str, variables: dict[str, Any], token: str) -> dict[str, Any]:
    for attempt in range(MAX_RETRIES):
        r = requests.post(
            GITHUB_GQL,
            json={"query": query, "variables": variables},
            headers=_gh_headers(token),
            timeout=REQUEST_TIMEOUT,
        )
        if r.status_code == 200:
            data = r.json()
            if "errors" in data:
                raise RuntimeError(f"GraphQL errors: {data['errors']}")
            return data["data"]
        if r.status_code in (502, 503, 504):
            wait = 2 ** attempt
            log.warning("github: %d, retrying in %ds", r.status_code, wait)
            time.sleep(wait)
            continue
        if r.status_code == 403 and "rate limit" in r.text.lower():
            reset = int(r.headers.get("X-RateLimit-Reset", "0"))
            wait = max(reset - int(time.time()), 30)
            log.warning("github: rate limited, sleeping %ds", wait)
            time.sleep(wait)
            continue
        raise RuntimeError(f"github HTTP {r.status_code}: {r.text[:300]}")
    raise RuntimeError("github: exhausted retries")



def gh_reply_to_dict(reply: dict[str, Any], depth: int = 1) -> dict[str, Any]:
    return {
        "id": reply["id"],
        "author": (reply.get("author") or {}).get("login") or "[ghost]",
        "body": reply.get("bodyText", ""),
        "score": reply.get("upvoteCount", 0),
        "created_iso": reply["createdAt"],
        "url": reply["url"],
        "depth": depth,
        "replies": [],
    }


def gh_comment_to_dict(comment: dict[str, Any]) -> dict[str, Any]:
    replies_obj = comment.get("replies") or {}
    reply_nodes = [r for r in (replies_obj.get("nodes") or []) if r]
    replies = [gh_reply_to_dict(r) for r in reply_nodes]
    return {
        "id": comment["id"],
        "author": (comment.get("author") or {}).get("login") or "[ghost]",
        "body": comment.get("bodyText", ""),
        "score": comment.get("upvoteCount", 0),
        "created_iso": comment["createdAt"],
        "url": comment["url"],
        "depth": 0,
        "is_answer": comment.get("isAnswer", False),
        "replies": replies,
    }


QA_CATEGORIES = {"q&a", "help"}


def is_qa_discussion(d: dict[str, Any]) -> bool:
    category = ((d.get("category") or {}).get("name") or "").lower()
    return category in QA_CATEGORIES


def gh_discussion_to_dict(d: dict[str, Any], repo: str) -> dict[str, Any]:
    comments_obj = d.get("comments") or {}
    labels_obj = d.get("labels") or {}
    qa = is_qa_discussion(d)

    if qa:
        comment_nodes = [c for c in (comments_obj.get("nodes") or []) if c]
        comments = [gh_comment_to_dict(c) for c in comment_nodes]
    else:
        comments = []

    return {
        "source": "github",
        "id": f"github:{repo}#{d['number']}",
        "community": repo,
        "title": d["title"],
        "author": (d.get("author") or {}).get("login") or "[ghost]",
        "category": (d.get("category") or {}).get("name"),
        "body": d.get("bodyText", ""),
        "url": d["url"],
        "permalink": d["url"],
        "score": d.get("upvoteCount", 0),
        "num_comments": comments_obj.get("totalCount", 0),
        "created_iso": d["createdAt"],
        "updated_iso": d.get("updatedAt"),
        "number": d["number"],
        "labels": [l["name"] for l in (labels_obj.get("nodes") or [])],
        "is_question": qa,
        "is_likely_answered": bool(d.get("answerChosenAt")) if qa else None,
        "locked": d.get("locked", False),
        "comments": comments,
        "comment_count_fetched": len(comments),
    }


def fetch_github(settings: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = {**DEFAULT_SETTINGS, **(settings or {})}

    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        log.warning("GITHUB_TOKEN not set, skipping GitHub fetch")
        return {"total_new_posts": 0, "posts": []}

    repos = load_communities(PostSource.GITHUB)
    if not repos:
        log.warning("no enabled GitHub communities in DB")
        return {"total_new_posts": 0, "posts": []}

    cutoff = datetime.now(tz=timezone.utc) - timedelta(days=cfg["max_post_age_days"])
    seen = load_seen(SEEN_PATH)
    now_iso = datetime.now(timezone.utc).isoformat()

    all_posts: list[dict[str, Any]] = []
    per_repo_counts: dict[str, int] = {}

    for repo in repos:
        try:
            owner, name = repo.split("/", 1)
        except ValueError:
            log.warning("github: bad repo spec %r, expected owner/name", repo)
            continue

        log.info("github: %s — fetching discussions", repo)

        try:
            data = gh_graphql(
                DISCUSSIONS_QUERY,
                {
                    "owner": owner,
                    "name": name,
                    "first": cfg["discussions_per_repo"],
                    "commentsFirst": cfg["comments_per_discussion"],
                    "repliesFirst": cfg["replies_per_comment"],
                    "orderBy": cfg["order_by"],
                },
                token,
            )
        except Exception as e:
            log.error("github: %s failed: %s", repo, e)
            per_repo_counts[repo] = 0
            continue

        repo_obj = data.get("repository")
        if not repo_obj:
            log.warning("github: %s returned no repository (private or missing?)", repo)
            per_repo_counts[repo] = 0
            continue

        nodes = [n for n in ((repo_obj.get("discussions") or {}).get("nodes") or []) if n]

        kept = skipped_seen = 0
        for d in nodes:
            try:
                disc_id = f"github:{repo}#{d['number']}"
                if disc_id in seen:
                    skipped_seen += 1
                    continue
                created = datetime.fromisoformat(d["createdAt"].replace("Z", "+00:00"))
                if created < cutoff:
                    continue
                if cfg["skip_answered"] and is_qa_discussion(d) and d.get("answerChosenAt"):
                    continue
                all_posts.append(gh_discussion_to_dict(d, repo))
                seen[disc_id] = now_iso
                kept += 1
            except Exception as e:
                log.warning("github: failed to parse discussion in %s: %s", repo, e)

        per_repo_counts[repo] = kept
        log.info("github: %s — kept %d, %d seen", repo, kept, skipped_seen)

    output = {
        "source": "github",
        "communities": repos,
        "max_post_age_days": cfg["max_post_age_days"],
        "new_posts_per_community": per_repo_counts,
        "total_new_posts": len(all_posts),
        "seen_count_after": len(seen),
        "posts": all_posts,
    }

    out_path = write_run_output(output, RAW_PATH)
    output["output_path"] = str(out_path)
    seen = prune_seen(seen, cfg["max_post_age_days"])
    save_seen(seen, SEEN_PATH)
    log.info("github done: %d posts across %d repos → %s", len(all_posts), len(repos), out_path)
    return output

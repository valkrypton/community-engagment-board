"""Transform raw scrape JSON files (Reddit + GitHub) into Post DB rows."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.dialects.sqlite import insert

from app.db.models import Community, Post, PostSource, PostStatus, PostType
from app.db.session import SessionLocal

log = logging.getLogger(__name__)

BODY_PREVIEW_MAX = 500


def _community_map(session) -> dict[tuple[str, str], int]:
    """Returns {(source_value, community_name): community_id} for all enabled communities."""
    rows = (
        session.query(Community.source, Community.name, Community.id)
        .filter(Community.enabled.is_(True))
        .all()
    )
    return {(source.value, name): cid for source, name, cid in rows}


def _parse_dt(iso: str | None) -> datetime | None:
    if not iso:
        return None
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _post_type(raw: dict[str, Any]) -> PostType:
    return PostType.DISCUSSION if raw.get("is_question") else PostType.POST


def _external_id(raw: dict[str, Any]) -> str:
    post_id = raw["id"]
    # GitHub scraper already prefixes: "github:owner/repo#N"
    # Reddit scraper returns bare ID: "1abc23"
    if raw.get("source") == "github" or str(post_id).startswith("github:"):
        return post_id
    return f"reddit:{post_id}"


def _to_post_values(raw: dict[str, Any], community_id: int) -> dict[str, Any]:
    score = raw.get("score") or 0
    body = raw.get("body") or ""
    return {
        "external_id": _external_id(raw),
        "community_id": community_id,
        "type": _post_type(raw),
        "title": raw["title"],
        "body_preview": body[:BODY_PREVIEW_MAX] or None,
        "url": raw.get("permalink") or raw.get("url") or "",
        "author": raw.get("author"),
        "created_at": _parse_dt(raw.get("created_iso")) or datetime.now(timezone.utc),
        "fetched_at": datetime.now(timezone.utc),
        "upvotes": max(score, 0),
        "comment_count": raw.get("num_comments") or 0,
        "is_deleted": False,
        "status": PostStatus.OPEN,
        "claimed_by": None,
        "dev_comments_added": 0,
    }


def ingest_file(path: Path) -> dict[str, int]:
    """
    Read a scrape output JSON file and upsert posts into the DB.
    Handles both Reddit and GitHub output formats.
    Returns {"inserted": N, "updated": N, "skipped": N}.
    """
    data = json.loads(path.read_text())
    raw_posts = data.get("posts", [])
    source_value = data.get("source")  # "reddit" or "github"

    skipped = 0
    batch: list[dict] = []

    with SessionLocal() as session:
        community_ids = _community_map(session)

        for raw in raw_posts:
            community_name = raw.get("community")
            key = (source_value, community_name)
            community_id = community_ids.get(key)
            if community_id is None:
                log.debug("skip post %s: %r not in communities", raw.get("id"), key)
                skipped += 1
                continue
            batch.append(_to_post_values(raw, community_id))

        inserted = updated = 0
        if batch:
            batch_ids = [v["external_id"] for v in batch]
            existing_ids = {
                row[0]
                for row in session.query(Post.external_id)
                .filter(Post.external_id.in_(batch_ids))
                .all()
            }
            inserted = len(batch) - len(existing_ids)
            updated = len(existing_ids)

            session.execute(
                insert(Post)
                .values(batch)
                .on_conflict_do_update(
                    index_elements=["external_id"],
                    set_={
                        "upvotes": insert(Post).excluded.upvotes,
                        "comment_count": insert(Post).excluded.comment_count,
                        "fetched_at": insert(Post).excluded.fetched_at,
                    },
                )
            )
            session.commit()

    log.info("ingest %s: %d inserted, %d updated, %d skipped", path.name, inserted, updated, skipped)
    return {"inserted": inserted, "updated": updated, "skipped": skipped}

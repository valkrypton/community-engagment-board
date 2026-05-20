"""Transform a raw reddit scrape JSON file into Post DB rows."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.dialects.sqlite import insert

from app.db.models import Community, Post, PostSource, PostStatus, PostType
from app.db.session import SessionLocal, init_db
from scrapers.constants import REDDIT_RAW_DIR

log = logging.getLogger(__name__)

BODY_PREVIEW_MAX = 500


def _community_map(session) -> dict[str, int]:
    rows = (
        session.query(Community.name, Community.id)
        .filter(Community.source == PostSource.REDDIT, Community.enabled.is_(True))
        .all()
    )
    return {name: cid for name, cid in rows}


def _parse_dt(iso: str | None) -> datetime | None:
    if not iso:
        return None
    dt = datetime.fromisoformat(iso)
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _post_type(raw: dict[str, Any]) -> PostType:
    return PostType.DISCUSSION if raw.get("is_question") else PostType.POST


def _to_post_values(raw: dict[str, Any], community_id: int) -> dict[str, Any]:
    score = raw.get("score") or 0
    selftext = raw.get("selftext") or ""
    return {
        "external_id": f"reddit:{raw['id']}",
        "community_id": community_id,
        "type": _post_type(raw),
        "title": raw["title"],
        "body_preview": selftext[:BODY_PREVIEW_MAX] or None,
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
    Read a reddit raw JSON file and upsert posts into the DB.
    Returns {"inserted": N, "updated": N, "skipped": N}.
    """
    init_db()
    data = json.loads(path.read_text())
    posts = data.get("posts", [])

    inserted = updated = skipped = 0

    with SessionLocal() as session:
        community_ids = _community_map(session)

        for raw in posts:
            sub = raw.get("subreddit")
            community_id = community_ids.get(sub)
            if community_id is None:
                log.debug(
                    "skip post %s: subreddit %r not in communities", raw.get("id"), sub
                )
                skipped += 1
                continue

            values = _to_post_values(raw, community_id)
            external_id = values["external_id"]

            existing = session.query(Post).filter_by(external_id=external_id).first()

            stmt = (
                insert(Post)
                .values(**values)
                .on_conflict_do_update(
                    index_elements=["external_id"],
                    set_={
                        "upvotes": values["upvotes"],
                        "comment_count": values["comment_count"],
                        "fetched_at": values["fetched_at"],
                    },
                )
            )
            session.execute(stmt)

            if existing:
                updated += 1
            else:
                inserted += 1

        session.commit()

    log.info(
        "ingest %s: %d inserted, %d updated, %d skipped",
        path.name,
        inserted,
        updated,
        skipped,
    )
    return {"inserted": inserted, "updated": updated, "skipped": skipped}


def ingest_latest() -> dict[str, int] | None:
    """Ingest the newest file in the reddit raw dir, if any."""
    from scrapers.constants import REDDIT_RAW_DIR

    files = sorted(REDDIT_RAW_DIR.glob("*.json"))
    if not files:
        log.warning("no reddit raw files found")
        return None
    return ingest_file(files[-1])


def ingest_existing() -> None:
    for path in sorted(REDDIT_RAW_DIR.glob("*.json")):
        if path.name == "seen.json":
            continue
        try:
            stats = ingest_file(path)
            log.info("startup ingest %s: %s", path.name, stats)
        except Exception:
            log.exception("startup ingest failed for %s", path.name)

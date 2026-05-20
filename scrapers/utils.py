from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.db.models import Community, PostSource
from app.db.session import SessionLocal, init_db


def load_communities(source: PostSource) -> list[str]:
    init_db()
    with SessionLocal() as session:
        rows = (
            session.query(Community.name)
            .filter(Community.source == source, Community.enabled.is_(True))
            .order_by(Community.name)
            .all()
        )
        return [r[0] for r in rows]


def load_seen(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return {}


def prune_seen(seen: dict[str, str], max_age_days: int) -> dict[str, str]:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=max_age_days)).isoformat()
    return {pid: ts for pid, ts in seen.items() if ts >= cutoff}


def save_seen(seen: dict[str, str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(seen, indent=2, ensure_ascii=False))


def write_run_output(data: dict[str, Any], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data["run_iso"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    return out_path

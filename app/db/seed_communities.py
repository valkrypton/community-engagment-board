"""
Idempotent seed for the `communities` table. Inserts the configured Reddit
subreddits and GitHub repos with their service-line mapping.
Safe to re-run — existing rows are left untouched.
"""

from __future__ import annotations

import sys

from app.db.models import Community, PostSource, ServiceLine
from app.db.session import SessionLocal, init_db

SEEDS: list[tuple[PostSource, str, ServiceLine]] = [
    # Reddit
    (PostSource.REDDIT, "dataengineering",     ServiceLine.DATA_ENGINEERING),
    (PostSource.REDDIT, "mlops",               ServiceLine.AI_INNOVATION),
    (PostSource.REDDIT, "PowerBI",             ServiceLine.DATA_INTELLIGENCE),
    (PostSource.REDDIT, "apachespark",         ServiceLine.DATA_ENGINEERING),
    (PostSource.REDDIT, "databricks",          ServiceLine.DATA_ENGINEERING),
    (PostSource.REDDIT, "apache_airflow",      ServiceLine.DATA_ENGINEERING),
    (PostSource.REDDIT, "softwaredevelopment", ServiceLine.OPEN_SOURCE),
    (PostSource.REDDIT, "LocalLLaMA",          ServiceLine.AI_INNOVATION),
    # GitHub
    (PostSource.GITHUB, "dbt-labs/dbt-core",     ServiceLine.DATA_ENGINEERING),
    (PostSource.GITHUB, "apache/superset",       ServiceLine.DATA_INTELLIGENCE),
    (PostSource.GITHUB, "duckdb/duckdb",         ServiceLine.DATA_ENGINEERING),
    (PostSource.GITHUB, "dagster-io/dagster",    ServiceLine.DATA_ENGINEERING),
    (PostSource.GITHUB, "mlflow/mlflow",         ServiceLine.AI_INNOVATION),
    (PostSource.GITHUB, "apache/hudi",           ServiceLine.DATA_ENGINEERING),
]


def seed() -> int:
    init_db()
    with SessionLocal() as session:
        added = skipped = 0
        for source, name, service_line in SEEDS:
            exists = (
                session.query(Community)
                .filter_by(source=source, name=name)
                .first()
            )
            if exists:
                skipped += 1
                continue
            session.add(Community(
                source=source,
                name=name,
                service_line=service_line,
                enabled=True,
            ))
            added += 1
        session.commit()
        print(f"communities: +{added} added, {skipped} already present")
        return 0


if __name__ == "__main__":
    sys.exit(seed())

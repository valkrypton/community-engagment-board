from sqlalchemy.orm import Session

from app.db.models import ServiceLine

DEFAULT_SERVICE_LINES = [
    {
        "name": "Data Engineering",
        "slug": "data_engineering",
        "description": (
            "Covers data pipelines, workflow orchestration (Airflow, Prefect, Dagster), "
            "storage formats (Parquet, Delta, Iceberg), and query engines (Spark, Trino, DuckDB)."
        ),
    },
    {
        "name": "Data Intelligence",
        "slug": "data_intelligence",
        "description": (
            "Covers business intelligence tooling, dashboards, and analytics platforms "
            "such as Power BI, Tableau, Looker, Metabase, and Apache Superset."
        ),
    },
    {
        "name": "Data Governance",
        "slug": "data_governance",
        "description": (
            "Covers data quality frameworks (Great Expectations, Soda), data cataloguing "
            "(OpenMetadata, DataHub), lineage tracking, and compliance tooling."
        ),
    },
    {
        "name": "Open Source",
        "slug": "open_source",
        "description": (
            "Covers specific open source tools and platforms relevant to Arbisoft's work. "
            "Not generic open source communities — must be tool or platform specific."
        ),
    },
    {
        "name": "AI & Innovation",
        "slug": "ai_innovation",
        "description": (
            "Covers LLM tooling (LangChain, LiteLLM, LlamaIndex), ML experiment tracking "
            "(MLflow, Weights & Biases), model evaluation, and AI application frameworks."
        ),
    },
]


def seed_service_lines(db: Session) -> None:
    for data in DEFAULT_SERVICE_LINES:
        exists = db.query(ServiceLine).filter_by(slug=data["slug"]).first()
        if not exists:
            db.add(ServiceLine(**data))
    db.commit()

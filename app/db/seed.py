from datetime import datetime

from app.db.models import Community, Post, PostSource, PostStatus, PostType, ServiceLine
from app.db.session import SessionLocal, init_db


def seed_db() -> None:
    db = SessionLocal()
    try:
        if db.query(Community).count() > 0:
            return

        communities = [
            Community(source=PostSource.REDDIT, name="dataengineering", service_line=ServiceLine.DATA_ENGINEERING),
            Community(source=PostSource.REDDIT, name="PowerBI",         service_line=ServiceLine.DATA_INTELLIGENCE),
            Community(source=PostSource.REDDIT, name="LocalLLaMA",      service_line=ServiceLine.AI_INNOVATION),
            Community(source=PostSource.GITHUB, name="apache/airflow",  service_line=ServiceLine.DATA_ENGINEERING),
            Community(source=PostSource.GITHUB, name="mlflow/mlflow",   service_line=ServiceLine.AI_INNOVATION),
        ]
        db.add_all(communities)
        db.flush()

        cm = {c.name: c for c in communities}

        posts = [
            # --- r/dataengineering ---
            Post(
                external_id="reddit:abc001",
                community_id=cm["dataengineering"].id,
                type=PostType.POST,
                title="dbt incremental models failing silently on BigQuery — no error, wrong row count",
                body_preview="Running dbt 1.7 incremental models on BigQuery. The job completes successfully but the row count in the target table is consistently lower than expected. No errors in the logs. Unique key is set correctly. Anyone seen this?",
                url="https://reddit.com/r/dataengineering/comments/abc001",
                author="pipeline_pete",
                created_at=datetime(2026, 5, 17, 10, 0),
                upvotes=214,
                comment_count=18,
                status=PostStatus.OPEN,
            ),
            Post(
                external_id="reddit:abc002",
                community_id=cm["dataengineering"].id,
                type=PostType.POST,
                title="Airflow 2.9 dynamic task mapping — how to pass XCom values between mapped tasks?",
                body_preview="Using dynamic task mapping in Airflow 2.9. Each mapped task produces an XCom value. I need to aggregate those values in a downstream task. expand() works fine but I can't figure out how to collect all XCom outputs in one place.",
                url="https://reddit.com/r/dataengineering/comments/abc002",
                author="dag_wizard",
                created_at=datetime(2026, 5, 16, 14, 30),
                upvotes=97,
                comment_count=11,
                status=PostStatus.CLAIMED,
                claimed_by="ali.tariq",
            ),
            Post(
                external_id="reddit:abc003",
                community_id=cm["dataengineering"].id,
                type=PostType.POST,
                title="Delta Lake vs Iceberg for an on-prem Spark setup — 2026 state of things?",
                body_preview="We're building a lakehouse on bare metal Spark (no cloud). Trying to decide between Delta Lake and Apache Iceberg. The blog posts are mostly from 2023. What's the actual production experience like in 2026?",
                url="https://reddit.com/r/dataengineering/comments/abc003",
                author="lakehouse_larry",
                created_at=datetime(2026, 5, 15, 9, 0),
                upvotes=312,
                comment_count=44,
                status=PostStatus.CONTRIBUTED,
                claimed_by="sara.k",
                dev_comments_added=2,
            ),
            # --- r/PowerBI ---
            Post(
                external_id="reddit:abc004",
                community_id=cm["PowerBI"].id,
                type=PostType.POST,
                title="Composite model with DirectQuery — measures returning blank when sliced by date",
                body_preview="Built a composite model mixing import and DirectQuery tables. Measures work fine in import mode but return BLANK when I slice by a date from the DirectQuery side. Relationships look correct. Is this a known limitation?",
                url="https://reddit.com/r/PowerBI/comments/abc004",
                author="measure_master",
                created_at=datetime(2026, 5, 17, 8, 15),
                upvotes=76,
                comment_count=9,
                status=PostStatus.OPEN,
            ),
            Post(
                external_id="reddit:abc005",
                community_id=cm["PowerBI"].id,
                type=PostType.POST,
                title="Row-level security with dynamic rules — performance tanking on large datasets",
                body_preview="Implemented dynamic RLS using USERNAME() function against a user mapping table with 50k rows. Reports that used to load in 2s now take 25s. The RLS filter seems to be running per-row instead of being pushed down. Any way to optimize this?",
                url="https://reddit.com/r/PowerBI/comments/abc005",
                author="rls_ranger",
                created_at=datetime(2026, 5, 15, 16, 45),
                upvotes=143,
                comment_count=21,
                status=PostStatus.OPEN,
            ),
            # --- r/LocalLLaMA ---
            Post(
                external_id="reddit:abc006",
                community_id=cm["LocalLLaMA"].id,
                type=PostType.POST,
                title="LiteLLM router — how to set per-model fallback chains with retry logic?",
                body_preview="Using LiteLLM router in production with 3 providers (OpenAI, Anthropic, local Ollama). Want fallback: if OpenAI 429s, try Anthropic, then fall back to local. The docs show basic fallback but not chained fallback with retries. Anyone done this?",
                url="https://reddit.com/r/LocalLLaMA/comments/abc006",
                author="llm_plumber",
                created_at=datetime(2026, 5, 17, 11, 0),
                upvotes=89,
                comment_count=14,
                status=PostStatus.OPEN,
            ),
            Post(
                external_id="reddit:abc007",
                community_id=cm["LocalLLaMA"].id,
                type=PostType.POST,
                title="MLflow experiment tracking with LangChain callbacks — traces not showing up",
                body_preview="Trying to log LangChain chain traces to MLflow using the MlflowCallbackHandler. Runs get created but the trace data is empty. Using LangChain 0.2 and MLflow 2.13. Anyone got this working?",
                url="https://reddit.com/r/LocalLLaMA/comments/abc007",
                author="trace_chaser",
                created_at=datetime(2026, 5, 16, 7, 30),
                upvotes=54,
                comment_count=7,
                status=PostStatus.OPEN,
            ),
            # --- apache/airflow ---
            Post(
                external_id="github:airflow:45231",
                community_id=cm["apache/airflow"].id,
                type=PostType.ISSUE,
                title="TaskFlow API: decorated tasks don't respect `retries` param set in default_args",
                body_preview="When using the @task decorator with TaskFlow API, the retries parameter set in default_args is ignored. The task fails immediately without retrying. Explicitly setting retries=3 on the decorator itself works, but default_args should apply.",
                url="https://github.com/apache/airflow/issues/45231",
                author="airflow_contrib",
                created_at=datetime(2026, 5, 16, 12, 0),
                upvotes=28,
                comment_count=6,
                status=PostStatus.OPEN,
            ),
            Post(
                external_id="github:airflow:45198",
                community_id=cm["apache/airflow"].id,
                type=PostType.ISSUE,
                title="KubernetesPodOperator: pod logs not streamed when `get_logs=True` on Airflow 2.9.1",
                body_preview="After upgrading from 2.8.4 to 2.9.1, KubernetesPodOperator with get_logs=True no longer streams pod logs to the task log. The pod runs successfully but logs are empty. Reverting to 2.8.4 restores log streaming.",
                url="https://github.com/apache/airflow/issues/45198",
                author="k8s_dag_runner",
                created_at=datetime(2026, 5, 14, 9, 30),
                upvotes=41,
                comment_count=12,
                status=PostStatus.OPEN,
            ),
            # --- mlflow/mlflow ---
            Post(
                external_id="github:mlflow:11042",
                community_id=cm["mlflow/mlflow"].id,
                type=PostType.ISSUE,
                title="Autologging with HuggingFace Trainer silently drops metrics after epoch 1",
                body_preview="Using mlflow.transformers.autolog() with HuggingFace Trainer. Epoch 1 metrics (loss, eval_loss) are logged correctly. From epoch 2 onwards, no metrics are logged. No errors raised. Confirmed with MLflow 2.13 and transformers 4.40.",
                url="https://github.com/mlflow/mlflow/issues/11042",
                author="hf_tracker",
                created_at=datetime(2026, 5, 17, 6, 0),
                upvotes=19,
                comment_count=4,
                status=PostStatus.OPEN,
            ),
            Post(
                external_id="github:mlflow:11009",
                community_id=cm["mlflow/mlflow"].id,
                type=PostType.ISSUE,
                title="Model registry: `MlflowClient.search_model_versions` returns stale results with SQLite backend",
                body_preview="search_model_versions() returns outdated versions after a model is deleted and re-registered with the same name. Seems to be a caching issue specific to the SQLite tracking store. PostgreSQL backend works correctly.",
                url="https://github.com/mlflow/mlflow/issues/11009",
                author="registry_watcher",
                created_at=datetime(2026, 5, 13, 15, 0),
                upvotes=12,
                comment_count=3,
                status=PostStatus.OPEN,
            ),
        ]
        db.add_all(posts)
        db.commit()
        print("Database seeded.")
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    seed_db()

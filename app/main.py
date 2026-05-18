from datetime import datetime, timezone
from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")
templates.env.cache_size = 0  # workaround: Jinja2 cache key includes globals dict (unhashable) on Python 3.14


def time_ago(dt: datetime) -> str:
    diff = datetime.now(timezone.utc) - dt.replace(tzinfo=timezone.utc)
    s = int(diff.total_seconds())
    if s < 3600:
        return f"{s // 60}m ago"
    if s < 86400:
        return f"{s // 3600}h ago"
    return f"{s // 86400}d ago"


# Mock communities — mirrors the Community model (source, name, service_line)
MOCK_COMMUNITIES = [
    {"source": "reddit", "name": "dataengineering", "service_line": "Data Engineering"},
    {"source": "reddit", "name": "PowerBI",         "service_line": "Data Intelligence"},
    {"source": "reddit", "name": "LocalLLaMA",      "service_line": "AI & Innovation"},
    {"source": "github", "name": "apache/airflow",  "service_line": "Data Engineering"},
    {"source": "github", "name": "mlflow/mlflow",   "service_line": "AI & Innovation"},
]

# Mock posts — mirrors Post model; source/service_line derived from community
MOCK_POSTS = [
    # --- r/dataengineering ---
    {
        "external_id": "reddit:abc001",
        "community": "dataengineering",
        "source": "reddit",
        "service_line": "Data Engineering",
        "type": "post",
        "title": "dbt incremental models failing silently on BigQuery — no error, wrong row count",
        "body_preview": "Running dbt 1.7 incremental models on BigQuery. The job completes successfully but the row count in the target table is consistently lower than expected. No errors in the logs. Unique key is set correctly. Anyone seen this?",
        "url": "https://reddit.com/r/dataengineering/comments/abc001",
        "author": "pipeline_pete",
        "created_at": datetime(2026, 5, 17, 10, 0),
        "upvotes": 214,
        "comment_count": 18,
        "status": "open",
        "claimed_by": None,
        "dev_comments_added": 0,
    },
    {
        "external_id": "reddit:abc002",
        "community": "dataengineering",
        "source": "reddit",
        "service_line": "Data Engineering",
        "type": "post",
        "title": "Airflow 2.9 dynamic task mapping — how to pass XCom values between mapped tasks?",
        "body_preview": "Using dynamic task mapping in Airflow 2.9. Each mapped task produces an XCom value. I need to aggregate those values in a downstream task. expand() works fine but I can't figure out how to collect all XCom outputs in one place.",
        "url": "https://reddit.com/r/dataengineering/comments/abc002",
        "author": "dag_wizard",
        "created_at": datetime(2026, 5, 16, 14, 30),
        "upvotes": 97,
        "comment_count": 11,
        "status": "claimed",
        "claimed_by": "ali.tariq",
        "dev_comments_added": 0,
    },
    {
        "external_id": "reddit:abc003",
        "community": "dataengineering",
        "source": "reddit",
        "service_line": "Data Engineering",
        "type": "post",
        "title": "Delta Lake vs Iceberg for an on-prem Spark setup — 2026 state of things?",
        "body_preview": "We're building a lakehouse on bare metal Spark (no cloud). Trying to decide between Delta Lake and Apache Iceberg. The blog posts are mostly from 2023. What's the actual production experience like in 2026?",
        "url": "https://reddit.com/r/dataengineering/comments/abc003",
        "author": "lakehouse_larry",
        "created_at": datetime(2026, 5, 15, 9, 0),
        "upvotes": 312,
        "comment_count": 44,
        "status": "contributed",
        "claimed_by": "sara.k",
        "dev_comments_added": 2,
    },
    # --- r/PowerBI ---
    {
        "external_id": "reddit:abc004",
        "community": "PowerBI",
        "source": "reddit",
        "service_line": "Data Intelligence",
        "type": "post",
        "title": "Composite model with DirectQuery — measures returning blank when sliced by date",
        "body_preview": "Built a composite model mixing import and DirectQuery tables. Measures work fine in import mode but return BLANK when I slice by a date from the DirectQuery side. Relationships look correct. Is this a known limitation?",
        "url": "https://reddit.com/r/PowerBI/comments/abc004",
        "author": "measure_master",
        "created_at": datetime(2026, 5, 17, 8, 15),
        "upvotes": 76,
        "comment_count": 9,
        "status": "open",
        "claimed_by": None,
        "dev_comments_added": 0,
    },
    {
        "external_id": "reddit:abc005",
        "community": "PowerBI",
        "source": "reddit",
        "service_line": "Data Intelligence",
        "type": "post",
        "title": "Row-level security with dynamic rules — performance tanking on large datasets",
        "body_preview": "Implemented dynamic RLS using USERNAME() function against a user mapping table with 50k rows. Reports that used to load in 2s now take 25s. The RLS filter seems to be running per-row instead of being pushed down. Any way to optimize this?",
        "url": "https://reddit.com/r/PowerBI/comments/abc005",
        "author": "rls_ranger",
        "created_at": datetime(2026, 5, 15, 16, 45),
        "upvotes": 143,
        "comment_count": 21,
        "status": "open",
        "claimed_by": None,
        "dev_comments_added": 0,
    },
    # --- r/LocalLLaMA ---
    {
        "external_id": "reddit:abc006",
        "community": "LocalLLaMA",
        "source": "reddit",
        "service_line": "AI & Innovation",
        "type": "post",
        "title": "LiteLLM router — how to set per-model fallback chains with retry logic?",
        "body_preview": "Using LiteLLM router in production with 3 providers (OpenAI, Anthropic, local Ollama). Want fallback: if OpenAI 429s, try Anthropic, then fall back to local. The docs show basic fallback but not chained fallback with retries. Anyone done this?",
        "url": "https://reddit.com/r/LocalLLaMA/comments/abc006",
        "author": "llm_plumber",
        "created_at": datetime(2026, 5, 17, 11, 0),
        "upvotes": 89,
        "comment_count": 14,
        "status": "open",
        "claimed_by": None,
        "dev_comments_added": 0,
    },
    {
        "external_id": "reddit:abc007",
        "community": "LocalLLaMA",
        "source": "reddit",
        "service_line": "AI & Innovation",
        "type": "post",
        "title": "MLflow experiment tracking with LangChain callbacks — traces not showing up",
        "body_preview": "Trying to log LangChain chain traces to MLflow using the MlflowCallbackHandler. Runs get created but the trace data is empty. Using LangChain 0.2 and MLflow 2.13. Anyone got this working?",
        "url": "https://reddit.com/r/LocalLLaMA/comments/abc007",
        "author": "trace_chaser",
        "created_at": datetime(2026, 5, 16, 7, 30),
        "upvotes": 54,
        "comment_count": 7,
        "status": "open",
        "claimed_by": None,
        "dev_comments_added": 0,
    },
    # --- apache/airflow ---
    {
        "external_id": "github:airflow:45231",
        "community": "apache/airflow",
        "source": "github",
        "service_line": "Data Engineering",
        "type": "issue",
        "title": "TaskFlow API: decorated tasks don't respect `retries` param set in default_args",
        "body_preview": "When using the @task decorator with TaskFlow API, the retries parameter set in default_args is ignored. The task fails immediately without retrying. Explicitly setting retries=3 on the decorator itself works, but default_args should apply.",
        "url": "https://github.com/apache/airflow/issues/45231",
        "author": "airflow_contrib",
        "created_at": datetime(2026, 5, 16, 12, 0),
        "upvotes": 28,
        "comment_count": 6,
        "status": "open",
        "claimed_by": None,
        "dev_comments_added": 0,
    },
    {
        "external_id": "github:airflow:45198",
        "community": "apache/airflow",
        "source": "github",
        "service_line": "Data Engineering",
        "type": "issue",
        "title": "KubernetesPodOperator: pod logs not streamed when `get_logs=True` on Airflow 2.9.1",
        "body_preview": "After upgrading from 2.8.4 to 2.9.1, KubernetesPodOperator with get_logs=True no longer streams pod logs to the task log. The pod runs successfully but logs are empty. Reverting to 2.8.4 restores log streaming.",
        "url": "https://github.com/apache/airflow/issues/45198",
        "author": "k8s_dag_runner",
        "created_at": datetime(2026, 5, 14, 9, 30),
        "upvotes": 41,
        "comment_count": 12,
        "status": "open",
        "claimed_by": None,
        "dev_comments_added": 0,
    },
    # --- mlflow/mlflow ---
    {
        "external_id": "github:mlflow:11042",
        "community": "mlflow/mlflow",
        "source": "github",
        "service_line": "AI & Innovation",
        "type": "issue",
        "title": "Autologging with HuggingFace Trainer silently drops metrics after epoch 1",
        "body_preview": "Using mlflow.transformers.autolog() with HuggingFace Trainer. Epoch 1 metrics (loss, eval_loss) are logged correctly. From epoch 2 onwards, no metrics are logged. No errors raised. Confirmed with MLflow 2.13 and transformers 4.40.",
        "url": "https://github.com/mlflow/mlflow/issues/11042",
        "author": "hf_tracker",
        "created_at": datetime(2026, 5, 17, 6, 0),
        "upvotes": 19,
        "comment_count": 4,
        "status": "open",
        "claimed_by": None,
        "dev_comments_added": 0,
    },
    {
        "external_id": "github:mlflow:11009",
        "community": "mlflow/mlflow",
        "source": "github",
        "service_line": "AI & Innovation",
        "type": "issue",
        "title": "Model registry: `MlflowClient.search_model_versions` returns stale results with SQLite backend",
        "body_preview": "search_model_versions() returns outdated versions after a model is deleted and re-registered with the same name. Seems to be a caching issue specific to the SQLite tracking store. PostgreSQL backend works correctly.",
        "url": "https://github.com/mlflow/mlflow/issues/11009",
        "author": "registry_watcher",
        "created_at": datetime(2026, 5, 13, 15, 0),
        "upvotes": 12,
        "comment_count": 3,
        "status": "open",
        "claimed_by": None,
        "dev_comments_added": 0,
    },
]

COMMUNITIES = {
    c["source"]: [x["name"] for x in MOCK_COMMUNITIES if x["source"] == c["source"]]
    for c in MOCK_COMMUNITIES
}

SERVICE_LINES = ["Data Engineering", "Data Intelligence", "Data Governance", "Open Source", "AI & Innovation"]

SORT_OPTIONS = [
    ("recency", "Recency"),
    ("upvotes", "Upvotes"),
    ("engagement", "Engagement"),
]


def filter_posts(source: str, community: str, service_line: str, sort: str) -> list[dict]:
    posts = [p for p in MOCK_POSTS if p["source"] == source and p["community"] == community]
    if service_line and service_line != "all":
        posts = [p for p in posts if p["service_line"] == service_line]
    if sort == "upvotes":
        posts.sort(key=lambda p: p["upvotes"], reverse=True)
    elif sort == "engagement":
        posts.sort(key=lambda p: p["upvotes"] + p["comment_count"] * 2, reverse=True)
    else:
        posts.sort(key=lambda p: p["created_at"], reverse=True)
    for p in posts:
        p["age"] = time_ago(p["created_at"])
    return posts


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    source = "reddit"
    community = COMMUNITIES[source][0]
    posts = filter_posts(source, community, "all", "recency")
    return templates.TemplateResponse(request, "index.html", context={
        "source": source,
        "communities": COMMUNITIES,
        "active_community": community,
        "posts": posts,
        "service_lines": SERVICE_LINES,
        "sort_options": SORT_OPTIONS,
        "active_service_line": "all",
        "active_sort": "recency",
    })


@app.get("/posts", response_class=HTMLResponse)
async def get_posts(
    request: Request,
    source: str = Query("reddit"),
    community: str = Query("dataengineering"),
    service_line: str = Query("all"),
    sort: str = Query("recency"),
):
    posts = filter_posts(source, community, service_line, sort)
    return templates.TemplateResponse(request, "partials/cards.html", context={
        "posts": posts,
        "source": source,
        "community": community,
        "service_line": service_line,
        "sort": sort,
    })

import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.models import Community, Post, PostSource, ServiceLine, SortOption
from app.db.session import get_db, init_db
from app.processor import ingest_existing
from app.scheduler import scheduler

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Defaults & constants
# ---------------------------------------------------------------------------

DEFAULT_SOURCE = PostSource.REDDIT.value
DEFAULT_SERVICE_LINE = "all"
DEFAULT_SORT = SortOption.RECENCY.value

SOURCE_META = {
    PostSource.REDDIT.value: {"label": "Reddit", "prefix": "r/"},
    PostSource.GITHUB.value: {"label": "GitHub", "prefix": ""},
}

SORT_OPTIONS = [(s.value, s.value.capitalize()) for s in SortOption]


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ingest_existing()
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")
templates.env.cache_size = (
    0  # workaround: Jinja2 cache key includes globals dict (unhashable) on Python 3.14
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def time_ago(dt: datetime) -> str:
    diff = datetime.now(timezone.utc) - dt.replace(tzinfo=timezone.utc)
    s = int(diff.total_seconds())
    if s < 3600:
        return f"{s // 60}m ago"
    if s < 86400:
        return f"{s // 3600}h ago"
    return f"{s // 86400}d ago"


def get_communities(db: Session) -> dict[str, list[str]]:
    rows = (
        db.execute(
            select(Community).where(Community.enabled == True).order_by(Community.id)
        )
        .scalars()
        .all()
    )
    result: dict[str, list[str]] = {}
    for c in rows:
        result.setdefault(c.source.value, []).append(c.name)
    return result


def get_posts(
    db: Session, source: str, community_name: str, service_line: str, sort: str
) -> list[dict]:
    stmt = (
        select(Post)
        .join(Post.community)
        .options(joinedload(Post.community))
        .where(
            Community.source == PostSource(source),
            Community.name == community_name,
            Community.enabled == True,
            Post.is_deleted == False,
        )
    )

    if service_line and service_line != DEFAULT_SERVICE_LINE:
        stmt = stmt.where(Community.service_line == ServiceLine(service_line))

    if sort == SortOption.UPVOTES.value:
        stmt = stmt.order_by(Post.upvotes.desc())
    elif sort == SortOption.ENGAGEMENT.value:
        stmt = stmt.order_by((Post.upvotes + Post.comment_count * 2).desc())
    else:
        stmt = stmt.order_by(Post.created_at.desc())

    return [_to_dict(p) for p in db.execute(stmt).scalars().all()]


def _to_dict(p: Post) -> dict:
    return {
        "source": p.community.source.value,
        "community": p.community.name,
        "service_line": p.community.service_line.value,
        "type": p.type.value,
        "title": p.title,
        "body_preview": p.body_preview,
        "url": p.url,
        "author": p.author,
        "created_at": p.created_at,
        "upvotes": p.upvotes,
        "comment_count": p.comment_count,
        "status": p.status.value,
        "claimed_by": p.claimed_by,
        "dev_comments_added": p.dev_comments_added,
        "age": time_ago(p.created_at),
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    source: str = Query(DEFAULT_SOURCE),
    community: str = Query(None),
    service_line: str = Query(DEFAULT_SERVICE_LINE),
    sort: str = Query(DEFAULT_SORT),
    db: Session = Depends(get_db),
):
    communities = get_communities(db)
    if (
        not community
        or source not in communities
        or community not in communities[source]
    ):
        community = communities.get(source, [None])[0]

    posts = get_posts(db, source, community, service_line, sort)

    return templates.TemplateResponse(
        request,
        "index.html",
        context={
            "source": source,
            "communities": communities,
            "active_community": community,
            "posts": posts,
            "service_lines": [sl.value for sl in ServiceLine],
            "sort_options": SORT_OPTIONS,
            "active_service_line": service_line,
            "active_sort": sort,
            "source_meta": SOURCE_META,
        },
    )


@app.get("/posts", response_class=HTMLResponse)
async def posts_partial(
    request: Request,
    source: str = Query(DEFAULT_SOURCE),
    community: str = Query("dataengineering"),
    service_line: str = Query(DEFAULT_SERVICE_LINE),
    sort: str = Query(DEFAULT_SORT),
    db: Session = Depends(get_db),
):
    posts = get_posts(db, source, community, service_line, sort)
    return templates.TemplateResponse(
        request,
        "partials/cards.html",
        context={
            "posts": posts,
            "source": source,
            "community": community,
            "service_line": service_line,
            "sort": sort,
        },
    )

# Community Engagement Board — Spec

## Overview

Automated system that discovers Reddit posts and GitHub discussions where Arbisoft engineers can contribute meaningfully. Fetches all Reddit posts and GitHub discussions from configured communities, then uses an LLM to filter both down to relevant, high-signal opportunities. Results surface on a web dashboard.

---

## Goals

- Replace manual community monitoring with automated discovery
- Filter Reddit posts and GitHub discussions via LLM — remove memes, broad topics, off-topic noise
- Map every result to a specific Arbisoft service line
- Expose results on a web dashboard

---

## Service Lines & Target Communities

| Service Line | Topics |
|---|---|
| Data Engineering | Pipelines, orchestration, storage formats, query engines |
| Data Intelligence | BI tooling, dashboards, analytics platforms |
| Data Governance | Data quality, cataloguing, lineage, compliance |
| Open Source | Specific tools/platforms (not generic OSS communities) |
| AI & Innovation | LLM tooling, ML experiment tracking, model evaluation |

### Reddit Subreddits (examples per service line)

| Service Line | Subreddits |
|---|---|
| Data Engineering | r/dataengineering, r/apachespark, r/apacheairflow, r/dbt |
| Data Intelligence | r/PowerBI, r/tableau, r/looker, r/metabase |
| Data Governance | r/datamanagement, r/datagovernance |
| Open Source | r/opensource (tool-specific only), tool subreddits |
| AI & Innovation | r/LocalLLaMA, r/MachineLearning, r/mlflow, r/LanguageModel |

### GitHub Repos (examples)

| Service Line | Repos |
|---|---|
| Data Engineering | apache/airflow, dbt-labs/dbt-core, apache/spark |
| Data Intelligence | metabase/metabase, apache/superset |
| Data Governance | great-expectations/great_expectations, OpenMetadata/OpenMetadata |
| AI & Innovation | mlflow/mlflow, BerriAI/litellm, langfuse/langfuse |

---

## Discovery Pipeline

### Reddit

1. Poll configured subreddits via Reddit API (PRAW)
2. Fetch all posts from last 7 days
3. Pass each post through LLM classifier — keep or discard
4. Store kept posts in DB under the matching community

### GitHub

1. Poll configured repos via GitHub GraphQL API
2. Fetch all issues and discussions created in last 7 days
3. Pass discussions through LLM classifier (issues are kept as-is)
4. Store in DB under the matching community

Both sources persist to SQLite. Web dashboard reads from DB.

**Refresh policy:**
- Backend fetches every 6 hours via APScheduler
- Browser polls the backend every 2 minutes — new cards appear without manual refresh
- Posts older than 7 days are excluded from fetch but kept in DB for history

---

## Filtering

### GitHub Discussions — LLM Classification
Same LLM pipeline as Reddit. Discard off-topic, announcements, and resolved threads. GitHub issues are not LLM-filtered.

### Reddit — LLM Classification

Every fetched post is passed to an LLM with a structured prompt. LLM returns:

```json
{
  "keep": true,
  "service_line": "Data Engineering"
}
```

**Discard if:**
- Meme, image post, or shitpost
- Broad topic with no specific tool (e.g. "how do I get into data engineering?")
- Career advice, salary discussion, job posting
- Pure opinion poll or rant
- Already resolved with accepted answer visible in title/flair

**Keep if:**
- Specific to a tool or platform in scope
- How-to, architecture decision, production issue, or debugging thread
- Active discussion where production experience adds value

LLM prompt includes service line definitions and example keep/discard decisions (few-shot).

---

## Output — Web Dashboard

Single-page web app. Engineers browse open discussions and track contributions.

### Data Model

```
Community {
  id            int           PK autoincrement
  source        enum          reddit | github
  name          string        subreddit name or "owner/repo"
  service_line  enum          5 values (see below)
  enabled       bool          default true
  added_at      datetime
}

Post {
  id                int         PK autoincrement
  external_id       string      unique — "{source}:{native_id}" for dedup
  community_id      int         FK → Community
  type              enum        post | issue | discussion
  title             string
  body_preview      string      first ~300 chars
  url               string
  author            string
  created_at        datetime
  fetched_at        datetime
  upvotes           int
  comment_count     int
  is_deleted        bool        soft delete
  status            enum        open | claimed | contributed
  claimed_by        string      nullable
  dev_comments_added int        default 0
}
```

**Enums defined in code (not separate DB tables):**
- `PostSource`: reddit, github
- `PostStatus`: open, claimed, contributed
- `ServiceLine`: Data Engineering, Data Intelligence, Data Governance, Open Source, AI & Innovation
- `PostType`: post, issue, discussion
- `SortOption`: recency, upvotes, engagement

### UI Layout

Fixed left sidebar groups communities by source. Clicking a community loads its posts in the main area.

```
┌──────────────┬──────────────────────────────────────────┐
│ Reddit       │  Reddit › r/dataengineering              │
│ ──────────── │                                          │
│ > dataeng    │  [ All service lines ▾ ] [ Recency ▾ ]   │
│   PowerBI    │                                          │
│   LocalLLM   │  ┌────────┐  ┌────────┐  ┌────────┐     │
│              │  │  Card  │  │  Card  │  │  Card  │     │
│ GitHub       │  └────────┘  └────────┘  └────────┘     │
│ ──────────── │  ┌────────┐  ┌────────┐                  │
│   airflow    │  │  Card  │  │  Card  │                  │
│   mlflow     │  └────────┘  └────────┘                  │
└──────────────┴──────────────────────────────────────────┘
```

- Active community highlighted with indigo left border
- Community links use URL query params (`?source=reddit&community=dataengineering`) — shareable
- Sidebar dynamically renders all sources from DB — adding a new source requires no template changes

### Card Contents
- Title (linked to original post/issue)
- Community badge (subreddit or repo)
- Age, status chip (open / claimed / contributed)
- Body preview
- Upvotes, comment count, dev comments added
- Service line label

### Interactions
- **Sidebar nav** — switch community; full page navigation via URL
- **Filter bar** — filter by service line (applied in DB query)
- **Sort** — recency (default), upvotes, engagement (upvotes + comments × 2)
- **Auto-refresh** — HTMX polls `/posts` every 2 minutes; last-updated indicator in UI
- **Dark mode** — toggle persists in `localStorage`

Communities are managed exclusively via the admin interface.

### Tech

- Backend: FastAPI (Python 3.14)
- Frontend: HTMX + Jinja2 + Tailwind CSS (CDN)
- DB: SQLite via SQLAlchemy 2.0

---

## Configuration

`config.yaml` — runtime parameters only. Communities managed via admin interface, not config.

```yaml
llm:
  provider: anthropic
  model: claude-haiku-4-5-20251001
  batch_size: 20

fetch:
  lookback_days: 7
  interval_hours: 6
```

---

## Admin Interface

Protected route: `/admin` — basic auth (username + password in env vars).

### Community Management

Two tables side by side — Reddit communities and GitHub repos.

**Reddit table columns:** subreddit, service line, enabled toggle, delete button

**GitHub table columns:** repo, service line, enabled toggle, delete button

**Add form (Reddit):** subreddit name + service line → saves to DB → triggers immediate fetch

**Add form (GitHub):** `owner/repo` + service line → saves to DB → triggers immediate fetch

**Delete:** confirmation prompt → sets `enabled = false` → posts hidden from board

---

## Tech Stack

| Component | Choice | Reason |
|---|---|---|
| Language | Python 3.14 | Existing project |
| Reddit API | PRAW | Official, rate-limit aware |
| GitHub API | GraphQL | Discussions require GraphQL |
| LLM classifier | Anthropic Claude Haiku | Fast, cheap per-post classification |
| Backend | FastAPI | Async, lightweight |
| Frontend | HTMX + Jinja2 | No build step, fast to ship |
| DB | SQLite | Simple, no operational overhead |
| Scheduling | APScheduler | Fetch every 6h |
| Config | pyyaml | Human-editable |

---

## Phases

### Phase 1 — Fetchers + LLM Filter + DB
- Reddit fetcher (PRAW, 7-day lookback)
- GitHub fetcher (GraphQL, 7-day lookback)
- LLM classifier for Reddit posts and GitHub discussions
- SQLite storage

### Phase 2 — Web Dashboard ✓
- FastAPI backend serving posts from DB with filtered SQLAlchemy queries
- Sidebar navigation with shareable URLs
- HTMX card grid with filter, sort, auto-refresh
- Dark mode, last-updated indicator
- Sample data seeded via `app/db/seed.py`

### Phase 3 — Admin Interface
- Protected `/admin` route
- Add/disable communities from the UI

### Phase 4 — Polish
- Duplicate detection (same thread cross-posted)
- Scheduled fetcher integration

---

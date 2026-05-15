# Community Engagement Board — Spec

## Overview

Automated system that discovers Reddit posts and GitHub issues/discussions where Arbisoft engineers can contribute meaningfully. Fetches all GitHub issues and all Reddit posts from configured communities, then uses an LLM to filter Reddit down to relevant, high-signal opportunities only. Results surface on a web dashboard.

---

## Goals

- Replace manual community monitoring with automated discovery
- Fetch all GitHub issues — no pre-filtering
- Filter Reddit posts via LLM — remove memes, broad topics, off-topic noise
- Prioritize Reddit over GitHub in display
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

### GitHub Discussion Repos (examples)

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
4. Assign service line to kept posts
5. Score and store

### GitHub

1. Poll configured repos via GitHub REST + GraphQL APIs
2. Fetch all issues and discussions created in last 7 days
3. Issues → store directly, no LLM filter
4. Discussions → pass through LLM classifier (same prompt as Reddit)
5. Assign service line via repo mapping
6. Score and store

Both sources persist to a database. Web dashboard reads from DB.

**Refresh policy:**
- Backend fetches every 6 hours via scheduler (APScheduler or cron)
- Browser polls the backend every 2 minutes — new cards appear without manual refresh
- Posts older than 7 days are excluded from fetch but kept in DB for history

---

## Filtering

### GitHub Issues — No filtering
All issues from configured repos are shown as-is.

### GitHub Discussions — LLM Classification
Same LLM pipeline as Reddit. Discard off-topic, announcements, and resolved threads.

### Reddit — LLM Classification

Every fetched post is passed to an LLM with a structured prompt. LLM returns:

```json
{
  "keep": true,
  "service_line": "Data Engineering",
  "reason": "Specific Airflow DAG scheduling question from production use case"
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
- Tutorial or resource with gaps engineers can fill

LLM prompt includes service line definitions and example keep/discard decisions (few-shot).

### Scoring (both sources, for ranking)

Each item scores 0–100:

- **Recency** (0–30): newer = higher. Cutoff: 7 days
- **Engagement** (0–20): some upvotes/comments = good signal; viral threads likely resolved
- **Unresolved signal** (0–25): no accepted answer, low reply quality
- **Specificity** (0–25): how tool-specific the post is (LLM provides this for Reddit; repo context for GitHub)

---

## Output — Web Dashboard

Single-page web app. Engineers browse and claim opportunities.

### Data Model

```
Post {
  id            string
  source        enum(reddit, github)
  type          enum(post, issue, discussion)
  service_line  enum(5 values)
  community     string        # subreddit or repo slug
  title         string
  body_preview  string        # first 300 chars
  url           string
  author        string
  created_at    datetime
  fetched_at    datetime
  score         int 0–100
  status        enum(open, claimed, contributed, skipped)
  claimed_by    string        # engineer name
  notes         string
  llm_reason    string        # Reddit only — why LLM kept it
}
```

### UI Layout

Two levels of tabs:

**Level 1** — source: `Reddit | GitHub`
**Level 2** — community: one tab per subreddit or repo

Selecting a community tab fills the entire page with that community's cards only.

```
[ Reddit ]  [ GitHub ]

[ r/dataengineering ]  [ r/LocalLLaMA ]  [ r/apacheairflow ]  ...

┌─────────────────────────────────────────────────┐
│  Card   │  Card   │  Card   │  Card   │  Card   │
│  Card   │  Card   │  Card   │         │         │
└─────────────────────────────────────────────────┘
```

- Active community tab highlighted
- Count badge on each community tab (open posts only)
- Switching source tab resets to first community tab
- Active tabs persist in localStorage

### Card Contents
- Title (linked)
- Community (subreddit / repo)
- Age, score badge, status chip
- Body preview (first 300 chars)
- LLM reason (collapsed, expandable)

### Interactions
- **Source toggle** — Reddit / GitHub tab switch
- **Filter bar** — by service line, status (open / claimed / contributed / skipped)
- **Sort** — by score (default), recency, engagement — applied within each community section
- **Claim button** — engineer enters name → status `claimed`
- **Mark contributed / skip** — with optional note
Communities are managed exclusively via the admin interface — not from the main board.

### Tech

- Backend: Python (FastAPI)
- Frontend: simple HTML + HTMX or React (TBD)
- DB: SQLite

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

scoring:
  recency_weight: 30
  engagement_weight: 20
  specificity_weight: 25
  unresolved_weight: 25
```

---

## Database Models

### ServiceLine

```
ServiceLine {
  id            int           PK
  name          string        unique (e.g. "Data Engineering")
  slug          string        unique (e.g. "data_engineering")
  description   string        shown to LLM in classification prompt
  enabled       bool          default true
}
```

Seeded on first run with the 5 default service lines. Manageable via admin.

### RedditCommunity

```
RedditCommunity {
  id              int         PK
  subreddit       string      unique (e.g. "dataengineering")
  service_line_id int         FK → ServiceLine
  enabled         bool        default true
  added_at        datetime
}
```

### GithubCommunity

```
GithubCommunity {
  id              int         PK
  repo            string      unique (e.g. "apache/airflow")
  service_line_id int         FK → ServiceLine
  enabled         bool        default true
  added_at        datetime
}
```

### Post (unified across sources)

```
Post {
  id              string      PK (source:external_id)
  source          enum        reddit | github
  type            enum        post | issue | discussion
  community_id    int         FK → RedditCommunity or GithubCommunity
  service_line_id int         FK → ServiceLine
  title           string
  body_preview    string
  url             string
  author          string
  created_at      datetime
  fetched_at      datetime
  score           int
  status          enum        open | claimed | contributed | skipped
  claimed_by      string
  notes           string
  llm_reason      string      null for github issues
  is_deleted      bool        soft delete
}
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

**Delete:** confirmation prompt → soft-deletes community (enabled = false) → posts hidden from board

---

## Tech Stack

| Component | Choice | Reason |
|---|---|---|
| Component | Choice | Reason |
|---|---|---|
| Language | Python 3.14 | Existing project |
| Reddit API | PRAW | Official, rate-limit aware |
| GitHub API | REST + GraphQL (`gql`) | Issues via REST, Discussions need GraphQL |
| LLM classifier | Anthropic Claude Haiku | Fast, cheap per-post classification |
| Backend | FastAPI | Async, lightweight |
| Frontend | HTMX + Jinja2 (v1) | No build step, fast to ship |
| DB | SQLite | Simple, no operational overhead |
| Scheduling | APScheduler or cron | Fetch every 12h |
| Config | `pyyaml` | Human-editable |

---

## Phases

### Phase 1 — Fetchers + LLM Filter + DB
- Reddit fetcher (PRAW, 7-day lookback)
- LLM classifier for Reddit posts (keep/discard + service line)
- GitHub issues + discussions fetcher (all, 7-day lookback)
- SQLite storage
- `config.yaml` driven

### Phase 2 — Web Dashboard
- FastAPI backend serving posts from DB
- HTMX frontend: filter, sort, claim, mark contributed/skip
- Scheduled fetch (every 12h)

### Phase 3 — Polish
- Duplicate detection (same thread cross-posted)

---

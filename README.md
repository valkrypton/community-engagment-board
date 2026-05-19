# Community Engagement Board

A web dashboard that surfaces Reddit posts and GitHub discussions where Arbisoft engineers can contribute. Posts are fetched from configured communities, filtered via LLM, and displayed on a live-updating board.

## Prerequisites

- Python 3.14+
- [uv](https://docs.astral.sh/uv/getting-started/installation/) (package manager)

Install `uv` if you don't have it:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Setup

**1. Clone the repo**

```bash
git clone <repo-url>
cd community-engagment-board
```

**2. Install dependencies**

```bash
uv sync
```

## Running the Dashboard

```bash
uv run uvicorn app.main:app --reload --port 8000
```

Then open [http://localhost:8000](http://localhost:8000) in your browser.

On first run the server creates `community_board.db` with empty tables. Seed it separately before starting. `--reload` restarts the server on file changes — drop it in production.

## Seeding

Run the seed script once before starting the server:

```bash
uv run python -m app.db.seed
```

This creates the tables (if they don't exist) and inserts sample communities and posts. It skips if the database already has data.

To re-seed from scratch:

```bash
rm community_board.db && uv run python -m app.db.seed
```

## Project Structure

```
community-engagment-board/
├── app/
│   ├── main.py              # FastAPI app, routes, query helpers
│   ├── db/
│   │   ├── models.py        # SQLAlchemy ORM models and enums
│   │   ├── session.py       # DB engine, session factory, init_db
│   │   └── seed.py          # Seeds sample communities and posts on first run
│   ├── templates/
│   │   ├── index.html       # Main dashboard page
│   │   └── partials/
│   │       └── cards.html   # HTMX card grid partial
│   └── static/              # Static assets
├── SPEC.md                  # Full project specification
├── pyproject.toml
└── uv.lock
```

## Tech Stack

| Layer | Choice |
|---|---|
| Backend | FastAPI |
| Templating | Jinja2 |
| Frontend | HTMX + Tailwind CSS (CDN) |
| Database | SQLite via SQLAlchemy 2.0 |
| Package manager | uv |

## Notes

- Live Reddit and GitHub fetching is not yet wired up — the DB is seeded with sample data via `app/db/seed.py`.
- The board auto-refreshes every 2 minutes via HTMX polling.
- Community navigation uses URL query params (`?source=reddit&community=dataengineering`) — links are shareable.
- Dark mode preference is saved to `localStorage`.

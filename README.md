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

This reads `pyproject.toml` and installs all dependencies into a local virtual environment automatically.

## Running the Dashboard

```bash
uv run uvicorn app.main:app --reload --port 8000
```

Then open [http://localhost:8000](http://localhost:8000) in your browser.

`--reload` watches for file changes and restarts the server automatically — useful during development. Drop it in production.

## Project Structure

```
community-engagment-board/
├── app/
│   ├── main.py              # FastAPI app, routes, mock data
│   ├── db/
│   │   ├── models.py        # SQLAlchemy ORM models
│   │   └── session.py       # DB engine, session factory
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
| Database | SQLite (via SQLAlchemy) |
| Package manager | uv |

## Notes

- The dashboard currently runs on **mock data** hardcoded in `app/main.py`. Live Reddit and GitHub fetching is not yet wired up.
- The board auto-refreshes every 2 minutes via HTMX polling.
- Dark mode preference is saved to `localStorage`.
- Selected source and community are persisted in `localStorage` across page reloads.

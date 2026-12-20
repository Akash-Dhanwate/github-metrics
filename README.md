# GitHub Metrics

A public GitHub analytics dashboard and reproducible SQL snapshot pipeline. Built with Next.js, TypeScript, FastAPI, and SQLite. Explore profile metrics, compare users, inspect contribution calendars, export summaries, and analyze repository growth between observations.

![Dashboard](images/home.png)

## What is implemented

- Public profile search, comparison, and repository details.
- Complete repository pagination with an explicit safety-limit error instead of silently truncated totals.
- Primary-language distribution for non-fork repositories, including an Other category.
- Current calendar-year contribution heatmaps with explicit date ranges (requires a server token).
- Custom rule-based profile badges, clearly distinguished from GitHub achievements.
- JSON and CSV export; print layout for browser “Save as PDF”.
- Bounded in-memory TTL caching and concurrent-request deduplication.
- Typed API responses, differentiated upstream failures, input validation, and per-process request limits.
- SQLite daily snapshot ingestion and SQL reports with joins, CTEs, window functions, net growth, and coverage checks.
- Backend/frontend regression tests and GitHub Actions quality checks.

This is descriptive analytics, not an AI/ML system or a measure of developer competence. No hiring scores or model predictions are generated.

## Run locally

Requirements: Node.js 22.13+ and Python 3.11+. These instructions use two terminals, starting from the repository root.

Backend:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
cp backend/.env.example backend/.env
# Optional: edit backend/.env and supply GITHUB_TOKEN for higher quota/contributions.
cd backend
uvicorn app.main:app --reload
```

Frontend, in the other terminal:

```sh
cd frontend
cp .env.example .env.local
npm ci
npm run dev
```

Open http://localhost:3000. Interactive API documentation: http://localhost:8000/docs.

Public REST data works without a token at GitHub's unauthenticated quota. GraphQL contribution calendars require a valid server-side GitHub token; the rest of the dashboard remains available if contributions fail. Never put a GitHub token in a `NEXT_PUBLIC_` variable.

## Metric definitions

| Metric | Definition / limitation |
|---|---|
| Stars and forks | Sum across public owned repositories, including forked and archived repositories |
| Repository coverage | Number actually fetched; the separate public profile count can change during collection |
| Language distribution | Count of primary languages in non-fork repositories with a known language; not code volume or proficiency |
| Top language | Highest repository count, alphabetical tie-break |
| Top repositories | Stars descending, then forks descending, then name |
| Contribution calendar | GitHub-reported contributions from January 1 through the current date (UTC); not just commits |
| Popular new repositories | Created within the last 30 days, over 1,000 stars, sorted by stars; not measured growth |
| Popular accounts | Accounts with over 1,000 followers, ranked by followers; not a trending score |
| Open issues | GitHub's combined issues and pull requests counter |
| Watchers | GitHub `subscribers_count`, not `watchers_count` |

The dashboard shows assembly time and data notes. Backend profile/repository responses are cached for five minutes, contributions for 15 minutes, and popularity searches for 30 minutes. Browser responses are cached for one minute (five minutes for contributions, details, and popularity). Cache lifetimes can add together. Assembly time is not the original fetch time of every underlying response. GitHub pagination is not atomic: concurrent account changes can affect a collection. A 10,000-repository safety ceiling returns an explicit error; no partial total is presented as complete.

## Reproduce SQL analysis

See [analytics/README.md](analytics/README.md) for the research question, schema, cleaning rules, SQL, expected findings, and limitations.

Offline demonstration using **synthetic** data and Python's standard library:

```sh
python -m analytics.pipeline --db /tmp/github-metrics-demo.sqlite import analytics/data/demo.json
python -m analytics.pipeline --db /tmp/github-metrics-demo.sqlite report --output /tmp/github-metrics-reports
```

For real observations, activate the backend environment and explicitly collect the same cohort on separate UTC dates:

```sh
python -m analytics.pipeline --db metrics.sqlite collect octocat torvalds
python -m analytics.pipeline --db metrics.sqlite report --output reports
```

Daily reruns replace the same repository/date observation. Growth requires at least two dates. Keep demo and real datasets separate. Collection is a CLI task; the web app does not silently persist visitor searches.

## Verify changes

From the root with the Python environment active:

```sh
ruff check backend analytics
ruff format --check backend analytics
python -m pytest backend/tests -q
```

From `frontend/`:

```sh
npm run lint
npm run type-check
npm test
npm run build
```

Tests mock GitHub and need no real token. CI runs these checks on pushes and pull requests. Local test results and deployment limitations are recorded in [docs/VALIDATION.md](docs/VALIDATION.md).

## Architecture and API

```text
Browser (Next.js / React / TypeScript)
  → FastAPI routes and response schemas
  → validated GitHub transport + bounded process-local cache
  → GitHub REST / GraphQL

Explicit collection CLI → SQLite snapshots → SQL queries → CSV reports
```

The API and SQLite workflow are separate. Redis, PostgreSQL, and an ML model are not implemented or required. See [API reference](docs/API.md).

## Deployment

Local containers:

```sh
docker compose up --build
```

Set `GITHUB_TOKEN` in the shell or a root `.env` when contributions are needed. For hosting, set `PUBLIC_API_URL` to the **browser-reachable HTTPS backend URL** and `FRONTEND_ORIGIN` to the frontend's exact origin before building. `NEXT_PUBLIC_API_URL` is embedded at frontend build time; an internal container hostname is not a public API URL.

The frontend also includes an OpenNext Cloudflare configuration:

```sh
cd frontend
npm run build:cloudflare
npm run preview:cloudflare
```

These commands build/preview locally and do not publish. Hosting credentials, token configuration, and deployment verification remain environment-specific.

The included request limiter is bounded and per-process. For multiple replicas, enforce a shared limit at the gateway; quota is shared through the server token. CORS is an origin policy, not authentication. Configure trusted proxy handling at deployment rather than accepting arbitrary forwarded IP headers. `/health` checks process liveness only and does not call GitHub.

## Portfolio presentation

Describe work you can demonstrate: API integration, error handling, testing, metric design, SQL transformations, and reproducibility. Do not describe synthetic findings as real research or claim unmeasured speedups. A suitable starting resume description is:

> Built a GitHub analytics dashboard with Next.js, TypeScript, and FastAPI, integrating REST and GraphQL APIs with validated metrics, CSV exports, and regression tests. Added an idempotent SQLite snapshot pipeline and SQL window-function reports for repository growth analysis.

For stronger analyst evidence, collect a justified real cohort, publish the analysis and limitations, and explain a finding beyond the charts. An evaluated ML extension is a separate future task, not an existing feature.

MIT licensed. See [LICENSE](LICENSE).

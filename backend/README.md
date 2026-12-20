# Backend

FastAPI GitHub API adapter with bounded process-local caching. Follow [root setup instructions](../README.md#run-locally), install `requirements-dev.txt` for tests, and run `uvicorn app.main:app --reload` from this directory. A GitHub token is optional for REST data and required for GraphQL contributions.

Configuration is documented in [.env.example](.env.example). API contracts: [docs/API.md](../docs/API.md). SQLite collection is an explicit CLI workflow under [analytics](../analytics/README.md), not a web request side effect.

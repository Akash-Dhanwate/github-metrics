# API reference

Start the backend and open `/docs` for generated request/response schemas.

| GET endpoint | Result |
|---|---|
| `/health` | Process liveness |
| `/github/{username}` | Basic profile |
| `/github_analytics/{username}` | Aggregates, coverage, methodology, top repositories |
| `/github/{username}/repos` | Public repositories |
| `/github/{username}/total-stars` | Star total (legacy `total_star` field) |
| `/github/{username}/total-forks` | Fork total |
| `/github-stats/{username}` | Compact aggregate statistics |
| `/languages/{username}` | Primary-language counts, excluding forks |
| `/top_repositories/{username}` | Top five repositories |
| `/github/{username}/contributions?year=2026` | Calendar, period dates, and custom badges; year defaults to current year |
| `/repo/{username}/{repo_name}` | Repository metadata, subscriber count, size, license |
| `/trending/repositories` | Legacy path: popular repositories created within 30 days |
| `/trending/users` | Legacy path: popular accounts by followers |

Failures return a non-success status and `{"detail": "message"}` (FastAPI parameter-validation failures can return a detail array). Status codes: 404 missing resource; 422 invalid input; 429 local/upstream quota; 502 bad/upstream unavailable response; 503 server token/permission problem or collection safety ceiling; 504 upstream timeout. Retry-After is supplied when known, or a conservative retry hint for quota errors. No transient error is cached.

The contributions response is normalized to `{username, calendar, period_start, period_end, badges}` rather than exposing the GitHub GraphQL envelope. Empty calendars and request failures are separate states. Data is public-only and cached; see the main README for metric definitions and freshness.

# Validation record

Validated locally on 2026-12-20, macOS arm64, Python 3.15 and Node.js 22.24.0. GitHub Actions is configured for Python 3.12 / Node 22; the hosted workflow has not been run from this workspace.

| Check | Result |
|---|---|
| `python -m pytest backend/tests -q` | 32 passed |
| `ruff check backend analytics` | Passed |
| `ruff format --check backend analytics` | Passed |
| `npm run lint` | Passed |
| `npm run type-check` | Passed |
| `npm test` | 14 passed across four test files, Vitest 5.1.2 |
| `npm run build` | Passed with Next.js 16.5.3 |
| npm dependency audit during final installation | 0 known vulnerabilities reported |
| `pip-audit -r backend/requirements.txt` | No known vulnerabilities found |
| Offline snapshot import and SQL report | 10 synthetic observations imported; expected growth calculations reproduced |
| `git diff --check` | Passed |

Backend tests cover pagination past 300 repositories, explicit safety ceilings, missing users, authentication/permission errors, rate limits, timeouts, bad JSON, GraphQL errors, normalized date ranges, empty profiles, original-repository language scope, watchers, validation, CORS on quota errors, TTL expiry, concurrent cache misses, idempotent SQL ingestion, atomic invalid-batch rejection, and missing-history coverage.

Frontend tests cover language ranking/distribution, username and stored-history validation, export escaping, URL protocols, API deduplication and error messages, incomplete success payloads, initial repository detail loading, stale response suppression, detail errors, contribution failure display, partial-week alignment, storage failures during search, and independent comparison loading states.

The initial sandboxed production build was blocked by a local subprocess port restriction. The successful build was rerun with the required process permissions. Backend tests emit an upstream Starlette warning about future HTTPX test-client compatibility; there are no failed tests.

## Deployment checks still needed

- Live GitHub REST/GraphQL interoperability with the deployment's token and quota: automated tests mock GitHub and make no live calls.
- Docker image builds and container startup: Docker is unavailable in this environment.
- Cloudflare adapter build, preview, and hosted deployment: configuration is supplied but this hosting path was not executed.
- Browser visual, mobile-device, and printed-PDF inspection: component behavior is tested, but these manual checks were not performed.
- A real cohort collected on multiple dates: the bundled SQL demonstration is synthetic, not a real-world research finding.

No changes were pushed or deployed. The application is descriptive analytics, with no trained/evaluated ML model.

## Dependency maintenance

Next.js and its matching lint configuration were upgraded to 16.5.3, Requests to 2.33.0, and Vitest to 5.1.2 after advisory checks. Compatible transitive updates were applied. npm overrides require patched Terser 5.51.3+ and brace-expansion 1.1.21+ within the legacy 1.x subtree; revisit these when upstream constraints are updated. Dependabot configuration proposes weekly npm/pip updates once committed to GitHub. Audit results describe the advisory databases at validation time, not a guarantee of absence of defects.

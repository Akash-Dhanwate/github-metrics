from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Lock
from time import sleep
from unittest.mock import Mock

import pytest
import requests
from app.main import app
from app.services import github_service as s
from fastapi.testclient import TestClient


def response(status=200, data=None, headers=None, text=""):
    result = Mock(status_code=status, headers=headers or {}, text=text)
    result.json.return_value = data
    return result


def repo(i, **extra):
    return dict(
        id=i,
        name=f"repo-{i}",
        html_url=f"https://github.com/test/repo-{i}",
        stargazers_count=1,
        forks_count=1,
        language="Python",
        fork=False,
        **extra,
    )


def test_paginates_beyond_300_and_keeps_old_popular_repo(monkeypatch):
    rows = [repo(i) for i in range(350)]
    rows[-1]["stargazers_count"] = 1000

    def fake(path, *, params):
        start = (params["page"] - 1) * 100
        return rows[start : start + 100]

    monkeypatch.setattr(s, "_request", fake)
    result = s.get_user_repositories("Test")
    assert len(result) == 350
    assert s.calculate_total_stars(result) == 1349
    assert s.get_top_repos(result)[0]["id"] == 349


def test_safety_ceiling_never_returns_partial_totals(monkeypatch):
    monkeypatch.setattr(s, "MAX_REPO_PAGES", 1)
    monkeypatch.setattr(s, "_request", lambda *a, **kw: [repo(i) for i in range(100)])
    with pytest.raises(s.GitHubError) as error:
        s.get_user_repositories("test")
    assert error.value.status_code == 503


@pytest.mark.parametrize(
    "status,headers,text,expected",
    [
        (404, {}, "", 404),
        (401, {}, "", 503),
        (403, {}, "permission denied", 503),
        (403, {"X-RateLimit-Remaining": "0"}, "", 429),
        (403, {}, "secondary rate limit", 429),
        (429, {}, "", 429),
        (500, {}, "", 502),
    ],
)
def test_upstream_errors_have_non_success_http_status(monkeypatch, status, headers, text, expected):
    monkeypatch.setattr(
        s.requests, "request", lambda *a, **kw: response(status, headers=headers, text=text)
    )
    with TestClient(app) as client:
        result = client.get("/github_analytics/missing")
    assert result.status_code == expected
    assert "detail" in result.json()


@pytest.mark.parametrize(
    "exception,expected", [(requests.Timeout(), 504), (requests.ConnectionError(), 502)]
)
def test_network_errors(monkeypatch, exception, expected):
    def fail(*args, **kwargs):
        raise exception

    monkeypatch.setattr(s.requests, "request", fail)
    with TestClient(app) as client:
        assert client.get("/github_analytics/test").status_code == expected


def test_invalid_json(monkeypatch):
    result = response()
    result.json.side_effect = ValueError("bad json")
    monkeypatch.setattr(s.requests, "request", lambda *a, **kw: result)
    with TestClient(app) as client:
        assert client.get("/github/test").status_code == 502


def test_missing_token_does_not_prevent_liveness(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/github/test/contributions").status_code == 503


def test_graphql_errors_are_not_cached(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "test-not-a-real-token")
    calls = []

    def fake(*a, **kw):
        calls.append(kw)
        return response(data={"errors": [{"message": "Unavailable"}]})

    monkeypatch.setattr(s.requests, "request", fake)
    with TestClient(app) as client:
        for _ in range(2):
            assert client.get("/github/test/contributions").status_code == 502
    assert len(calls) == 2
    variables = calls[0]["json"]["variables"]
    assert variables["from"].startswith(f"{datetime.now(timezone.utc).year}-01-01")


def test_analytics_contract_and_original_language_scope(monkeypatch):
    user = dict(
        login="test",
        name=None,
        public_repos=3,
        followers=0,
        following=0,
        avatar_url="https://example.com/avatar",
        html_url="https://github.com/test",
    )
    monkeypatch.setattr(s, "get_user", lambda u: user)
    rows = [repo(i) for i in range(3)]
    rows[0]["language"] = "JavaScript"
    rows[0]["fork"] = True
    monkeypatch.setattr(s, "get_user_repositories", lambda u: rows)
    with TestClient(app) as client:
        result = client.get("/github_analytics/test")
    assert result.status_code == 200
    data = result.json()
    assert data["languages"] == {"Python": 2}
    assert data["top_language"] == "Python"
    assert data["repositories_analyzed"] == 3
    assert data["name"] is None


def test_empty_profile_has_no_top_language(monkeypatch):
    monkeypatch.setattr(
        s, "get_user", lambda u: dict(login="test", public_repos=0, avatar_url="a", html_url="b")
    )
    monkeypatch.setattr(s, "get_user_repositories", lambda u: [])
    data = s.get_user_analytics("test")
    assert data["top_language"] is None
    assert data["total_stars"] == 0


def test_watchers_are_subscribers(monkeypatch):
    monkeypatch.setattr(
        s, "_request", lambda *a: dict(repo(1), watchers_count=999, subscribers_count=7)
    )
    assert s.get_repo_insights("test", "repo-1")["watchers"] == 7


@pytest.mark.parametrize("username", ["a--b", "-a", "a-", "a?x=1", "a" * 40])
def test_username_validation(username):
    with pytest.raises(s.GitHubError):
        s.get_user(username)


def test_rate_limit(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
    monkeypatch.setattr(s, "get_trending_users", lambda: [])
    with TestClient(app) as client:
        assert client.get("/trending/users").status_code == 200
        result = client.get("/trending/users")
        assert result.status_code == 429
        assert result.headers["Retry-After"] == "60"
        assert client.get("/health").status_code == 200


def test_cache_coalesces_concurrent_requests_and_normalizes_case(monkeypatch):
    count = 0
    lock = Lock()

    def fake(*args, **kwargs):
        nonlocal count
        with lock:
            count += 1
        sleep(0.02)
        return dict(
            login="test", public_repos=0, followers=0, following=0, avatar_url="a", html_url="b"
        )

    monkeypatch.setattr(s, "_request", fake)
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(s.get_user, ["test", "Test", "TEST", "test"]))
    assert count == 1


def test_rate_limited_responses_keep_cors_headers(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
    monkeypatch.setattr(s, "get_trending_users", lambda: [])
    with TestClient(app) as client:
        client.get("/trending/users")
        result = client.get("/trending/users", headers={"Origin": "http://localhost:3000"})
    assert result.status_code == 429
    assert result.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cache_expiry_fetches_fresh_profile(monkeypatch):
    now = [0]
    monkeypatch.setattr(s, "monotonic", lambda: now[0])
    fake = Mock(
        return_value=dict(
            login="test", public_repos=0, followers=0, following=0, avatar_url="a", html_url="b"
        )
    )
    monkeypatch.setattr(s, "_request", fake)
    s.get_user("test")
    now[0] = 301
    s.get_user("test")
    assert fake.call_count == 2


def test_malformed_repository_data_returns_upstream_error(monkeypatch):
    monkeypatch.setattr(s, "_request", lambda *a, **kw: [{"id": 1}])
    with TestClient(app) as client:
        assert client.get("/github/test/repos").status_code == 502


def test_normalized_contributions_have_explicit_past_year(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "test-not-a-real-token")
    fake = Mock(
        return_value={
            "data": {
                "user": {
                    "contributionsCollection": {
                        "contributionCalendar": {"totalContributions": 0, "weeks": []}
                    }
                }
            }
        }
    )
    monkeypatch.setattr(s, "_request", fake)
    result = s.get_user_contribution_data("test", 2024)
    assert result["period_start"] == "2024-01-01"
    assert result["period_end"] == "2024-12-31"
    assert result["calendar"]["totalContributions"] == 0


def test_malformed_graphql_calendar_is_not_success(monkeypatch):
    monkeypatch.setattr(
        s,
        "_request",
        lambda *a, **kw: {
            "data": {
                "user": {
                    "contributionsCollection": {
                        "contributionCalendar": {
                            "totalContributions": 5,
                            "weeks": [{"contributionDays": [{}]}],
                        }
                    }
                }
            }
        },
    )
    with pytest.raises(s.GitHubError) as error:
        s.get_user_contribution_data("test", 2024)
    assert error.value.status_code == 502

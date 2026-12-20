"""GitHub transport and public-profile metrics. No transient failures are cached."""

import logging
import os
import re
from collections import Counter, OrderedDict
from datetime import datetime, timedelta, timezone
from functools import wraps
from threading import Lock
from time import monotonic

import requests
from app.schemas.github import ContributionCalendar
from dotenv import load_dotenv
from pydantic import ValidationError

load_dotenv()
logger = logging.getLogger(__name__)
USERNAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?\Z")
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]{1,100}\Z")
MAX_REPO_PAGES = 100  # Safety ceiling; never silently report truncated totals.
_cache = OrderedDict()
_cache_lock = Lock()
_flights = [Lock() for _ in range(64)]


class GitHubError(Exception):
    def __init__(self, status_code, message, retry_after=None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.retry_after = retry_after


def validate_username(value):
    value = value.strip()
    if not USERNAME.fullmatch(value) or "--" in value:
        raise GitHubError(
            422, "Enter a valid GitHub username (1–39 letters, digits or single hyphens)."
        )
    return value.lower()


def cached(ttl=300):
    """Bounded TTL cache with striped locks to coalesce concurrent cache misses."""

    def decorate(fn):
        @wraps(fn)
        def wrapped(*args):
            key = (fn.__name__, *args)
            with _flights[hash(key) % len(_flights)]:
                with _cache_lock:
                    entry = _cache.get(key)
                    if entry and entry[0] > monotonic():
                        _cache.move_to_end(key)
                        return entry[1]
                value = fn(*args)
                with _cache_lock:
                    _cache[key] = (monotonic() + ttl, value)
                    _cache.move_to_end(key)
                    while len(_cache) > 256:
                        _cache.popitem(last=False)
                return value

        return wrapped

    return decorate


def _request(path, *, params=None, payload=None):
    token = os.getenv("GITHUB_TOKEN")
    if payload is not None and not token:
        raise GitHubError(503, "Contribution data requires a server-side GitHub token.")
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = requests.request(
            "POST" if payload is not None else "GET",
            f"https://api.github.com/{path}",
            params=params,
            json=payload,
            headers=headers,
            timeout=(3.05, 15),
        )
    except requests.Timeout as exc:
        raise GitHubError(504, "GitHub took too long to respond. Please retry.") from exc
    except requests.RequestException as exc:
        raise GitHubError(502, "GitHub is temporarily unreachable.") from exc
    logger.info("github_request status=%s resource=%s", response.status_code, path.split("/")[0])
    if response.status_code == 404:
        raise GitHubError(404, "GitHub user or repository not found.")
    if response.status_code == 429 or (
        response.status_code == 403
        and (
            response.headers.get("X-RateLimit-Remaining") == "0"
            or response.headers.get("Retry-After")
            or "rate limit" in response.text.lower()
        )
    ):
        raise GitHubError(
            429,
            "GitHub request quota reached. Please retry later.",
            response.headers.get("Retry-After", "60"),
        )
    if response.status_code in (401, 403):
        raise GitHubError(503, "The server GitHub credentials are invalid or lack permission.")
    if response.status_code != 200:
        raise GitHubError(502, "GitHub returned an unexpected response.")
    try:
        return response.json()
    except ValueError as exc:
        raise GitHubError(502, "GitHub returned invalid JSON.") from exc


@cached()
def _user(username):
    data = _request(f"users/{username}")
    if (
        not isinstance(data, dict)
        or any(not isinstance(data.get(k), str) for k in ("login", "avatar_url", "html_url"))
        or any(
            type(data.get(k)) is not int or data[k] < 0
            for k in ("followers", "following", "public_repos")
        )
    ):
        raise GitHubError(502, "GitHub returned an incomplete profile.")
    return data


def get_user(username):
    return _user(validate_username(username))


@cached()
def _repositories(username):
    repos = {}
    for page in range(1, MAX_REPO_PAGES + 1):
        data = _request(
            f"users/{username}/repos",
            params={
                "per_page": 100,
                "page": page,
                "sort": "full_name",
                "direction": "asc",
                "type": "owner",
            },
        )
        if not isinstance(data, list) or any(
            not isinstance(r, dict) or type(r.get("id")) is not int for r in data
        ):
            raise GitHubError(502, "GitHub returned invalid repository data.")
        for repo in data:
            _validate_repo(repo)
        repos.update((repo["id"], repo) for repo in data)
        if len(data) < 100:
            return list(repos.values())
    raise GitHubError(
        503, "This profile exceeds the collection limit; complete totals are unavailable."
    )


def get_user_repositories(username):
    return _repositories(validate_username(username))


def calculate_total_stars(repos):
    return sum(r.get("stargazers_count", 0) for r in repos)


def calculate_total_forks(repos):
    return sum(r.get("forks_count", 0) for r in repos)


def calculate_language_frequency(repos):
    return dict(
        sorted(
            Counter(r["language"] for r in repos if r.get("language")).items(),
            key=lambda p: (-p[1], p[0]),
        )
    )


def get_top_repos(repos, limit=5):
    return sorted(
        repos,
        key=lambda r: (-r.get("stargazers_count", 0), -r.get("forks_count", 0), r["name"].lower()),
    )[:limit]


def _validate_repo(repo):
    if (
        not isinstance(repo, dict)
        or any(not isinstance(repo.get(k), str) for k in ("name", "html_url"))
        or any(
            type(repo.get(k)) is not int or repo[k] < 0 for k in ("stargazers_count", "forks_count")
        )
        or any(
            repo.get(k) is not None and not isinstance(repo[k], str)
            for k in ("language", "description")
        )
    ):
        raise GitHubError(502, "GitHub returned incomplete repository metadata.")


def _repo_summary(repo):
    _validate_repo(repo)
    return {
        "name": repo["name"],
        "description": repo.get("description"),
        "language": repo.get("language"),
        "stars": repo.get("stargazers_count", 0),
        "forks": repo.get("forks_count", 0),
        "url": repo["html_url"],
        "open_issues": repo.get("open_issues_count", 0),
    }


def get_user_analytics(username):
    user = get_user(username)
    repos = get_user_repositories(username)
    original = [r for r in repos if not r.get("fork")]
    languages = calculate_language_frequency(original)
    return {
        "username": user["login"],
        "name": user.get("name"),
        "bio": user.get("bio"),
        "company": user.get("company"),
        "location": user.get("location"),
        "blog": user.get("blog"),
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "public_repos": user["public_repos"],
        "avatar_url": user["avatar_url"],
        "profile_url": user["html_url"],
        "created_at": user.get("created_at"),
        "total_stars": calculate_total_stars(repos),
        "total_forks": calculate_total_forks(repos),
        "languages": languages,
        "top_language": next(iter(languages), None),
        "top_repositories": [_repo_summary(r) for r in get_top_repos(repos)],
        "repositories_analyzed": len(repos),
        "original_repositories": len(original),
        "forked_repositories": len(repos) - len(original),
        "archived_repositories": sum(bool(r.get("archived")) for r in repos),
        "unclassified_repositories": sum(not r.get("language") for r in original),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "metric_notes": [
            "Totals cover public owned repositories, including forks and archived repositories.",
            "Languages count primary languages of non-fork repositories; they do not measure code volume or proficiency.",
            "Open issue counts include pull requests. Data may be cached for up to five minutes.",
            "GitHub pagination is not an atomic snapshot; concurrent account changes can affect results.",
        ],
    }


@cached(900)
def _contributions(username, year):
    now = datetime.now(timezone.utc)
    start = datetime(year, 1, 1, tzinfo=timezone.utc)
    end = min(datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc), now)
    query = """query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) { contributionsCollection(from: $from, to: $to) {
        contributionCalendar { totalContributions weeks { contributionDays { contributionCount date } } }
      } }
    }"""
    result = _request(
        "graphql",
        payload={
            "query": query,
            "variables": {
                "login": username,
                "from": start.isoformat(),
                "to": end.isoformat(),
            },
        },
    )
    if isinstance(result, dict) and any(
        e.get("type") == "RATE_LIMITED" for e in (result.get("errors") or []) if isinstance(e, dict)
    ):
        raise GitHubError(429, "GitHub contribution quota reached. Please retry later.", "60")
    if not isinstance(result, dict) or result.get("errors"):
        raise GitHubError(502, "GitHub could not provide contribution data. Please retry later.")
    try:
        calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        calendar = ContributionCalendar.model_validate(calendar).model_dump(mode="json")
    except (KeyError, TypeError, ValidationError) as exc:
        raise GitHubError(502, "GitHub returned incomplete contribution data.") from exc
    return {
        "calendar": calendar,
        "period_start": start.date().isoformat(),
        "period_end": end.date().isoformat(),
    }


def get_user_contribution_data(username, year=None):
    year = year or datetime.now(timezone.utc).year
    if year < 2008 or year > datetime.now(timezone.utc).year:
        raise GitHubError(422, "Choose a year between 2008 and the current year.")
    return _contributions(validate_username(username), year)


@cached(1800)
def get_trending_repositories():
    since = (datetime.now(timezone.utc).date() - timedelta(days=30)).isoformat()
    result = _request(
        "search/repositories",
        params={
            "q": f"stars:>1000 created:>{since}",
            "sort": "stars",
            "order": "desc",
            "per_page": 10,
        },
    )
    if (
        not isinstance(result, dict)
        or not isinstance(result.get("items"), list)
        or result.get("incomplete_results")
    ):
        raise GitHubError(502, "GitHub repository search is temporarily incomplete.")
    return [
        dict(_repo_summary(r), owner=r["owner"]["login"], avatar=r["owner"]["avatar_url"])
        for r in result["items"]
    ]


@cached(1800)
def get_trending_users():
    result = _request(
        "search/users",
        params={
            "q": "followers:>1000 type:user",
            "sort": "followers",
            "order": "desc",
            "per_page": 6,
        },
    )
    if (
        not isinstance(result, dict)
        or not isinstance(result.get("items"), list)
        or result.get("incomplete_results")
    ):
        raise GitHubError(502, "GitHub user search is temporarily incomplete.")
    return [
        {"username": u["login"], "avatar": u["avatar_url"], "profile_url": u["html_url"]}
        for u in result["items"]
    ]


@cached()
def _repo_insights(username, repo_name):
    repo = _request(f"repos/{username}/{repo_name}")
    _validate_repo(repo)
    return dict(
        _repo_summary(repo),
        watchers=repo.get("subscribers_count", 0),
        size=repo.get("size", 0),
        license=(repo.get("license") or {}).get("name"),
        created_at=repo.get("created_at"),
        updated_at=repo.get("updated_at"),
        default_branch=repo.get("default_branch"),
        is_fork=repo.get("fork", False),
        topics=repo.get("topics", []),
    )


def get_repo_insights(username, repo_name):
    username = validate_username(username)
    if not REPOSITORY.fullmatch(repo_name) or repo_name in (".", ".."):
        raise GitHubError(422, "Enter a valid repository name.")
    return _repo_insights(username, repo_name.lower())


def get_user_badges(username):
    user = get_user(username)
    repos = get_user_repositories(username)
    badges = []
    for condition, name, icon, desc in [
        (user.get("followers", 0) >= 100, "Community", "👥", "100+ followers"),
        (
            calculate_total_stars(repos) >= 100,
            "Starred projects",
            "⭐",
            "100+ stars across public repositories",
        ),
        (
            len([r for r in repos if not r.get("fork")]) >= 10,
            "Project builder",
            "📦",
            "10+ non-fork public repositories",
        ),
        (
            len(calculate_language_frequency([r for r in repos if not r.get("fork")])) >= 5,
            "Language variety",
            "🌍",
            "5+ primary repository languages",
        ),
    ]:
        if condition:
            badges.append({"name": name, "icon": icon, "desc": desc})
    return badges

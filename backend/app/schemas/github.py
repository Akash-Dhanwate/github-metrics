"""Public API contracts; nullable GitHub metadata stays nullable."""

from datetime import date as Date

from pydantic import BaseModel, Field


class UserResponse(BaseModel):
    username: str
    name: str | None = None
    followers: int
    following: int
    public_repos: int
    profile_url: str
    avatar: str


class RepositoryResponse(BaseModel):
    name: str
    description: str | None = None
    stars: int
    forks: int
    language: str | None = None
    url: str
    open_issues: int = 0
    owner: str | None = None
    avatar: str | None = None


class RepoInsightsResponse(RepositoryResponse):
    watchers: int
    size: int
    license: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    default_branch: str | None = None
    is_fork: bool
    topics: list[str]


class AnalyticsResponse(BaseModel):
    username: str
    name: str | None = None
    bio: str | None = None
    company: str | None = None
    location: str | None = None
    blog: str | None = None
    created_at: str | None = None
    followers: int
    following: int
    public_repos: int
    avatar_url: str
    profile_url: str
    total_stars: int
    total_forks: int
    languages: dict[str, int]
    top_language: str | None
    top_repositories: list[RepositoryResponse]
    repositories_analyzed: int
    original_repositories: int
    forked_repositories: int
    archived_repositories: int
    unclassified_repositories: int
    fetched_at: str
    metric_notes: list[str]


class ContributionDay(BaseModel):
    date: Date
    contributionCount: int = Field(ge=0, strict=True)


class ContributionWeek(BaseModel):
    contributionDays: list[ContributionDay]


class ContributionCalendar(BaseModel):
    totalContributions: int = Field(ge=0, strict=True)
    weeks: list[ContributionWeek]


class Badge(BaseModel):
    name: str
    icon: str
    desc: str


class ContributionsResponse(BaseModel):
    username: str
    calendar: ContributionCalendar
    period_start: str
    period_end: str
    badges: list[Badge]

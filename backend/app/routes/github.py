from app.schemas.github import (
    AnalyticsResponse,
    ContributionsResponse,
    RepoInsightsResponse,
    UserResponse,
)
from app.schemas.language import LanguageResponse
from app.services import github_service as service
from fastapi import APIRouter, Query

router = APIRouter()


@router.get("/github/{username}", response_model=UserResponse)
def get_github_user(username: str):
    data = service.get_user(username)
    return dict(
        username=data["login"],
        name=data.get("name"),
        followers=data["followers"],
        following=data["following"],
        public_repos=data["public_repos"],
        profile_url=data["html_url"],
        avatar=data["avatar_url"],
    )


@router.get("/github/{username}/repos")
def get_user_repos(username: str):
    repos = service.get_user_repositories(username)
    return {
        "username": username,
        "total_repositories": len(repos),
        "repositories": [
            dict(
                name=r["name"],
                stars=r["stargazers_count"],
                forks=r["forks_count"],
                language=r.get("language"),
                repo_url=r["html_url"],
            )
            for r in repos
        ],
    }


@router.get("/github/{username}/total-stars")
def get_total_stars(username: str):
    return {
        "username": username,
        "total_star": service.calculate_total_stars(service.get_user_repositories(username)),
    }


@router.get("/github/{username}/total-forks")
def get_total_forks(username: str):
    return {"total_forks": service.calculate_total_forks(service.get_user_repositories(username))}


@router.get("/languages/{username}", response_model=LanguageResponse)
def get_languages(username: str):
    repos = service.get_user_repositories(username)
    return {
        "languages": service.calculate_language_frequency([r for r in repos if not r.get("fork")])
    }


@router.get("/top_repositories/{username}")
def get_top_repositories(username: str):
    return {
        "top_repositories": [
            service._repo_summary(r)
            for r in service.get_top_repos(service.get_user_repositories(username))
        ]
    }


@router.get("/github-stats/{username}")
def get_github_stats(username: str):
    data = service.get_user_analytics(username)
    return {
        "username": data["username"],
        "total_repositories": data["repositories_analyzed"],
        "total_stars": data["total_stars"],
        "total_forks": data["total_forks"],
        "most_used_language": data["top_language"],
    }


@router.get("/github_analytics/{username}", response_model=AnalyticsResponse)
def github_analytics(username: str):
    return service.get_user_analytics(username)


@router.get("/github/{username}/contributions", response_model=ContributionsResponse)
def get_contributions(username: str, year: int | None = Query(default=None, ge=2008)):
    data = service.get_user_contribution_data(username, year)
    return dict(data, username=username, badges=service.get_user_badges(username))


@router.get("/trending/repositories")
def get_trending_repos():
    return {"repositories": service.get_trending_repositories()}


@router.get("/trending/users")
def get_trending_users_endpoint():
    return {"users": service.get_trending_users()}


@router.get("/repo/{username}/{repo_name}", response_model=RepoInsightsResponse)
def get_repo_details(username: str, repo_name: str):
    return service.get_repo_insights(username, repo_name)

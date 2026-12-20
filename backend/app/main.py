import logging
import os
from collections import OrderedDict, deque
from threading import Lock
from time import monotonic

from app.routes.github import router as github_router
from app.services.github_service import GitHubError
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
app = FastAPI(
    title="GitHub Metrics API",
    version="1.0.0",
    description="Public repository metrics with explicit definitions and collection times.",
)
_requests = OrderedDict()
_limit_lock = Lock()


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    # Per-process protection. Never trust an arbitrary X-Forwarded-For header.
    if (
        request.url.path not in ("/", "/health", "/docs", "/openapi.json", "/redoc")
        and request.method == "GET"
    ):
        identity = request.client.host if request.client else "unknown"
        now = monotonic()
        with _limit_lock:
            history = _requests.setdefault(identity, deque())
            _requests.move_to_end(identity)
            while history and history[0] <= now - 60:
                history.popleft()
            limited = len(history) >= int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
            if not limited:
                history.append(now)
            while len(_requests) > 10000:
                _requests.popitem(last=False)
        if limited:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please retry in a minute."},
                headers={"Retry-After": "60"},
            )
    return await call_next(request)


@app.exception_handler(GitHubError)
async def github_error_handler(request: Request, exc: GitHubError):
    headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after else None
    return JSONResponse(
        status_code=exc.status_code, content={"detail": exc.message}, headers=headers
    )


app.include_router(github_router)


@app.get("/")
def home():
    return {"message": "GitHub Metrics API", "docs": "/docs"}


@app.get("/health")
def health():
    """Process liveness only; this does not spend GitHub API quota."""
    return {"status": "ok"}


# CORS wraps rate-limit responses as well as route responses.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:3000,https://github-metrics.learnaids2025.workers.dev"
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Accept"],
    expose_headers=["Retry-After"],
)

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pytest
from app.services import github_service as service


@pytest.fixture(autouse=True)
def isolated_cache(monkeypatch):
    service._cache.clear()
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "10000")
    from app.main import _requests

    _requests.clear()

    # All tests must explicitly provide a mocked upstream response.
    def unexpected(*args, **kwargs):
        raise AssertionError("Unexpected live GitHub request")

    monkeypatch.setattr(service.requests, "request", unexpected)
    yield
    service._cache.clear()

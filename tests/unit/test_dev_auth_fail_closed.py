"""X-User-ID must be opt-in: a missing env var must not open production."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.core import auth
from app.core.config import Settings


def _settings(**kw) -> Settings:
    return Settings(
        mongodb_uri="mongodb://x",
        _env_file=None,
        **kw,
    )






@pytest.mark.asyncio
async def test_header_accepted_only_when_explicitly_enabled(monkeypatch):
    monkeypatch.setattr(auth, "get_settings", lambda: _settings(allow_dev_auth=True))
    user = await auth.get_authenticated_user(x_user_id="dev1", authorization=None)
    assert user.user_id == "dev1"


@pytest.mark.asyncio
async def test_header_rejected_in_production_even_if_enabled(monkeypatch):
    monkeypatch.setattr(
        auth, "get_settings",
        lambda: _settings(allow_dev_auth=True, environment="production"),
    )
    with pytest.raises(HTTPException):
        await auth.get_authenticated_user(x_user_id="dev1", authorization=None)


def test_rate_limiter_blocks_after_limit():
    from app.core.rate_limit import SlidingWindowLimiter

    lim = SlidingWindowLimiter()
    assert all(lim.check("u", 3) is None for _ in range(3))
    assert lim.check("u", 3) is not None
    assert lim.check("other", 3) is None
    assert lim.check("u", 0) is None  # 0 disables

@pytest.mark.asyncio
async def test_header_rejected_by_default(monkeypatch):
    monkeypatch.setattr(auth, "get_settings", lambda: _settings())

    with pytest.raises(HTTPException) as e:
        await auth.get_authenticated_user(
            x_user_id="victim",
            authorization=None,
        )

    assert e.value.status_code == 401

def test_cors_preflight_allows_react_dev_origin():
    from fastapi.testclient import TestClient

    from app.main import app

    # No lifespan (no Mongo needed): preflight is answered by the middleware.
    client = TestClient(app)
    r = client.options(
        "/api/v1/ai/chat/stream",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"

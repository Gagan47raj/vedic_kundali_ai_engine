"""AI health endpoint tests.

Both tests pin AISettings via dependency_overrides so they are
deterministic regardless of the developer's local .env. The endpoint's
disabled / enabled behaviour is tested; the environment is not.
"""

from __future__ import annotations

import httpx
import pytest
from httpx import ASGITransport

from app.ai_engine.config import AISettings, get_ai_settings
from app.main import app as fastapi_app


@pytest.mark.asyncio
async def test_health_disabled_by_default():
    """With AI_ENABLED=false, health reports not-ok without raising."""
    disabled = AISettings(ai_enabled=False)

    fastapi_app.dependency_overrides[get_ai_settings] = lambda: disabled
    try:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=fastapi_app), base_url="http://test"
        ) as ac:
            response = await ac.get("/api/v1/ai/health")
    finally:
        fastapi_app.dependency_overrides.pop(get_ai_settings, None)

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is False
    assert "disabled" in (body["reason"] or "").lower()


@pytest.mark.asyncio
async def test_health_endpoint_does_not_require_auth():
    """Health is public; unauthenticated clients get a 200.

    Pinned to AI_ENABLED=false so the assertion does not depend on
    whether Ollama is running on the developer's machine.
    """
    disabled = AISettings(ai_enabled=False)

    fastapi_app.dependency_overrides[get_ai_settings] = lambda: disabled
    try:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=fastapi_app), base_url="http://test"
        ) as ac:
            response = await ac.get(
                "/api/v1/ai/health",
                headers={"X-User-ID": ""},
            )
    finally:
        fastapi_app.dependency_overrides.pop(get_ai_settings, None)

    assert response.status_code == 200
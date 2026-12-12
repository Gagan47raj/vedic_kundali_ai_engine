"""Fixtures for chat endpoint tests.

The endpoint is exercised through httpx.AsyncClient against the real
FastAPI app, with two overrides:
- get_orchestrator is replaced by a fixture-bound Orchestrator that
  uses the Phase 2 fakes and a MockLLMProvider.
- get_authenticated_user is replaced to simulate a logged-in user.

No MongoDB and no Ollama.
"""

from __future__ import annotations

from datetime import datetime, timezone

import httpx
import pytest
from httpx import ASGITransport

from app.ai_engine.api.deps import get_orchestrator
from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.orchestration.orchestrator import Orchestrator
from app.core.auth import AuthenticatedUser, get_authenticated_user
from app.main import app as fastapi_app
from tests.ai_engine.orchestration.conftest import MockLLMProvider
from tests.ai_engine.tools.conftest import (
    AUTH_USER,
    FakeChartService,
    FakeDashaService,
    FakeProfileService,
    FakeTransitService,
    OTHER_PROFILE,
    OWNED_PROFILE,
)


@pytest.fixture
def fake_services():
    profile_service = FakeProfileService(
        {OWNED_PROFILE: AUTH_USER, OTHER_PROFILE: AUTH_USER}
    )
    return {
        "profile_service": profile_service,
        "chart_service": FakeChartService(profile_service),
        "dasha_service": FakeDashaService(profile_service),
        "transit_service": FakeTransitService(profile_service),
    }


@pytest.fixture
def mock_llm() -> MockLLMProvider:
    return MockLLMProvider(response_text="mock answer")


@pytest.fixture
def orchestrator(fake_services, mock_llm) -> Orchestrator:
    return Orchestrator(
        llm=mock_llm,
        context_builder=ContextBuilder(),
        chart_service=fake_services["chart_service"],
        dasha_service=fake_services["dasha_service"],
        transit_service=fake_services["transit_service"],
        profile_service=fake_services["profile_service"],
    )


@pytest.fixture
async def client(orchestrator):
    """httpx.AsyncClient bound to the real FastAPI app with overrides."""

    async def _override_orchestrator():
        return orchestrator

    async def _override_auth() -> AuthenticatedUser:
        return AuthenticatedUser(
            user_id=AUTH_USER, email=None, is_authenticated=True
        )

    fastapi_app.dependency_overrides[get_orchestrator] = _override_orchestrator
    fastapi_app.dependency_overrides[get_authenticated_user] = _override_auth

    transport = ASGITransport(app=fastapi_app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test"
    ) as ac:
        yield ac

    fastapi_app.dependency_overrides.clear()


@pytest.fixture
def owned_profile_id() -> str:
    return OWNED_PROFILE
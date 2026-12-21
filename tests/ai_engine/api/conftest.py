"""Fixtures for chat and conversation endpoint tests.

The auth override reads the X-User-ID header, defaulting to AUTH_USER.
This lets individual requests authenticate as OTHER_USER via a header,
without needing a second fixture or a global dependency_overrides swap.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Any

import httpx
import pytest
from fastapi import Header
from httpx import ASGITransport

from app.ai_engine.api.deps import (
    get_conversation_repository,
    get_orchestrator,
)
from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.memory.conversation_memory import ConversationMemory
from app.ai_engine.memory.conversation_models import (
    ConversationDocument,
    ConversationSummary,
)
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


class InMemoryConversationRepo:
    """In-memory stand-in for ConversationRepository."""

    def __init__(self) -> None:
        self.store: dict[str, ConversationDocument] = {}

    @staticmethod
    def generate_conversation_id() -> str:
        return f"conv_{secrets.token_urlsafe(16)}"

    @staticmethod
    def generate_message_id() -> str:
        return f"msg_{secrets.token_urlsafe(16)}"

    async def create(
        self, *, user_id: str, profile_id: str, title: str | None = None
    ) -> ConversationDocument:
        conv_id = self.generate_conversation_id()
        now = datetime.now(timezone.utc)
        doc = ConversationDocument(
            conversation_id=conv_id,
            user_id=user_id,
            profile_id=profile_id,
            title=title or "New conversation",
            messages=[],
            created_at=now,
            updated_at=now,
        )
        self.store[conv_id] = doc
        return doc

    async def find_by_id(
        self, *, conversation_id: str, user_id: str
    ) -> ConversationDocument | None:
        doc = self.store.get(conversation_id)
        if doc is None or doc.user_id != user_id:
            return None
        return doc

    async def append_message(
        self,
        *,
        conversation_id: str,
        user_id: str,
        message,
        max_messages: int = 40,
    ) -> ConversationDocument | None:
        doc = self.store.get(conversation_id)
        if doc is None or doc.user_id != user_id:
            return None
        doc.messages.append(message)
        doc.updated_at = datetime.now(timezone.utc)
        return doc

    async def update_title(
        self, *, conversation_id: str, user_id: str, title: str
    ) -> bool:
        doc = self.store.get(conversation_id)
        if doc is None or doc.user_id != user_id:
            return False
        doc.title = title
        doc.updated_at = datetime.now(timezone.utc)
        return True

    async def list_for_user(
        self, *, user_id: str, skip: int = 0, limit: int = 20
    ) -> tuple[int, list[ConversationSummary]]:
        items = [d for d in self.store.values() if d.user_id == user_id]
        items.sort(key=lambda d: d.updated_at, reverse=True)
        total = len(items)
        page = items[skip : skip + limit]
        return total, [
            ConversationSummary(
                conversation_id=d.conversation_id,
                profile_id=d.profile_id,
                title=d.title,
                message_count=len(d.messages),
                created_at=d.created_at,
                updated_at=d.updated_at,
            )
            for d in page
        ]

    async def delete(
        self, *, conversation_id: str, user_id: str
    ) -> bool:
        doc = self.store.get(conversation_id)
        if doc is None or doc.user_id != user_id:
            return False
        del self.store[conversation_id]
        return True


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
def conversation_repo() -> InMemoryConversationRepo:
    return InMemoryConversationRepo()


@pytest.fixture
def orchestrator(fake_services, mock_llm, conversation_repo) -> Orchestrator:
    memory = ConversationMemory(conversation_repo)
    return Orchestrator(
        llm=mock_llm,
        context_builder=ContextBuilder(),
        chart_service=fake_services["chart_service"],
        dasha_service=fake_services["dasha_service"],
        transit_service=fake_services["transit_service"],
        profile_service=fake_services["profile_service"],
        memory=memory,
    )


@pytest.fixture
async def client(orchestrator, conversation_repo):
    """Client with all overrides, auth driven by X-User-ID header."""

    async def _override_orchestrator():
        return orchestrator

    def _override_conversation_repo():
        return conversation_repo

    async def _override_auth(
        x_user_id: str | None = Header(default=None, alias="X-User-ID"),
    ) -> AuthenticatedUser:
        user = x_user_id or AUTH_USER
        return AuthenticatedUser(
            user_id=user, email=None, is_authenticated=True
        )

    fastapi_app.dependency_overrides[get_orchestrator] = _override_orchestrator
    fastapi_app.dependency_overrides[get_conversation_repository] = (
        _override_conversation_repo
    )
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


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    from app.core.rate_limit import limiter

    limiter.reset()
    yield
    limiter.reset()

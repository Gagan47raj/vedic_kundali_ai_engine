"""Fixtures for workflow_router and orchestrator tests.

Orchestrator tests use a MockLLMProvider (defined here, never shipped)
and fake services that reuse the Phase 2 fakes. The fakes return real
schema instances so Pydantic validation in the builder still runs.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

from app.ai_engine.llm.base import (
    LLMProvider,
    LLMProviderInfo,
    LLMResponse,
    Message,
)
from tests.ai_engine.tools.conftest import (
    AUTH_USER,
    FakeChartService,
    FakeCompatibilityService,
    FakeDashaService,
    FakeProfileService,
    FakeTransitService,
    OWNED_PROFILE,
    OTHER_PROFILE,
)


class MockLLMProvider(LLMProvider):
    """Deterministic LLM for orchestrator tests.

    Records every call. Returns a fixed response by default; tests can
    set `.response_text` or `.raise_exc` before invoking the orchestrator.
    """

    def __init__(self, response_text: str = "mock answer") -> None:
        self.response_text = response_text
        self.raise_exc: BaseException | None = None
        self.raise_after_chunks: int | None = None
        self.calls: list[dict[str, Any]] = []

    async def generate(
        self,
        *,
        messages: list[Message],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        self.calls.append(
            {
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        )
        if self.raise_exc is not None:
            raise self.raise_exc
        return LLMResponse(
            text=self.response_text,
            provider="mock",
            model="mock-model",
            duration_ms=0.0,
        )

    async def generate_stream(self, *, messages, temperature=None, max_tokens=None):
        self.calls.append({"messages": messages, "stream": True})
        if self.raise_exc is not None:
            raise self.raise_exc
        # Split the response into word-sized deltas to exercise the loop.
        for token in self.response_text.split():
            yield token + " "

    async def health_check(self) -> bool:
        return True

    def get_model_info(self) -> LLMProviderInfo:
        return LLMProviderInfo(
            provider="mock", model="mock-model", base_url="mock"
        )


@pytest.fixture
def llm() -> MockLLMProvider:
    return MockLLMProvider()


@pytest.fixture
def profile_service() -> FakeProfileService:
    return FakeProfileService(
        {OWNED_PROFILE: AUTH_USER, OTHER_PROFILE: AUTH_USER}
    )


@pytest.fixture
def chart_service(profile_service) -> FakeChartService:
    return FakeChartService(profile_service)


@pytest.fixture
def dasha_service(profile_service) -> FakeDashaService:
    return FakeDashaService(profile_service)


@pytest.fixture
def transit_service(profile_service) -> FakeTransitService:
    return FakeTransitService(profile_service)


@pytest.fixture
def compatibility_service(profile_service) -> FakeCompatibilityService:
    return FakeCompatibilityService(profile_service)


@pytest.fixture
def fixed_now() -> datetime:
    return datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc)
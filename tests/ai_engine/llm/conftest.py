"""Shared fixtures for LLM provider tests.

No network. httpx.AsyncClient is mocked at the transport layer via
httpx.MockTransport, which is the officially supported way to test
httpx-based code without a running server.
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from app.ai_engine.config import AISettings


@pytest.fixture
def ai_settings() -> AISettings:
    return AISettings(
        ai_enabled=True,
        ai_llm_provider="ollama",
        ollama_base_url="http://test-ollama:11434",
        ollama_model="mistral:latest",
        ai_temperature=0.3,
        ai_timeout_seconds=30,
        ai_max_context_tokens=8192,
    )


def make_httpx_mock(handler) -> httpx.AsyncClient:
    """Return an AsyncClient bound to a MockTransport.

    handler: (request: httpx.Request) -> httpx.Response
    """
    transport = httpx.MockTransport(handler)
    return httpx.AsyncClient(transport=transport)


@pytest.fixture
def install_httpx_client(monkeypatch):
    """Replace httpx.AsyncClient in ollama_provider with a mock-bound client.

    Usage:
        install_httpx_client(handler)
    The handler receives an httpx.Request and returns an httpx.Response.
    """

    def _install(handler):
        transport = httpx.MockTransport(handler)

        class _MockClient(httpx.AsyncClient):
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                kwargs.pop("timeout", None)
                super().__init__(transport=transport, timeout=None)

        monkeypatch.setattr(
            "app.ai_engine.llm.ollama_provider.httpx.AsyncClient",
            _MockClient,
        )

    return _install
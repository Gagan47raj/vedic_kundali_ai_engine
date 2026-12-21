"""Provider factory tests."""

from __future__ import annotations

import pytest

from app.ai_engine.config import AISettings
from app.ai_engine.exceptions import AIEngineError
from app.ai_engine.llm.ollama_provider import OllamaProvider
from app.ai_engine.llm.provider_factory import get_llm_provider


def test_factory_returns_ollama():
    settings = AISettings(
        ai_enabled=True,
        ai_llm_provider="ollama",
        ollama_base_url="http://localhost:11434",
        ollama_model="mistral:latest",
    )
    provider = get_llm_provider(settings)
    assert isinstance(provider, OllamaProvider)
    info = provider.get_model_info()
    assert info.provider == "ollama"
    assert info.model == "mistral:latest"


def test_factory_disabled_raises():
    settings = AISettings(ai_enabled=False)
    with pytest.raises(AIEngineError):
        get_llm_provider(settings)


def test_factory_unknown_provider_raises():
    settings = AISettings(
        ai_enabled=True,
        ai_llm_provider="openai",
    )
    with pytest.raises(AIEngineError):
        get_llm_provider(settings)

def test_factory_returns_gemini():
    settings = AISettings(
        ai_enabled=True,
        ai_llm_provider="gemini",
        gemini_api_key="test-key",
    )
    provider = get_llm_provider(settings)
    from app.ai_engine.llm.gemini_provider import GeminiProvider
    assert isinstance(provider, GeminiProvider)


def test_factory_gemini_without_key_raises():
    settings = AISettings(
        ai_enabled=True,
        ai_llm_provider="gemini",
        gemini_api_key="",
    )
    with pytest.raises(AIEngineError):
        get_llm_provider(settings)
"""GeminiProvider tests with mocked google-genai client."""

from __future__ import annotations

import pytest

from app.ai_engine.config import AISettings
from app.ai_engine.llm.gemini_provider import GeminiProvider


class _FakeUsage:
    prompt_token_count = 42
    candidates_token_count = 17


class _FakeResponse:
    def __init__(self, text: str):
        self.text = text
        self.usage_metadata = _FakeUsage()


class _FakeModels:
    def __init__(self, response_text: str):
        self._response_text = response_text
        self.generate_calls: list[dict] = []
        self.stream_calls: list[dict] = []

    def generate_content(self, *, model, contents, config=None):
        self.generate_calls.append(
            {"model": model, "contents": contents, "config": config}
        )
        return _FakeResponse(self._response_text)

    def generate_content_stream(self, *, model, contents, config=None):
        self.stream_calls.append(
            {"model": model, "contents": contents, "config": config}
        )
        for token in self._response_text.split():
            yield _FakeResponse(token + " ")


class _FakeClient:
    def __init__(self, response_text: str):
        self.models = _FakeModels(response_text)


@pytest.fixture
def gemini_settings() -> AISettings:
    return AISettings(
        ai_enabled=True,
        ai_llm_provider="gemini",
        gemini_api_key="test-key",
        gemini_model="gemini-2.5-flash",
        ai_temperature=0.3,
    )


@pytest.mark.asyncio
async def test_generate_returns_text(gemini_settings, monkeypatch):
    fake_client = _FakeClient("Saturn in your chart indicates discipline.")
    monkeypatch.setattr(
        "app.ai_engine.llm.gemini_provider.genai.Client",
        lambda **kwargs: fake_client,
    )
    provider = GeminiProvider(gemini_settings)
    result = await provider.generate(
        messages=[
            {"role": "system", "content": "You are an astrologer."},
            {"role": "user", "content": "Explain Saturn."},
        ]
    )
    assert result.text == "Saturn in your chart indicates discipline."
    assert result.provider == "gemini"
    assert result.model == "gemini-2.5-flash"
    assert len(fake_client.models.generate_calls) == 1
    call = fake_client.models.generate_calls[0]
    # System message must not appear in contents.
    roles = [c.role for c in call["contents"]]
    assert "system" not in roles
    # System instruction must be set on the config.
    assert call["config"].system_instruction == "You are an astrologer."


@pytest.mark.asyncio
async def test_generate_stream_yields_deltas(gemini_settings, monkeypatch):
    fake_client = _FakeClient("one two three")
    monkeypatch.setattr(
        "app.ai_engine.llm.gemini_provider.genai.Client",
        lambda **kwargs: fake_client,
    )
    provider = GeminiProvider(gemini_settings)
    chunks = [
        chunk
        async for chunk in provider.generate_stream(
            messages=[{"role": "user", "content": "hi"}]
        )
    ]
    assert "".join(chunks).strip() == "one two three"


@pytest.mark.asyncio
async def test_health_check_returns_true(gemini_settings, monkeypatch):
    fake_client = _FakeClient("ok")
    monkeypatch.setattr(
        "app.ai_engine.llm.gemini_provider.genai.Client",
        lambda **kwargs: fake_client,
    )
    provider = GeminiProvider(gemini_settings)
    assert await provider.health_check() is True
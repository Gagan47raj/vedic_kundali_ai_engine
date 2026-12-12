"""Live Ollama integration tests.

Run only with: pytest -m integration
Requires a running Ollama server with the configured model present.
"""

from __future__ import annotations

import pytest

from app.ai_engine.config import get_ai_settings
from app.ai_engine.llm.ollama_provider import OllamaProvider

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_live_health_check():
    provider = OllamaProvider(get_ai_settings())
    assert await provider.health_check() is True


@pytest.mark.asyncio
async def test_live_generate_returns_text():
    provider = OllamaProvider(get_ai_settings())
    result = await provider.generate(
        messages=[
            {
                "role": "user",
                "content": "Reply with exactly the word: hello",
            }
        ],
        temperature=0.0,
        max_tokens=20,
    )
    assert isinstance(result.text, str)
    assert len(result.text) > 0
    assert result.provider == "ollama"
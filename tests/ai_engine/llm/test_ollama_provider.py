"""OllamaProvider tests with a mocked HTTP transport."""

from __future__ import annotations

import json

import httpx
import pytest

from app.ai_engine.exceptions import (
    InvalidLLMResponseError,
    LLMTimeoutError,
    LLMUnavailableError,
)
from app.ai_engine.llm.ollama_provider import OllamaProvider


def _chat_response(content: str) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "model": "mistral:latest",
            "message": {"role": "assistant", "content": content},
            "done": True,
            "prompt_eval_count": 42,
            "eval_count": 17,
        },
    )


@pytest.mark.asyncio
async def test_generate_returns_text(ai_settings, install_httpx_client):
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = json.loads(request.content)
        return _chat_response("Saturn in your chart indicates discipline.")

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)

    result = await provider.generate(
        messages=[
            {"role": "system", "content": "You are an astrologer."},
            {"role": "user", "content": "Explain Saturn."},
        ]
    )

    assert result.text == "Saturn in your chart indicates discipline."
    assert result.provider == "ollama"
    assert result.model == "mistral:latest"
    assert result.prompt_tokens == 42
    assert result.completion_tokens == 17
    assert seen["url"].endswith("/api/chat")
    assert seen["body"]["model"] == "mistral:latest"
    assert seen["body"]["stream"] is False
    assert seen["body"]["options"]["temperature"] == 0.3


@pytest.mark.asyncio
async def test_generate_temperature_override(ai_settings, install_httpx_client):
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content)
        return _chat_response("ok")

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)
    await provider.generate(
        messages=[{"role": "user", "content": "hi"}],
        temperature=0.9,
    )
    assert seen["body"]["options"]["temperature"] == 0.9


@pytest.mark.asyncio
async def test_generate_timeout(ai_settings, install_httpx_client):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("simulated timeout")

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)
    with pytest.raises(LLMTimeoutError):
        await provider.generate(messages=[{"role": "user", "content": "hi"}])


@pytest.mark.asyncio
async def test_generate_unreachable(ai_settings, install_httpx_client):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)
    with pytest.raises(LLMUnavailableError):
        await provider.generate(messages=[{"role": "user", "content": "hi"}])


@pytest.mark.asyncio
async def test_generate_http_500(ai_settings, install_httpx_client):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)
    with pytest.raises(LLMUnavailableError):
        await provider.generate(messages=[{"role": "user", "content": "hi"}])


@pytest.mark.asyncio
async def test_generate_invalid_json(ai_settings, install_httpx_client):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not json")

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)
    with pytest.raises(InvalidLLMResponseError):
        await provider.generate(messages=[{"role": "user", "content": "hi"}])


@pytest.mark.asyncio
async def test_generate_empty_content(ai_settings, install_httpx_client):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "mistral:latest",
                "message": {"role": "assistant", "content": ""},
                "done": True,
            },
        )

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)
    with pytest.raises(InvalidLLMResponseError):
        await provider.generate(messages=[{"role": "user", "content": "hi"}])


@pytest.mark.asyncio
async def test_generate_accepts_legacy_response_field(
    ai_settings, install_httpx_client
):
    """Older Ollama /api/generate returns {"response": "..."}."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"response": "legacy-format output", "done": True},
        )

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)
    result = await provider.generate(
        messages=[{"role": "user", "content": "hi"}]
    )
    assert result.text == "legacy-format output"


@pytest.mark.asyncio
async def test_health_check_ok(ai_settings, install_httpx_client):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"models": []})

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)
    assert await provider.health_check() is True


@pytest.mark.asyncio
async def test_health_check_failure_does_not_raise(
    ai_settings, install_httpx_client
):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)
    assert await provider.health_check() is False


@pytest.mark.asyncio
async def test_generate_stream_yields_deltas(
    ai_settings, install_httpx_client
):
    """Stream mode receives newline-delimited JSON chunks."""

    lines = [
        json.dumps({"message": {"content": "Saturn "}, "done": False}),
        json.dumps({"message": {"content": "in "}, "done": False}),
        json.dumps({"message": {"content": "Scorpio."}, "done": False}),
        json.dumps({"message": {"content": ""}, "done": True}),
    ]
    body = "\n".join(lines).encode("utf-8")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=body)

    install_httpx_client(handler)
    provider = OllamaProvider(ai_settings)
    chunks = [
        chunk
        async for chunk in provider.generate_stream(
            messages=[{"role": "user", "content": "hi"}]
        )
    ]
    assert chunks == ["Saturn ", "in ", "Scorpio."]
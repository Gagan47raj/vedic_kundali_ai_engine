"""Streaming endpoint tests.

The endpoint is tested via httpx.AsyncClient, which for SSE responses
returns the raw byte stream. We parse it line by line and assert the
sequence of events: one start, N deltas, one done, then [DONE].
"""

from __future__ import annotations

import json

import pytest


async def _collect_sse(response) -> list[dict | str]:
    """Parse the SSE byte stream into a list of event payloads.

    Each event is either a dict (parsed JSON) or the literal '[DONE]'.
    """
    events: list[dict | str] = []
    buffer = ""
    async for chunk in response.aiter_text():
        buffer += chunk
        while "\n\n" in buffer:
            event, buffer = buffer.split("\n\n", 1)
            for line in event.splitlines():
                if not line.startswith("data: "):
                    continue
                payload = line[len("data: "):]
                if payload == "[DONE]":
                    events.append("[DONE]")
                else:
                    events.append(json.loads(payload))
    return events


@pytest.mark.asyncio
async def test_stream_general_question(client, owned_profile_id, mock_llm):
    mock_llm.response_text = "Your chart is varied."
    response = await client.post(
        "/api/v1/ai/chat/stream",
        json={
            "profile_id": owned_profile_id,
            "message": "Tell me about my chart",
        },
    )
    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]

    events = await _collect_sse(response)
    # First event: start with conversation_id and message_id.
    assert events[0]["type"] == "start"
    conv_id = events[0]["conversation_id"]
    assert conv_id == "" or conv_id.startswith("conv_")
    assert events[0]["message_id"].startswith("msg_")
    assert events[0]["intent"] == "general_question"
    # Last event: [DONE].
    assert events[-1] == "[DONE]"
    # Second-to-last: done with metadata.
    assert events[-2]["type"] == "done"
    assert events[-2]["language"] == "en"
    # Middle events: deltas whose concatenation equals the answer.
    deltas = [e["content"] for e in events if isinstance(e, dict) and e["type"] == "delta"]
    assert len(deltas) >= 2  # "Your", "chart", "is", "varied." → multiple
    assert "".join(deltas).strip() == "Your chart is varied."


@pytest.mark.asyncio
async def test_stream_dasha_question(client, owned_profile_id, mock_llm):
    mock_llm.response_text = "You are in Jupiter Mahadasha."
    response = await client.post(
        "/api/v1/ai/chat/stream",
        json={
            "profile_id": owned_profile_id,
            "message": "What is happening in my current Mahadasha?",
        },
    )
    events = await _collect_sse(response)
    assert events[0]["type"] == "start"
    assert events[0]["intent"] == "dasha_analysis"
    done = next(e for e in events if isinstance(e, dict) and e["type"] == "done")
    assert "D1" in done["data_used"]
    assert "ACTIVE_DASHA" in done["data_used"]


@pytest.mark.asyncio
async def test_stream_message_too_long_rejected(client, owned_profile_id):
    response = await client.post(
        "/api/v1/ai/chat/stream",
        json={"profile_id": owned_profile_id, "message": "x" * 5000},
    )
    # Schema-level max_length rejects at 422 before the endpoint runs.
    assert response.status_code == 422

@pytest.mark.asyncio
async def test_stream_unknown_profile_is_a_real_404_not_a_broken_stream(client):
    """Preparation runs before streaming starts, so errors are normal JSON."""
    response = await client.post(
        "/api/v1/ai/chat/stream",
        json={"profile_id": "prof_does_not_exist", "message": "hello"},
    )
    assert response.status_code == 404
    assert "text/event-stream" not in response.headers["content-type"]
    assert response.json()["error"]["code"] == "UNAUTHORIZED_PROFILE"


@pytest.mark.asyncio
async def test_chat_rate_limit_returns_429(client, owned_profile_id, monkeypatch):
    from app.core import rate_limit

    monkeypatch.setattr(
        rate_limit, "get_settings",
        lambda: type("S", (), {"ai_rate_limit_per_minute": 2})(),
    )
    body = {"profile_id": owned_profile_id, "message": "Tell me about my chart"}
    codes = [
        (await client.post("/api/v1/ai/chat", json=body)).status_code
        for _ in range(3)
    ]
    assert codes == [200, 200, 429]

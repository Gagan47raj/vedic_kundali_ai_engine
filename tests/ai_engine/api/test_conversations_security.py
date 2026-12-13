"""Cross-user isolation tests for conversation endpoints.

The client fixture authenticates as AUTH_USER by default. Individual
requests can set X-User-ID to authenticate as another user, without
swapping the global dependency override (which would break the primary
client's auth for the duration of the test).
"""

from __future__ import annotations

import pytest

from tests.ai_engine.tools.conftest import OTHER_USER


OTHER_HEADERS = {"X-User-ID": OTHER_USER}


@pytest.mark.asyncio
async def test_other_user_cannot_read_conversation(
    client, owned_profile_id, mock_llm
):
    """User A creates a conversation; user B cannot read it."""
    mock_llm.response_text = "answer"
    chat = await client.post(
        "/api/v1/ai/chat",
        json={"profile_id": owned_profile_id, "message": "my q"},
    )
    assert chat.status_code == 200, chat.text
    conv_id = chat.json()["conversation_id"]

    response = await client.get(
        f"/api/v1/ai/conversations/{conv_id}",
        headers=OTHER_HEADERS,
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_other_user_cannot_delete_conversation(
    client, owned_profile_id, mock_llm
):
    mock_llm.response_text = "answer"
    chat = await client.post(
        "/api/v1/ai/chat",
        json={"profile_id": owned_profile_id, "message": "q"},
    )
    assert chat.status_code == 200, chat.text
    conv_id = chat.json()["conversation_id"]

    response = await client.delete(
        f"/api/v1/ai/conversations/{conv_id}",
        headers=OTHER_HEADERS,
    )
    assert response.status_code == 404

    still_there = await client.get(f"/api/v1/ai/conversations/{conv_id}")
    assert still_there.status_code == 200


@pytest.mark.asyncio
async def test_other_user_list_is_empty(client):
    response = await client.get(
        "/api/v1/ai/conversations",
        headers=OTHER_HEADERS,
    )
    body = response.json()
    assert body["total"] == 0
    assert body["items"] == []
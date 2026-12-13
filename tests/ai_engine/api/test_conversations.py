"""Conversation browsing endpoint tests."""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_list_empty(client):
    response = await client.get("/api/v1/ai/conversations")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["items"] == []
    assert body["skip"] == 0
    assert body["limit"] == 20


@pytest.mark.asyncio
async def test_list_after_chat(client, owned_profile_id, mock_llm):
    mock_llm.response_text = "first"
    chat = await client.post(
        "/api/v1/ai/chat",
        json={"profile_id": owned_profile_id, "message": "Hello"},
    )
    assert chat.status_code == 200
    conv_id = chat.json()["conversation_id"]

    response = await client.get("/api/v1/ai/conversations")
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["conversation_id"] == conv_id
    assert body["items"][0]["message_count"] == 2


@pytest.mark.asyncio
async def test_get_conversation_detail(client, owned_profile_id, mock_llm):
    mock_llm.response_text = "hello back"
    chat = await client.post(
        "/api/v1/ai/chat",
        json={"profile_id": owned_profile_id, "message": "Hi there"},
    )
    conv_id = chat.json()["conversation_id"]

    response = await client.get(f"/api/v1/ai/conversations/{conv_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["conversation_id"] == conv_id
    assert len(body["messages"]) == 2
    assert body["messages"][0]["role"] == "user"
    assert body["messages"][1]["role"] == "assistant"


@pytest.mark.asyncio
async def test_get_conversation_not_found(client):
    response = await client.get("/api/v1/ai/conversations/conv_nonexistent")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "UNAUTHORIZED_PROFILE"


@pytest.mark.asyncio
async def test_delete_conversation(client, owned_profile_id, mock_llm):
    mock_llm.response_text = "x"
    chat = await client.post(
        "/api/v1/ai/chat",
        json={"profile_id": owned_profile_id, "message": "Bye"},
    )
    conv_id = chat.json()["conversation_id"]

    delete = await client.delete(f"/api/v1/ai/conversations/{conv_id}")
    assert delete.status_code == 204

    gone = await client.get(f"/api/v1/ai/conversations/{conv_id}")
    assert gone.status_code == 404


@pytest.mark.asyncio
async def test_delete_nonexistent_returns_404(client):
    response = await client.delete("/api/v1/ai/conversations/conv_nope")
    assert response.status_code == 404
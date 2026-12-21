"""Pydantic models for conversation storage.

Documents and messages live in MongoDB as plain dicts; these models are
the validation layer between repository and API. The `to_doc` / `from_doc`
methods are the boundary.

Design:
- One document per conversation, with messages embedded. This is simple
  and matches the likely access pattern (read entire conversation for a
  follow-up, or list summary rows). Embedding works because a
  conversation is bounded (sliding window applied at append time).
- `messages` is capped at ai_max_context_tokens worth of turns; older
  turns are dropped with a marker. Phase 7 can introduce summarization.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


MessageRole = Literal["user", "assistant"]


class MessageDocument(BaseModel):
    """One message inside a conversation."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    role: MessageRole
    content: str
    language: str
    created_at: datetime
    # Optional metadata for observability, never shown to the LLM.
    intent: str | None = None
    data_used: list[str] = Field(default_factory=list)
    # Cited classical-text passages (assistant messages only), so the
    # frontend can re-render citations when it reloads a conversation.
    sources: list[dict] = Field(default_factory=list)


class ConversationDocument(BaseModel):
    """One conversation. The user's profile is fixed for the conversation."""

    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    user_id: str
    profile_id: str
    title: str = "New conversation"
    messages: list[MessageDocument] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ConversationSummary(BaseModel):
    """Row-shape used by the list endpoint. Does not include messages."""

    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    profile_id: str
    title: str
    message_count: int
    created_at: datetime
    updated_at: datetime
"""Response schemas for the AI conversation browsing endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.ai_engine.schemas.chat import SourceRef


class MessageResponse(BaseModel):
    """One message in a conversation, as returned by the API."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    role: str
    content: str
    language: str
    intent: str | None = None
    data_used: list[str] = Field(default_factory=list)
    sources: list[SourceRef] = Field(default_factory=list)
    created_at: datetime


class ConversationSummaryResponse(BaseModel):
    """Row shape for the conversation list endpoint."""

    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    profile_id: str
    title: str
    message_count: int
    created_at: datetime
    updated_at: datetime


class ConversationListResponse(BaseModel):
    """Paginated list of the caller's conversations."""

    model_config = ConfigDict(extra="forbid")

    total: int
    skip: int
    limit: int
    items: list[ConversationSummaryResponse]


class ConversationDetailResponse(BaseModel):
    """Full conversation with all messages."""

    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    profile_id: str
    title: str
    messages: list[MessageResponse]
    created_at: datetime
    updated_at: datetime
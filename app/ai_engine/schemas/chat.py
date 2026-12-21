"""Request and response schemas for POST /api/v1/ai/chat.

Request body follows Section 14 of the design spec, adapted to the
project's existing Pydantic v2 conventions (ConfigDict, extra="forbid").

The response is the JSON shape the frontend will consume. `conversation_id`
and `message_id` are generated in Phase 4 when conversation memory is
added; in Phase 3 they are still returned so the frontend contract is
stable from day one.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatRequest(BaseModel):
    """One user turn.

    profile_id is required. conversation_id may be None for a new
    conversation (Phase 4 will persist across turns).
    language defaults to "auto" (detect from the question).
    """

    model_config = ConfigDict(extra="forbid")

    profile_id: str = Field(
        min_length=1,
        max_length=128,
        description="The profile to interpret. Must belong to the authenticated user.",
    )
    message: str = Field(
        min_length=1,
        max_length=4000,
        description="The user's natural-language question.",
    )
    conversation_id: str | None = Field(
        default=None,
        description="Existing conversation ID for follow-up questions, or None.",
    )
    language: str = Field(
        default="auto",
        pattern="^(auto|en|hi|hinglish)$",
        description="Response language, or 'auto' to detect from the message.",
    )
    focus_context: dict[str, Any] | None = Field(
        default=None,
        description=(
            "Optional small JSON snippet from one interpretation-panel card "
            "('Ask AI deeper'). When present the prompt carries only this "
            "snippet plus the ascendant, which keeps the answer fast."
        ),
    )

    @field_validator("focus_context")
    @classmethod
    def _focus_context_small(cls, value):
        if value is not None and len(json.dumps(value, default=str)) > 2500:
            raise ValueError("focus_context is too large (max 2500 characters).")
        return value


class SourceRef(BaseModel):
    """One classical-text passage the answer cites.

    `id` is the [n] marker used inside the answer text, so the frontend can
    turn "[2]" into a link / popover. `label` is ready to display.
    """

    model_config = ConfigDict(extra="ignore")

    id: int | None = None
    title: str = ""
    source: str = ""
    chapter: str | None = None
    chapter_title: str | None = None
    sloka: str | None = None
    page: int | None = None
    kind: str | None = None
    score: float | None = None
    label: str = ""
    snippet: str = ""
    cited: bool = True


class DataUsedRef(BaseModel):
    """One data source that contributed to the answer.

    Kept structured (rather than a bare list of strings) so future
    sources can carry timestamps or versions without a schema change.
    """

    model_config = ConfigDict(extra="forbid")

    source: str = Field(description="e.g. 'D1', 'ACTIVE_DASHA', 'TRANSIT_HOUSES'.")


class ToolCallSummary(BaseModel):
    """One tool invocation summary for observability (Section 16).

    Does not include tool arguments — those may contain profile IDs.
    """

    model_config = ConfigDict(extra="forbid")

    tool: str
    duration_ms: float
    succeeded: bool


class ChatResponse(BaseModel):
    """One assistant turn.

    Fields match Section 14. `sources` is empty in Phase 3 (RAG is
    Phase 5) but is typed as a list of dicts so sources can carry
    structured metadata later without a schema change.
    """

    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    message_id: str
    answer: str
    language: str
    sources: list[SourceRef] = Field(default_factory=list)
    data_used: list[DataUsedRef] = Field(default_factory=list)
    tool_calls: list[ToolCallSummary] = Field(default_factory=list)
    intent: str
    generated_at: datetime
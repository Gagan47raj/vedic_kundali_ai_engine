"""SSE event schemas for the streaming chat endpoint.

The stream is a sequence of newline-delimited JSON events, each
prefixed with `data: ` and terminated with a blank line. The final
event is the literal `[DONE]` marker (not JSON).

Event types:
- start: emitted first. Carries conversation_id and message_id so the
  frontend can persist state before tokens arrive.
- delta: one per chunk of generated text. `content` is the piece.
- done: emitted last. Carries the final metadata (intent, data_used,
  tool_calls) so the frontend can render sources without a second
  request.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StartEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["start"] = "start"
    conversation_id: str
    message_id: str
    intent: str


class DeltaEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["delta"] = "delta"
    content: str


class ErrorEvent(BaseModel):
    """Emitted instead of `done` when generation fails after the stream
    has started (HTTP status is already 200 by then). Nothing is saved."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["error"] = "error"
    code: str
    message: str


class DoneEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["done"] = "done"
    data_used: list[str]
    tool_calls: list[dict]
    language: str
    sources: list[dict] = Field(default_factory=list)
    message_id: str | None = None
"""LLM provider interface.

All concrete providers (Ollama today; cloud providers later) implement
this ABC. The orchestrator depends only on this interface, so swapping
providers is a config change, not a code change.

Types are kept intentionally simple so providers can be added without
touching the orchestrator.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator, Literal, TypedDict


class Message(TypedDict):
    """One chat turn. Role is 'system' | 'user' | 'assistant'."""

    role: Literal["system", "user", "assistant"]
    content: str


@dataclass(frozen=True)
class LLMProviderInfo:
    """Static provider metadata for logging and health output."""

    provider: str
    model: str
    base_url: str


@dataclass(frozen=True)
class LLMResponse:
    """A single non-streaming generation result."""

    text: str
    provider: str
    model: str
    duration_ms: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    raw: dict = field(default_factory=dict)


class LLMProvider(ABC):
    """Abstract LLM provider.

    Contract:
    - generate() must return a non-empty string on success, or raise one
      of AIEngineError's subclasses (LLMUnavailableError / LLMTimeoutError /
      InvalidLLMResponseError). It must not return None.
    - generate_stream() yields text deltas as they arrive; the final
      chunk may be empty and is used only as an end-of-stream marker.
    - health_check() must never raise; it returns True iff the provider
      is reachable and ready.
    """

    @abstractmethod
    async def generate(
        self,
        *,
        messages: list[Message],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        ...

    @abstractmethod
    async def generate_stream(
        self,
        *,
        messages: list[Message],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        ...

    @abstractmethod
    def get_model_info(self) -> LLMProviderInfo:
        ...
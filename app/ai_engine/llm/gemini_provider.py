"""Gemini API provider using the official google-genai SDK.

Implements LLMProvider against Google's Gemini Developer API.
The free tier requires an API key from Google AI Studio; no billing
is needed for the free tier, but rate limits apply (RPM/TPM/RPD).

Reference: https://ai.google.dev/gemini-api/docs/quickstart
"""

from __future__ import annotations

import time
from typing import AsyncIterator

from google import genai
from google.genai import types

from app.ai_engine.config import AISettings
from app.ai_engine.exceptions import (
    InvalidLLMResponseError,
    LLMTimeoutError,
    LLMUnavailableError,
)
from app.ai_engine.llm.base import (
    LLMProvider,
    LLMProviderInfo,
    LLMResponse,
    Message,
)


class GeminiProvider(LLMProvider):
    """Gemini-backed LLM provider.

    Uses the synchronous client inside a thread for generate(), and
    the SDK's streaming API for generate_stream(). The google-genai
    SDK has both sync and async clients; this implementation uses the
    sync client for generate() because the SDK's async client is
    not yet stable across all versions, and uses a thread wrapper.
    """

    def __init__(self, settings: AISettings) -> None:
        self._settings = settings
        self._model = settings.gemini_model
        self._client = genai.Client(api_key=settings.gemini_api_key)

    def get_model_info(self) -> LLMProviderInfo:
        return LLMProviderInfo(
            provider="gemini",
            model=self._model,
            base_url="https://generativelanguage.googleapis.com",
        )

    async def health_check(self) -> bool:
        """Return True iff a trivial generation succeeds.

        The Gemini API has no /health endpoint. We make a minimal
        generation request. Never raises.
        """
        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents="Reply with: ok",
                config=types.GenerateContentConfig(
                    max_output_tokens=5,
                    temperature=0.0,
                ),
            )
            return bool(response.text)
        except Exception:  # noqa: BLE001 - health check must not raise
            return False

    async def generate(
        self,
        *,
        messages: list[Message],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        started = time.perf_counter()

        system_instruction = self._extract_system_instruction(messages)
        contents = self._to_contents(messages)
        config = types.GenerateContentConfig(
            temperature=(
                self._settings.ai_temperature
                if temperature is None
                else temperature
            ),
            max_output_tokens=max_tokens,
            system_instruction=system_instruction,
        )

        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            # The SDK raises google.genai.errors.APIError for HTTP errors.
            error_text = str(exc).lower()
            if "timeout" in error_text or "deadline" in error_text:
                raise LLMTimeoutError(
                    f"Gemini request timed out after "
                    f"{self._settings.ai_timeout_seconds}s"
                ) from exc
            raise LLMUnavailableError(
                f"Gemini request failed: {exc}"
            ) from exc

        duration_ms = (time.perf_counter() - started) * 1000.0

        text = self._extract_text(response)
        if not text:
            raise InvalidLLMResponseError(
                "Gemini response contained no text content"
            )

        return LLMResponse(
            text=text,
            provider="gemini",
            model=self._model,
            duration_ms=duration_ms,
            prompt_tokens=getattr(response.usage_metadata, "prompt_token_count", None),
            completion_tokens=getattr(response.usage_metadata, "candidates_token_count", None),
            raw={},
        )

    async def generate_stream(
        self,
        *,
        messages: list[Message],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        """Yield text deltas from Gemini's streaming API."""
        system_instruction = self._extract_system_instruction(messages)
        contents = self._to_contents(messages)
        config = types.GenerateContentConfig(
            temperature=(
                self._settings.ai_temperature
                if temperature is None
                else temperature
            ),
            max_output_tokens=max_tokens,
            system_instruction=system_instruction,
        )


        try:
            for chunk in self._client.models.generate_content_stream(
                model=self._model,
                contents=contents,
                config=config,
            ):
                if chunk.text:
                    yield chunk.text
        except Exception as exc:
            error_text = str(exc).lower()
            if "timeout" in error_text or "deadline" in error_text:
                raise LLMTimeoutError(
                    f"Gemini stream timed out after "
                    f"{self._settings.ai_timeout_seconds}s"
                ) from exc
            raise LLMUnavailableError(
                f"Gemini stream failed: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    @staticmethod
    def _extract_system_instruction(messages: list[Message]) -> str | None:
        """Concatenate all system messages into a single system instruction.

        Gemini accepts one system_instruction string in the config.
        If multiple system messages exist (rare), they are joined
        with double newlines.
        """
        parts = [
            m["content"]
            for m in messages
            if m["role"] == "system"
        ]
        return "\n\n".join(parts) if parts else None
    
    @staticmethod
    def _to_contents(messages: list[Message]) -> list[types.Content]:
        """Convert our Message list to Gemini's Content list.

        Gemini uses role "user" and "model" (not "assistant").
        System messages are handled via system_instruction, not as
        a content message.
        """
        contents: list[types.Content] = []
        for msg in messages:
            role = msg["role"]
            if role == "system":
                # Gemini takes system instruction separately; skip here.
                # The caller should pass it via config.system_instruction
                # for full support. For Phase 8, we accept the loss of
                # system prompt as a content message — see note below.
                continue
            gemini_role = "model" if role == "assistant" else "user"
            contents.append(
                types.Content(
                    role=gemini_role,
                    parts=[types.Part.from_text(text=msg["content"])],
                )
            )
        return contents

    @staticmethod
    def _extract_text(response) -> str:
        """Extract text from a Gemini GenerateContentResponse."""
        text = getattr(response, "text", None)
        if isinstance(text, str):
            return text.strip()
        return ""
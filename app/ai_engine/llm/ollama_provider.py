"""Ollama HTTP provider.

Uses the local Ollama server's /api/generate endpoint. No third-party
Ollama SDK is required — plain httpx keeps the dependency surface small
and matches the project's preference for direct HTTP where practical.

Reference: https://github.com/ollama/ollama/blob/main/docs/api.md
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from typing import AsyncIterator

import httpx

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


class OllamaProvider(LLMProvider):
    """Ollama-backed LLM provider."""

    def __init__(self, settings: AISettings) -> None:
        self._settings = settings
        self._base_url = settings.ollama_base_url.rstrip("/")
        self._model = settings.ollama_model

    def get_model_info(self) -> LLMProviderInfo:
        return LLMProviderInfo(
            provider="ollama",
            model=self._model,
            base_url=self._base_url,
        )

    async def health_check(self) -> bool:
        """Return True iff the Ollama server responds to /api/tags.

        Never raises.
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self._base_url}/api/tags")
                return response.status_code == 200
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
        payload: dict = {
            "model": self._model,
            "messages": messages,
            "stream": False,
            "keep_alive": self._settings.ollama_keep_alive,
            "options": {
                "temperature": (
                    self._settings.ai_temperature
                    if temperature is None
                    else temperature
                ),
                # Without num_ctx Ollama silently uses its small default
                # and truncates the prompt (system rules + citation
                # instructions are at the start and get cut first).
                "num_ctx": self._settings.ai_max_context_tokens,
            },
        }
        payload["options"]["num_predict"] = (
            max_tokens
            if max_tokens is not None
            else self._settings.ai_max_output_tokens
        )

        try:
            async with httpx.AsyncClient(
                timeout=float(self._settings.ai_timeout_seconds)
            ) as client:
                response = await client.post(
                    f"{self._base_url}/api/chat", json=payload
                )
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(
                f"Ollama request timed out after "
                f"{self._settings.ai_timeout_seconds}s"
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMUnavailableError(
                f"Ollama server unreachable at {self._base_url}: {exc}"
            ) from exc

        duration_ms = (time.perf_counter() - started) * 1000.0

        if response.status_code != 200:
            # Do not leak the full error body to the client; log server-side.
            raise LLMUnavailableError(
                f"Ollama returned HTTP {response.status_code} "
                f"from /api/chat"
            )

        try:
            body = response.json()
        except json.JSONDecodeError as exc:
            raise InvalidLLMResponseError(
                "Ollama returned non-JSON response"
            ) from exc

        text = self._extract_message_text(body)
        if not text:
            raise InvalidLLMResponseError(
                "Ollama response contained no message content"
            )

        return LLMResponse(
            text=text,
            provider="ollama",
            model=self._model,
            duration_ms=duration_ms,
            prompt_tokens=body.get("prompt_eval_count"),
            completion_tokens=body.get("eval_count"),
            raw=body,
        )

    async def generate_stream(
        self,
        *,
        messages: list[Message],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        """Yield token deltas from Ollama's streaming endpoint.

        Ollama emits newline-delimited JSON when stream=True. Each line
        has {"message": {"content": "..."}, "done": false} until a final
        {"done": true}. We yield only the content deltas.
        """
        payload: dict = {
            "model": self._model,
            "messages": messages,
            "stream": True,
            "keep_alive": self._settings.ollama_keep_alive,
            "options": {
                "temperature": (
                    self._settings.ai_temperature
                    if temperature is None
                    else temperature
                ),
                "num_ctx": self._settings.ai_max_context_tokens,
            },
        }
        payload["options"]["num_predict"] = (
            max_tokens
            if max_tokens is not None
            else self._settings.ai_max_output_tokens
        )

        try:
            async with httpx.AsyncClient(
                timeout=float(self._settings.ai_timeout_seconds)
            ) as client:
                async with client.stream(
                    "POST", f"{self._base_url}/api/chat", json=payload
                ) as response:
                    if response.status_code != 200:
                        raise LLMUnavailableError(
                            f"Ollama returned HTTP {response.status_code} "
                            f"from /api/chat (stream)"
                        )
                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        try:
                            chunk = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        content = (
                            chunk.get("message", {}).get("content", "")
                        )
                        if content:
                            yield content
                        if chunk.get("done"):
                            return
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(
                f"Ollama stream timed out after "
                f"{self._settings.ai_timeout_seconds}s"
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMUnavailableError(
                f"Ollama stream failed: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_message_text(body: dict) -> str:
        """Pull assistant text from an /api/chat response body.

        The non-streaming /api/chat response shape is:
            {"message": {"role": "assistant", "content": "..."}, ...}
        Older /api/generate returns {"response": "..."}; we accept both
        to be resilient across Ollama versions.
        """
        message = body.get("message")
        if isinstance(message, dict):
            content = message.get("content")
            if isinstance(content, str):
                return content.strip()
        response = body.get("response")
        if isinstance(response, str):
            return response.strip()
        return ""
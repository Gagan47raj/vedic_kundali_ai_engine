"""Ollama-based embeddings using nomic-embed-text.

The embedder is intentionally simple: it POSTs to Ollama's /api/embeddings
endpoint and returns a list[float]. No sentence-transformers dependency.
"""

from __future__ import annotations

import httpx

from app.ai_engine.config import AISettings, get_ai_settings
from app.ai_engine.exceptions import (
    InvalidLLMResponseError,
    LLMTimeoutError,
    LLMUnavailableError,
)


class OllamaEmbedder:
    def __init__(self, settings: AISettings | None = None) -> None:
        self._settings = settings or get_ai_settings()
        self._base_url = self._settings.ollama_base_url.rstrip("/")
        self._model = self._settings.rag_embedding_model

    async def embed(self, text: str) -> list[float]:
        payload = {"model": self._model, "prompt": text}
        try:
            async with httpx.AsyncClient(
                timeout=float(self._settings.ai_timeout_seconds)
            ) as client:
                response = await client.post(
                    f"{self._base_url}/api/embeddings", json=payload
                )
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError("Embedding request timed out") from exc
        except httpx.HTTPError as exc:
            raise LLMUnavailableError(
                f"Ollama embeddings unreachable: {exc}"
            ) from exc

        if response.status_code != 200:
            raise LLMUnavailableError(
                f"Ollama embeddings returned HTTP {response.status_code}"
            )
        try:
            body = response.json()
            return body["embedding"]
        except (ValueError, KeyError) as exc:
            raise InvalidLLMResponseError(
                "Ollama embeddings response malformed"
            ) from exc

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Sequential embeddings. Chroma does not need parallelism here."""
        return [await self.embed(t) for t in texts]
"""AI engine settings.

Layered on the existing pydantic-settings pattern. Values are read from
the same .env file used by app.core.config.Settings. To wire these into
the global Settings object in Phase 3, add the fields to
app.core.config.Settings and call AISettings.model_validate(settings.model_dump()).
Keeping them separate for Phase 1 means no existing config is touched.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    """Typed AI configuration.

    All fields have safe defaults so importing this class never fails.
    ai_enabled must be explicitly set to true to activate the engine.
    """

        # RAG (Phase 5)
    rag_enabled: bool = Field(default=False)
    rag_vector_store_path: str = Field(default="./data/chroma")
    rag_collection_name: str = Field(default="vedic_knowledge")
    rag_embedding_model: str = Field(default="nomic-embed-text:latest")
    rag_top_k: int = Field(default=2, ge=1, le=10)
    rag_min_relevance: float = Field(default=0.5, ge=0.0, le=1.0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ai_enabled: bool = Field(
        default=False,
        description="Master switch. When false, the chat endpoint returns 503.",
    )

    ai_llm_provider: str = Field(
        default="ollama",
        description="LLM provider identifier. Only 'ollama' implemented in Phase 3.",
    )
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama HTTP base URL.",
    )
    ollama_model: str = Field(
        default="mistral",
        description="Ollama model tag. Confirm with `ollama list`.",
    )
    ai_temperature: float = Field(
        default=0.3,
        ge=0.0,
        le=2.0,
        description="LLM sampling temperature.",
    )
    ai_timeout_seconds: int = Field(
        default=120,
        ge=1,
        le=600,
        description="Per-request LLM timeout.",
    )
    ai_max_context_tokens: int = Field(
        default=8192,
        ge=512,
        le=32768,
        description="Maximum tokens in the prompt + completion window.",
    )

    ai_max_message_chars: int = Field(
        default=4000,
        ge=1,
        le=20000,
        description="Reject chat messages longer than this.",
    )
    ai_effective_context_tokens: int = Field(
        default=4096,
        ge=1024,
        le=32768,
        description="Effective model context window. Used by the prompt-budget guard.",
    )
    ai_max_output_tokens: int = Field(
        default=1200,
        ge=64,
        le=8192,
        description="Cap on generated tokens per answer (Ollama num_predict).",
    )
    ollama_keep_alive: str = Field(
        default="30m",
        description="How long Ollama keeps the model loaded after a request.",
    )
    ai_max_tool_calls_per_request: int = Field(
        default=8,
        ge=1,
        le=32,
        description="Hard cap on astrology tool invocations per turn.",
    )

        # Gemini (Phase 8)
    gemini_api_key: str = Field(
        default="",
        description="Gemini API key from Google AI Studio. Empty = disabled.",
    )
    gemini_model: str = Field(
        default="gemini-2.5-flash",
        description="Gemini model name. Free tier: gemini-2.5-flash or gemini-1.5-flash.",
    )


@lru_cache
def get_ai_settings() -> AISettings:
    """Return the cached AISettings instance. Reads .env once per process."""
    return AISettings()
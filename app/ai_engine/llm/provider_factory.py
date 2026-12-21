"""Provider factory. Selects the LLM provider from settings."""

from __future__ import annotations

from app.ai_engine.config import AISettings, get_ai_settings
from app.ai_engine.exceptions import AIEngineError
from app.ai_engine.llm.base import LLMProvider
from app.ai_engine.llm.ollama_provider import OllamaProvider
from app.ai_engine.llm.gemini_provider import GeminiProvider

def get_llm_provider(settings: AISettings | None = None) -> LLMProvider:
    """Return the configured LLM provider.

    Phase 3 supports only 'ollama'. Cloud providers are added later
    without changing the orchestrator.
    """
    if settings is None:
        settings = get_ai_settings()

    if not settings.ai_enabled:
        # The caller should also check this, but guard here so a
        # mis-wired provider never accidentally hits the network.
        raise AIEngineError(
            "AI engine is disabled (AI_ENABLED=false)."
        )

    

    provider = settings.ai_llm_provider.lower()
    if provider == "ollama":
        return OllamaProvider(settings)

    if provider == "gemini":
        if not settings.gemini_api_key:
            raise AIEngineError(
                "Gemini provider requires GEMINI_API_KEY. "
                "Set it in .env or switch AI_LLM_PROVIDER=ollama."
            )
        return GeminiProvider(settings)

    raise AIEngineError(
        f"Unsupported LLM provider: {settings.ai_llm_provider!r}. "
        f"Supported: 'ollama'."
    )
"""AI chat router.

Endpoints:
- POST /api/v1/ai/chat    -> ChatResponse
- GET  /api/v1/ai/health  -> provider availability

The chat endpoint:
- Authenticates via the existing get_current_user_id dependency.
- Validates the request body via ChatRequest (Pydantic v2).
- Rejects bodies over ai_max_message_chars with 422.
- Delegates to the orchestrator.
- Returns ChatResponse (no raw LLM internals, no tool arguments).

The health endpoint:
- Does not require authentication.
- Never raises: returns {"ok": bool, "provider": ..., "model": ...}.
- Used by local dev to confirm Ollama is reachable before chat.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from fastapi.responses import StreamingResponse

from fastapi import APIRouter, Depends, status

from app.core.rate_limit import ai_rate_limit

from app.ai_engine.api.deps import get_llm_provider_dep, get_orchestrator
from app.ai_engine.config import AISettings, get_ai_settings
from app.ai_engine.exceptions import AIEngineError, LLMUnavailableError
from app.ai_engine.llm.base import LLMProvider
from app.ai_engine.orchestration.orchestrator import Orchestrator
from app.ai_engine.schemas.chat import (
    ChatRequest,
    ChatResponse,
    DataUsedRef,
    ToolCallSummary,
)
from app.api.v1.deps import get_current_user_id

from app.ai_engine.llm.provider_factory import get_llm_provider
from app.ai_engine.config import AISettings, get_ai_settings

logger = logging.getLogger(__name__)

router = APIRouter()

def get_provider_for_request(
    provider_name: str | None,
    settings: AISettings,
) -> LLMProvider:
    """Resolve the provider for this request.

    If provider_name is None, use the default from settings.
    If provider_name is "ollama" or "gemini", use that provider.
    """
    if provider_name is None:
        return get_llm_provider(settings)
    return get_llm_provider(settings.model_copy(update={"ai_llm_provider": provider_name}))

@router.post(
    "/ai/chat",
    dependencies=[Depends(ai_rate_limit)],
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Ask a natural-language question about a birth profile.",
    responses={
        400: {"description": "Invalid request (e.g. empty message)."},
        404: {"description": "Profile not found or not owned by the user."},
        422: {"description": "Chart data unavailable for the requested question."},
        503: {"description": "LLM unavailable or AI engine disabled."},
        504: {"description": "LLM timeout."},
    },
)
async def chat(
    body: ChatRequest,
    user_id: str = Depends(get_current_user_id),
    orchestrator: Orchestrator = Depends(get_orchestrator),
    settings: AISettings = Depends(get_ai_settings),
) -> ChatResponse:
    """Answer one question about the authenticated user's profile.

    Ownership is enforced twice:
    - The chat body's profile_id is not trusted as an identity.
    - The orchestrator calls ProfileService.get_profile(profile_id, user_id).
      If that returns None, UnauthorizedProfileError (404) is raised before
      the LLM is ever called.
    """
    if len(body.message) > settings.ai_max_message_chars:
        # Pydantic already enforces max_length on the schema, but the
        # limit is configuration-driven, so we also check explicitly.
        # This allows AI_MAX_MESSAGE_CHARS to be raised or lowered
        # without touching the schema.
        from app.ai_engine.exceptions import AstrologyServiceError

        raise AstrologyServiceError(
            f"Message too long ({len(body.message)} chars; "
            f"limit {settings.ai_max_message_chars})."
        )
    
    llm = get_provider_for_request(body.provider, settings)

    logger.info(
        "ai.chat: request",
        extra={
            "user_id": user_id,
            "profile_id": body.profile_id,
            "conversation_id": body.conversation_id,
            "language": body.language,
        },
    )

    result = await orchestrator.answer(
        profile_id=body.profile_id,
        user_id=user_id,
        question=body.message,
        language=body.language,
        conversation_id=body.conversation_id
    )

    # conversation_id is echoed from the request in Phase 3. Phase 4 will
    # mint one for new conversations and persist. For now, a request
    # without a conversation_id gets a fresh one so the frontend contract
    # is stable — but nothing is stored yet.
    conversation_id = result.conversation_id or "conv_missing"
    # Same id that was stored with the message, so GET /ai/conversations/{id}
    # returns the message_id the client already holds.
    message_id = result.message_id or f"msg_{uuid.uuid4().hex}"

    return ChatResponse(
        conversation_id=conversation_id,
        message_id=message_id,
        answer=result.answer,
        language=result.language,
        sources=result.sources,
        data_used=[DataUsedRef(source=s) for s in result.data_used],
        tool_calls=[
            ToolCallSummary(
                tool=tc["tool"],
                duration_ms=tc["duration_ms"],
                succeeded=tc["succeeded"],
            )
            for tc in result.tool_calls
        ],
        intent=result.intent,
        generated_at=result.generated_at,
    )

@router.post(
    "/ai/chat/stream",
    dependencies=[Depends(ai_rate_limit)],
    summary="Stream a chat answer as Server-Sent Events.",
    responses={
        200: {"content": {"text/event-stream": {}}},
        404: {"description": "Profile not found or not owned."},
        422: {"description": "Chart data unavailable or prompt too large."},
        503: {"description": "LLM unavailable or AI engine disabled."},
    },
)
async def chat_stream(
    body: ChatRequest,
    user_id: str = Depends(get_current_user_id),
    orchestrator: Orchestrator = Depends(get_orchestrator),
    settings: AISettings = Depends(get_ai_settings),
) -> StreamingResponse:
    """Stream the answer as SSE.

    Emits:
      data: {"type":"start","conversation_id":"...","message_id":"...","intent":"..."}
      data: {"type":"delta","content":"..."}
      ...
      data: {"type":"done","data_used":[...],"tool_calls":[...],"language":"...",
             "sources":[...],"message_id":"..."}
      data: [DONE]

    On a mid-stream failure `done` is replaced by
      data: {"type":"error","code":"...","message":"..."}
    """
    if len(body.message) > settings.ai_max_message_chars:
        from app.ai_engine.exceptions import AstrologyServiceError
        raise AstrologyServiceError(
            f"Message too long ({len(body.message)} chars; "
            f"limit {settings.ai_max_message_chars})."
        )

    # Run everything that can fail BEFORE streaming starts, so a missing
    # profile / bad question / oversized prompt is a normal JSON error
    # with the right HTTP status (404 / 4xx) instead of a broken stream.

    llm = get_provider_for_request(body.provider, settings)
    prepared = await orchestrator.prepare_turn(
        profile_id=body.profile_id,
        user_id=user_id,
        question=body.message,
        language=body.language,
        conversation_id=body.conversation_id
    )

    return StreamingResponse(
        orchestrator.stream_prepared(
            prepared, user_id=user_id, question=body.message
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/ai/health")
async def health(
    settings: AISettings = Depends(get_ai_settings),
) -> dict:
    if not settings.ai_enabled:
        return {
            "ok": False,
            "reason": "AI engine is disabled (AI_ENABLED=false).",
            "provider": settings.ai_llm_provider,
            "model": settings.ollama_model,
        }

    try:
        provider: LLMProvider = get_llm_provider(settings)
    except AIEngineError as exc:
        return {
            "ok": False,
            "reason": exc.message,
            "provider": settings.ai_llm_provider,
            "model": settings.ollama_model,
        }

    reachable = await provider.health_check()
    info = provider.get_model_info()

    # Report both providers.
    providers = {}
    for name in ("ollama", "gemini"):
        try:
            override_settings = settings.model_copy(
                update={"ai_llm_provider": name}
            )
            p = get_llm_provider(override_settings)
            providers[name] = {
                "available": await p.health_check(),
                "model": p.get_model_info().model,
            }
        except Exception:
            providers[name] = {"available": False, "model": None}

    return {
        "ok": reachable,
        "reason": None if reachable else "Provider health check failed.",
        "provider": info.provider,
        "model": info.model,
        "providers": providers,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }
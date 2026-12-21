"""FastAPI dependencies for the AI chat router.

The AI engine reuses the project's existing authentication and service
dependencies unchanged. It adds exactly one new dependency — the
orchestrator — so the chat endpoint's signature is short and tests have
a single override point (app.dependency_overrides[get_orchestrator]).
"""

from __future__ import annotations

from fastapi import Depends

from app.ai_engine.config import AISettings, get_ai_settings
from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.exceptions import AIEngineError, LLMUnavailableError
from app.ai_engine.llm.base import LLMProvider
from app.ai_engine.llm.provider_factory import get_llm_provider
from app.ai_engine.orchestration.orchestrator import Orchestrator
from app.api.v1.deps import (
    get_chart_service,
    get_dasha_service,
    get_interpretation_service,
    get_kundali_snapshot_service,
    get_profile_service,
)
from app.services.interpretation_service import InterpretationService
from app.services.kundali_snapshot_service import KundaliSnapshotService
from app.services.chart_service import ChartService
from app.services.dasha_service import DashaService
from app.services.profile_service import ProfileService
from app.services.transit_service import TransitService
from app.ai_engine.retrieval.retriever import Retriever

from app.ai_engine.memory.conversation_memory import ConversationMemory
from app.ai_engine.memory.conversation_repository import ConversationRepository
from app.core.database import get_database
from pymongo.asynchronous.database import AsyncDatabase
# Note: TransitService is not yet exposed as a dependency in
# app/api/v1/deps.py. I define a local factory here rather than modify
# the shared deps module, to keep Phase 3c additive. If you prefer, this
# can be moved into deps.py in a future cleanup.
def get_conversation_repository(
    db: AsyncDatabase = Depends(get_database),
) -> ConversationRepository:
    """Return a ConversationRepository bound to the app database."""
    return ConversationRepository(db)

def get_conversation_memory(
    repo: ConversationRepository = Depends(get_conversation_repository),
) -> ConversationMemory:
    """Return a ConversationMemory bound to the shared repository."""
    return ConversationMemory(repo)

def get_transit_service(
    profile_service: ProfileService = Depends(get_profile_service),
) -> TransitService:
    """Return a TransitService bound to the profile service.

    Mirrors the pattern used by get_chart_service / get_dasha_service
    in app.api.v1.deps. Defined locally so Phase 3c does not modify the
    shared deps module.
    """
    return TransitService(profile_service)


def get_llm_provider_dep(
    settings: AISettings = Depends(get_ai_settings),
) -> LLMProvider:
    """Resolve the configured LLM provider, raising if AI is disabled."""
    if not settings.ai_enabled:
        raise LLMUnavailableError(
            "AI engine is disabled. Set AI_ENABLED=true to enable."
        )
    return get_llm_provider(settings)

def get_retriever(settings: AISettings = Depends(get_ai_settings)) -> Retriever | None:
    if not settings.rag_enabled:
        return None
    try:
        return Retriever(settings=settings)
    except Exception:
        # Vector store unreachable or misconfigured; RAG is best-effort.
        import logging
        logging.getLogger(__name__).warning(
            "RAG retriever unavailable; continuing without retrieval"
        )
        return None


def get_orchestrator(
    *,
    llm: LLMProvider = Depends(get_llm_provider_dep),
    chart_service: ChartService = Depends(get_chart_service),
    dasha_service: DashaService = Depends(get_dasha_service),
    transit_service: TransitService = Depends(get_transit_service),
    profile_service: ProfileService = Depends(get_profile_service),
    snapshot_service: KundaliSnapshotService = Depends(get_kundali_snapshot_service),
    memory: ConversationMemory = Depends(get_conversation_memory),
    retriever: Retriever | None = Depends(get_retriever),
    settings: AISettings = Depends(get_ai_settings),
    interpretation: InterpretationService = Depends(get_interpretation_service),
) -> Orchestrator:
    """Assemble a fresh Orchestrator per request.

    A fresh ContextBuilder per request is cheap (stateless).
    """
    return Orchestrator(
        llm=llm,
        context_builder=ContextBuilder(),
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
        snapshot_service=snapshot_service,
        memory=memory,
        retriever=retriever,
        settings=settings,
        milestones_provider=lambda profile_id, user_id: (
            interpretation.milestones_for_prompt(
                profile_id=profile_id, user_id=user_id
            )
        ),
    )
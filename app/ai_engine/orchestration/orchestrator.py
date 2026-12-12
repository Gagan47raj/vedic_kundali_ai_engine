
"""Orchestrator: intent -> tools -> context -> prompt -> LLM -> answer.

The orchestrator is the only component that knows how a chat request
flows end-to-end. It does not calculate, own authentication, or persist
data directly. Those responsibilities belong to services, dependencies,
and conversation memory respectively.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.ai_engine.config import AISettings, get_ai_settings
from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.context.context_resolver import resolve_intent
from app.ai_engine.exceptions import (
    AIEngineError,
    AstrologyServiceError,
    LLMUnavailableError,
)
from app.ai_engine.llm.base import LLMProvider
from app.ai_engine.memory.conversation_memory import ConversationMemory
from app.ai_engine.orchestration.workflow_router import (
    PlanContext,
    plan_tools,
)
from app.ai_engine.prompts.interpretation_prompt import build_messages
from app.ai_engine.tools.tool_registry import ToolRegistry
from app.services.chart_service import ChartService
from app.services.dasha_service import DashaService
from app.services.profile_service import ProfileService
from app.services.transit_service import TransitService

logger = logging.getLogger(__name__)


@dataclass
class ChatAnswer:
    """Structured result of one orchestration run."""

    answer: str
    language: str
    data_used: list[str]
    sources: list[dict[str, Any]] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    intent: str = "general_question"
    conversation_id: str | None = None
    generated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class Orchestrator:
    """Runs one chat turn end to end."""

    def __init__(
        self,
        *,
        llm: LLMProvider,
        context_builder: ContextBuilder,
        chart_service: ChartService,
        dasha_service: DashaService,
        transit_service: TransitService,
        profile_service: ProfileService,
        memory: ConversationMemory | None = None,
        settings: AISettings | None = None,
    ) -> None:
        self._llm = llm
        self._builder = context_builder
        self._chart_service = chart_service
        self._dasha_service = dasha_service
        self._transit_service = transit_service
        self._profile_service = profile_service
        self._memory = memory
        self._settings = settings or get_ai_settings()

    async def _repo_update_title(
        self,
        *,
        conversation_id: str,
        user_id: str,
        title: str,
    ) -> None:
        """Update the conversation title when memory is configured."""
        if self._memory is None:
            return

        await self._memory._repo.update_title(
            conversation_id=conversation_id,
            user_id=user_id,
            title=title,
        )

    async def answer(
        self,
        *,
        profile_id: str,
        user_id: str,
        question: str,
        language: str = "auto",
        conversation_id: str | None = None,
    ) -> ChatAnswer:
        """Answer one question. Raises AIEngineError on failure."""

        if not question or not question.strip():
            raise AstrologyServiceError("Empty question.")

        now = datetime.now(timezone.utc)

        resolution = resolve_intent(
            question,
            requested_language=language,
        )

        logger.info(
            "orchestrator: intent resolved",
            extra={
                "intent": resolution.intent,
                "confidence": resolution.confidence,
                "language": resolution.language,
            },
        )

        # Fetch profile once. Ownership is enforced by the service.
        profile = await self._profile_service.get_profile(
            profile_id=profile_id,
            user_id=user_id,
        )

        if profile is None:
            from app.ai_engine.exceptions import UnauthorizedProfileError

            raise UnauthorizedProfileError(
                f"Profile not found or not accessible: {profile_id}"
            )

        registry = ToolRegistry.build()
        plan = plan_tools(resolution, now=now)

        plan_ctx = PlanContext(
            profile_id=profile_id,
            user_id=user_id,
            now=now,
        )

        # Load or create conversation.
        conversation = None

        if self._memory is not None:
            if conversation_id:
                conversation = await self._memory.load(
                    conversation_id=conversation_id,
                    user_id=user_id,
                )

                if conversation is None:
                    from app.ai_engine.exceptions import (
                        UnauthorizedProfileError,
                    )

                    raise UnauthorizedProfileError(
                        f"Conversation not found or not owned: "
                        f"{conversation_id}"
                    )
            else:
                conversation = await self._memory.create(
                    user_id=user_id,
                    profile_id=profile_id,
                )

                conversation_id = conversation.conversation_id

        # Execute the planned tools.
        results: dict[str, Any] = {}

        for item in plan:
            kwargs = item.args_builder(plan_ctx)

            results[item.tool_name] = await self._dispatch(
                registry,
                item.tool_name,
                **kwargs,
            )

        # Build chart context.
        context = self._builder.build(
            profile_timezone=profile.timezone,
            d1=results.get("get_birth_chart"),
            active_dasha=results.get("get_active_dasha"),
            transit_houses=results.get("get_transit_houses"),
            shadbala=results.get("get_shadbala"),
            avastha=results.get("get_avastha"),
            vimsopaka_bala=results.get("get_vimsopaka_bala"),
            bhavabala=results.get("get_bhavabala"),
        )

        # Prepare conversation history.
        history = (
            ConversationMemory.history_for_prompt(conversation)
            if self._memory is not None and conversation is not None
            else []
        )

        messages = build_messages(
            context=context,
            question=question,
            language=resolution.language,
            conversation_history=history,
        )

        estimated_tokens = sum(len(m["content"]) for m in messages) // 4
        effective_ctx = getattr(self._settings, "ai_effective_context_tokens", None) \
                        or self._settings.ai_max_context_tokens
        if estimated_tokens > effective_ctx:
            raise AstrologyServiceError(
                f"Prompt too large ({estimated_tokens} estimated tokens; "
                f"limit {effective_ctx}). This is a planning bug, not a "
                f"user error. Reduce context or use a larger-context model."
            )

        # Generate LLM response.
        try:
            llm_response = await self._llm.generate(
                messages=messages,
            )

        except AIEngineError:
            raise

        except Exception as exc:
            logger.exception("Unexpected LLM generation failure")

            raise LLMUnavailableError(
                f"LLM call failed unexpectedly: {exc}"
            ) from exc

        # Persist conversation messages.
        if self._memory is not None and conversation_id is not None:
            await self._memory.append_user_message(
                conversation_id=conversation_id,
                user_id=user_id,
                content=question,
                language=resolution.language,
                intent=resolution.intent,
                data_used=context.data_used,
            )

            await self._memory.append_assistant_message(
                conversation_id=conversation_id,
                user_id=user_id,
                content=llm_response.text,
                language=resolution.language,
                intent=resolution.intent,
                data_used=context.data_used,
            )

            # Auto-title on the first turn.
            if conversation is not None and len(conversation.messages) == 0:
                await self._repo_update_title(
                    conversation_id=conversation_id,
                    user_id=user_id,
                    title=ConversationMemory.derive_title(question),
                )

        return ChatAnswer(
            answer=llm_response.text,
            language=resolution.language,
            data_used=context.data_used,
            sources=[],
            tool_calls=[
                {
                    "tool": rec.tool_name,
                    "duration_ms": rec.duration_ms,
                    "succeeded": rec.succeeded,
                }
                for rec in registry.records
            ],
            intent=resolution.intent,
            conversation_id=conversation_id,
            generated_at=datetime.now(timezone.utc),
        )

    async def _dispatch(
        self,
        registry: ToolRegistry,
        tool_name: str,
        **kwargs: Any,
    ) -> Any:
        """Call a tool via the registry, injecting service dependencies."""

        service_kwargs = self._service_kwargs(tool_name)

        return await registry.call(
            tool_name,
            **service_kwargs,
            **kwargs,
        )

    def _service_kwargs(self, tool_name: str) -> dict[str, Any]:
        """Return only the service dependencies required by each tool."""

        if tool_name.startswith(
            ("get_birth_chart", "get_divisional_chart")
        ):
            return {"chart_service": self._chart_service}

        if tool_name.startswith(
            ("get_active_dasha", "get_dasha_timeline")
        ):
            return {
                "dasha_service": self._dasha_service,
                "profile_service": self._profile_service,
            }

        if tool_name.startswith("get_transit_"):
            return {"transit_service": self._transit_service}

        chart_tools = {
            "get_shadbala",
            "get_bhavabala",
            "get_vimsopaka_bala",
            "get_avastha",
            "get_panchanga",
            "get_ashtakavarga",
            "get_yogas",
            "get_doshas",
        }

        if tool_name in chart_tools:
            return {"chart_service": self._chart_service}

        # Compatibility is not yet wired into the orchestrator.
        raise AstrologyServiceError(
            f"No service mapping for tool: {tool_name}"
        )

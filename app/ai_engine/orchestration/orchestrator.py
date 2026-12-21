"""Orchestrator: intent -> tools -> context -> prompt -> LLM -> answer.

Two entry points:
- answer(): non-streaming. Returns ChatAnswer.
- answer_stream(): streaming. Yields SSE events (StartEvent, DeltaEvent,
  DoneEvent).

Both call the same internal _prepare() to build the prompt, ensuring
the streaming and non-streaming paths are semantically identical.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, AsyncIterator

from app.ai_engine.config import AISettings, get_ai_settings
from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.context.context_models import ChartContext
from app.ai_engine.context.context_resolver import (
    IntentResolution,
    resolve_intent,
)
from app.ai_engine.exceptions import (
    AIEngineError,
    AstrologyServiceError,
    LLMUnavailableError,
    UnauthorizedProfileError,
)
from app.ai_engine.llm.base import LLMProvider, Message
from app.ai_engine.memory.conversation_memory import ConversationMemory
from app.ai_engine.orchestration.workflow_router import (
    PlanContext,
    plan_tools,
)
from app.ai_engine.prompts.interpretation_prompt import build_messages
from app.ai_engine.retrieval.citations import build_sources
from app.ai_engine.schemas.chat_stream import (
    DeltaEvent,
    DoneEvent,
    ErrorEvent,
    StartEvent,
)
from app.ai_engine.tools.tool_registry import ToolRegistry
from app.services.chart_service import ChartService
from app.services.dasha_service import DashaService
from app.services.profile_service import ProfileService
from app.services.transit_service import TransitService

logger = logging.getLogger(__name__)


@dataclass
class ChatAnswer:
    answer: str
    language: str
    data_used: list[str]
    sources: list[dict[str, Any]]
    tool_calls: list[dict[str, Any]]
    intent: str
    conversation_id: str | None
    generated_at: datetime
    message_id: str = ""


@dataclass
class _PreparedTurn:
    """Everything needed to call the LLM, produced by _prepare()."""

    messages: list[Message]
    context: ChartContext
    resolution: IntentResolution
    conversation_id: str | None
    conversation: Any  # ConversationDocument | None
    tool_calls: list[dict[str, Any]]
    profile_timezone: str
    data_used: list[str]
    # Retrieved passages WITH ids; `sources` for the client is derived from
    # these after generation, keeping only the passages the answer cites.
    passages: list[dict[str, Any]]
    message_id: str
    created_conversation: bool = False


class Orchestrator:
    def __init__(
        self,
        *,
        llm: LLMProvider,
        context_builder: ContextBuilder,
        chart_service: ChartService,
        dasha_service: DashaService,
        transit_service: TransitService,
        profile_service: ProfileService,
        snapshot_service=None,
        memory: ConversationMemory | None = None,
        retriever=None,
        settings: AISettings | None = None,
        milestones_provider=None,
    ) -> None:
        # async callable (profile_id, user_id) -> list[str]; optional.
        self._milestones_provider = milestones_provider
        self._llm = llm
        self._builder = context_builder
        self._chart_service = chart_service
        self._dasha_service = dasha_service
        self._transit_service = transit_service
        self._profile_service = profile_service
        self._snapshot_service = snapshot_service
        self._memory = memory
        self._retriever = retriever
        self._settings = settings or get_ai_settings()

    # ------------------------------------------------------------------
    # Public entry points
    # ------------------------------------------------------------------

    async def answer(
        self,
        *,
        profile_id: str,
        user_id: str,
        question: str,
        language: str = "auto",
        conversation_id: str | None = None,
        focus_context: dict | None = None,
    ) -> ChatAnswer:
        prepared = await self._prepare(
            profile_id=profile_id,
            user_id=user_id,
            question=question,
            language=language,
            conversation_id=conversation_id,
            focus_context=focus_context,
        )

        try:
            llm_response = await self._llm.generate(
                messages=prepared.messages,
            )
        except AIEngineError:
            await self._discard_new_conversation(prepared, user_id)
            raise
        except Exception as exc:
            await self._discard_new_conversation(prepared, user_id)
            logger.exception("Unexpected LLM generation failure")
            raise LLMUnavailableError(
                f"LLM call failed unexpectedly: {exc}"
            ) from exc

        sources = build_sources(prepared.passages, llm_response.text)
        await self._persist(
            prepared=prepared,
            user_id=user_id,
            question=question,
            assistant_text=llm_response.text,
            sources=sources,
        )

        return ChatAnswer(
            answer=llm_response.text,
            language=prepared.resolution.language,
            data_used=prepared.data_used,
            sources=sources,
            tool_calls=prepared.tool_calls,
            intent=prepared.resolution.intent,
            conversation_id=prepared.conversation_id,
            generated_at=datetime.now(timezone.utc),
            message_id=prepared.message_id,
        )

    async def prepare_turn(
        self,
        *,
        profile_id: str,
        user_id: str,
        question: str,
        language: str = "auto",
        conversation_id: str | None = None,
        focus_context: dict | None = None,
    ) -> _PreparedTurn:
        """Do everything that can fail BEFORE the first streamed byte.

        The endpoint awaits this first, so a missing profile (404), a bad
        question (4xx) or an oversized prompt return a proper JSON error
        with the right HTTP status instead of a broken event stream.
        """
        return await self._prepare(
            profile_id=profile_id,
            user_id=user_id,
            question=question,
            language=language,
            conversation_id=conversation_id,
            focus_context=focus_context,
        )

    async def answer_stream(
        self,
        *,
        profile_id: str,
        user_id: str,
        question: str,
        language: str = "auto",
        conversation_id: str | None = None,
    ) -> AsyncIterator[str]:
        """Convenience wrapper: prepare, then stream. Used by tests/scripts.

        The HTTP endpoint calls prepare_turn() itself and then
        stream_prepared(), so preparation errors are real HTTP errors.
        """
        prepared = await self.prepare_turn(
            profile_id=profile_id,
            user_id=user_id,
            question=question,
            language=language,
            conversation_id=conversation_id,
        )
        async for chunk in self.stream_prepared(
            prepared, user_id=user_id, question=question
        ):
            yield chunk

    async def stream_prepared(
        self,
        prepared: _PreparedTurn,
        *,
        user_id: str,
        question: str,
    ) -> AsyncIterator[str]:
        """Yield Server-Sent Events for one already-prepared chat turn.

        Events: start, delta*, done, then `data: [DONE]`. If generation
        fails mid-stream an `error` event is sent instead of `done`
        (status is already 200 at that point) and nothing is persisted.
        """
        start = StartEvent(
            conversation_id=prepared.conversation_id or "",
            message_id=prepared.message_id,
            intent=prepared.resolution.intent,
        )
        yield _sse(start.model_dump_json())

        accumulated = ""
        try:
            async for delta in self._llm.generate_stream(
                messages=prepared.messages,
            ):
                if not delta:
                    continue
                accumulated += delta
                yield _sse(DeltaEvent(content=delta).model_dump_json())
        except Exception as exc:  # noqa: BLE001
            logger.exception("LLM stream failed")
            await self._discard_new_conversation(prepared, user_id)
            code = getattr(exc, "code", "LLM_UNAVAILABLE")
            message = (
                exc.message
                if isinstance(exc, AIEngineError) and getattr(exc, "message", None)
                else "The language model failed while answering."
            )
            yield _sse(ErrorEvent(code=code, message=message).model_dump_json())
            yield "data: [DONE]\n\n"
            return

        sources = build_sources(prepared.passages, accumulated)

        # Persist only after the stream completes, so a client disconnect
        # mid-stream does not leave a partial message in memory.
        await self._persist(
            prepared=prepared,
            user_id=user_id,
            question=question,
            assistant_text=accumulated,
            sources=sources,
        )

        done = DoneEvent(
            data_used=prepared.data_used,
            tool_calls=prepared.tool_calls,
            language=prepared.resolution.language,
            sources=sources,
            message_id=prepared.message_id,
        )
        yield _sse(done.model_dump_json())
        yield "data: [DONE]\n\n"

    # ------------------------------------------------------------------
    # Internal: prepare everything up to the LLM call
    # ------------------------------------------------------------------

    async def _prepare(
        self,
        *,
        profile_id: str,
        user_id: str,
        question: str,
        language: str,
        conversation_id: str | None,
        focus_context: dict | None = None,
    ) -> _PreparedTurn:
        if not question or not question.strip():
            raise AstrologyServiceError("Empty question.")

        now = datetime.now(timezone.utc)
        resolution = resolve_intent(question, requested_language=language)
        logger.info(
            "orchestrator: intent resolved",
            extra={
                "intent": resolution.intent,
                "confidence": resolution.confidence,
                "language": resolution.language,
            },
        )

        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            raise UnauthorizedProfileError(
                f"Profile not found or not accessible: {profile_id}"
            )

        # Load or create the conversation.
        conversation = None
        created_conversation = False
        if self._memory is not None:
            if conversation_id:
                conversation = await self._memory.load(
                    conversation_id=conversation_id, user_id=user_id
                )
                if conversation is None:
                    raise UnauthorizedProfileError(
                        f"Conversation not found or not owned: "
                        f"{conversation_id}"
                    )
            else:
                conversation = await self._memory.create(
                    user_id=user_id, profile_id=profile_id
                )
                conversation_id = conversation.conversation_id
                created_conversation = True

        # Execute the planned tools.
                # Execute the planned tools, preferring the snapshot cache when it
        # is available. The snapshot gives us D1, divisional charts,
        # shadbala, bhavabala, vimsopaka, avastha, panchanga,
        # ashtakavarga, yogas, doshas, and the Dasha tree in one Mongo
        # read. We use it for the four context fields that ChartContext
        # currently models (D1, active dasha, shadbala, avastha) and fall
        # back to tool calls for the rest.
        registry = ToolRegistry.build()
        plan = plan_tools(resolution, now=now)
        plan_ctx = PlanContext(
            profile_id=profile_id, user_id=user_id, now=now
        )
        results: dict[str, Any] = {}

        snapshot = None
        if self._snapshot_service is not None:
            snapshot = await self._snapshot_service.get_or_build(
                profile_id=profile_id, user_id=user_id
            )

            if snapshot is not None:
                results["get_birth_chart"] = snapshot.d1
                results["get_shadbala"] = snapshot.shadbala
                results["get_avastha"] = snapshot.avastha
                results["get_yogas"] = snapshot.yogas
                results["get_doshas"] = snapshot.doshas
                results["get_panchanga"] = snapshot.panchanga
                # Snapshot already has D9 and D10 divisional charts.
                for ct, dc in snapshot.divisional.items():
                    results[f"get_divisional_chart_{ct}"] = dc
                active = snapshot.active_dasha(now)
                if active is not None:
                    results["get_active_dasha"] = active

        # Tools whose data we already have from the snapshot are skipped;
        # the others are dispatched through the registry as before.
        snapshot_supplied = set(results.keys())
        for item in plan:
            if item.tool_name in snapshot_supplied:
                continue
            # The snapshot has D9 and D10 already; skip the tool call.
            if item.tool_name == "get_divisional_chart" and any(
                k.startswith("get_divisional_chart_")
                for k in snapshot_supplied
            ):
                continue
            kwargs = item.args_builder(plan_ctx)
            results[item.tool_name] = await self._dispatch(
                registry, item.tool_name, **kwargs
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
            yogas=results.get("get_yogas"),
            doshas=results.get("get_doshas"),
            divisional={
                k: v for k, v in (
                    ("D9", results.get("get_divisional_chart_D9")),
                    ("D10", results.get("get_divisional_chart_D10")),
                ) if v is not None
            },
            panchanga=results.get("get_panchanga"),
        )

        # Conversation history for the prompt.
        history = (
            ConversationMemory.history_for_prompt(conversation)
            if self._memory is not None and conversation is not None
            else []
        )

        retrieved: list[dict[str, Any]] = []

        if self._retriever is not None:
            try:
                retrieved = await self._retriever.query_for_prompt(question)
            except Exception:
                logger.exception("Knowledge retrieval failed")
                retrieved = []

        milestones: list[str] = []
        if self._milestones_provider is not None:
            try:
                milestones = await self._milestones_provider(
                    profile_id, user_id
                )
            except Exception:
                logger.exception("Verified-milestone lookup failed")
                milestones = []

        data_used = list(context.data_used)
        if milestones:
            data_used.append("VERIFIED_MILESTONES")
        if focus_context:
            data_used.append("SELECTED_CARD")

        # Number the passages so the LLM can cite them as [n]; the client
        # only receives the ones the answer really cites (see build_sources).
        for n, passage in enumerate(retrieved, start=1):
            passage.setdefault("id", n)
        if retrieved:
            data_used.append("RETRIEVED_KNOWLEDGE")

        messages = build_messages(
            context=context,
            question=question,
            language=resolution.language,
            conversation_history=history,
            retrieved_knowledge=retrieved,
            intent=resolution.intent,
            verified_milestones=milestones,
            focus_context=focus_context,
        )

        # Prompt budget guard. Leave room for the answer, and shed old
        # conversation turns first: a long chat should degrade gracefully,
        # not start failing with "prompt too large".
        effective = getattr(
            self._settings, "ai_effective_context_tokens", None
        ) or self._settings.ai_max_context_tokens
        budget = int(effective * 0.8)
        estimated_tokens = _estimate_tokens(messages)
        while estimated_tokens > budget and history:
            history = history[2:]
            messages = build_messages(
                context=context,
                question=question,
                language=resolution.language,
                conversation_history=history,
                retrieved_knowledge=retrieved,
                intent=resolution.intent,
                verified_milestones=milestones,
                focus_context=focus_context,
            )
            estimated_tokens = _estimate_tokens(messages)
        if estimated_tokens > effective:
            raise AstrologyServiceError(
                f"Prompt too large ({estimated_tokens} estimated tokens; "
                f"limit {effective}). This is a planning bug."
            )

        tool_calls = [
            {
                "tool": rec.tool_name,
                "duration_ms": rec.duration_ms,
                "succeeded": rec.succeeded,
            }
            for rec in registry.records
        ]

        return _PreparedTurn(
            messages=messages,
            context=context,
            resolution=resolution,
            conversation_id=conversation_id,
            conversation=conversation,
            tool_calls=tool_calls,
            profile_timezone=profile.timezone,
            data_used=data_used,
            passages=retrieved,
            message_id=f"msg_{_random_suffix()}",
            created_conversation=created_conversation,
        )

    async def _discard_new_conversation(
        self, prepared: _PreparedTurn, user_id: str
    ) -> None:
        """Remove a conversation created for a turn that then failed, so
        users do not accumulate empty "New conversation" rows."""
        if (
            self._memory is None
            or not prepared.created_conversation
            or prepared.conversation_id is None
        ):
            return
        try:
            await self._memory._repo.delete(
                conversation_id=prepared.conversation_id, user_id=user_id
            )
        except Exception:  # noqa: BLE001 - cleanup is best-effort
            logger.warning("could not discard empty conversation", exc_info=True)

    async def _persist(
        self,
        *,
        prepared: _PreparedTurn,
        user_id: str,
        question: str,
        assistant_text: str,
        sources: list[dict[str, Any]] | None = None,
    ) -> None:
        if self._memory is None or prepared.conversation_id is None:
            return
        await self._memory.append_user_message(
            conversation_id=prepared.conversation_id,
            user_id=user_id,
            content=question,
            language=prepared.resolution.language,
            intent=prepared.resolution.intent,
            data_used=prepared.data_used,
        )
        await self._memory.append_assistant_message(
            conversation_id=prepared.conversation_id,
            user_id=user_id,
            content=assistant_text,
            language=prepared.resolution.language,
            intent=prepared.resolution.intent,
            data_used=prepared.data_used,
            sources=sources or [],
            message_id=prepared.message_id,
        )
        if prepared.conversation is not None and not prepared.conversation.messages:
            await self._memory._repo.update_title(
                conversation_id=prepared.conversation_id,
                user_id=user_id,
                title=ConversationMemory.derive_title(question),
            )

    async def _dispatch(
        self, registry: ToolRegistry, tool_name: str, **kwargs: Any
    ) -> Any:
        service_kwargs = self._service_kwargs(tool_name)
        return await registry.call(
            tool_name, **service_kwargs, **kwargs
        )

    def _service_kwargs(self, tool_name: str) -> dict[str, Any]:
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
        raise AstrologyServiceError(
            f"No service mapping for tool: {tool_name}"
        )


def _estimate_tokens(messages: list[Message]) -> int:
    """Rough token estimate. ASCII ~4 chars/token; Devanagari and other
    non-ASCII text tokenises far worse (~1.5 chars/token)."""
    total = 0.0
    for m in messages:
        text = m["content"]
        non_ascii = sum(1 for ch in text if ord(ch) > 127)
        total += (len(text) - non_ascii) / 4 + non_ascii / 1.5
    return int(total)


def _sse(json_payload: str) -> str:
    return f"data: {json_payload}\n\n"


def _random_suffix() -> str:
    import secrets
    return secrets.token_hex(16)
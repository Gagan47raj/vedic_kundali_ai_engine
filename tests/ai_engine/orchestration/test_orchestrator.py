"""Orchestrator end-to-end with mock LLM and fake services."""

from __future__ import annotations

import pytest

from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.exceptions import (
    LLMUnavailableError,
    UnauthorizedProfileError,
)
from app.ai_engine.orchestration.orchestrator import Orchestrator
from app.ai_engine.orchestration.conftest import MockLLMProvider
from tests.ai_engine.tools.conftest import (
    AUTH_USER,
    OTHER_USER,
    OWNED_PROFILE,
)


def _build(
    *,
    llm,
    chart_service,
    dasha_service,
    transit_service,
    profile_service,
) -> Orchestrator:
    return Orchestrator(
        llm=llm,
        context_builder=ContextBuilder(),
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
    )


@pytest.mark.asyncio
async def test_orchestrator_returns_answer_for_general_question(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "Your chart is varied."
    orch = _build(
        llm=llm,
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
    )
    result = await orch.answer(
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        question="Tell me about my chart",
    )
    assert result.answer == "Your chart is varied."
    assert result.intent == "general_question"
    assert result.data_used == ["D1"]
    # LLM was called exactly once.
    assert len(llm.calls) == 1
    messages = llm.calls[0]["messages"]
    roles = [m["role"] for m in messages]
    assert roles == ["system", "user"]
    # User turn must contain the calculated chart data and the question.
    assert "CALCULATED CHART DATA" in messages[1]["content"]
    assert "Tell me about my chart" in messages[1]["content"]


@pytest.mark.asyncio
async def test_orchestrator_dasha_includes_active_period_in_prompt(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "You are in Jupiter Mahadasha."
    orch = _build(
        llm=llm,
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
    )
    result = await orch.answer(
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        question="What is happening in my current Mahadasha?",
    )
    assert result.intent == "dasha_analysis"
    assert "D1" in result.data_used
    assert "ACTIVE_DASHA" in result.data_used
    user_prompt = llm.calls[0]["messages"][1]["content"]
    assert "JUPITER" in user_prompt
    assert "VENUS" in user_prompt  # antardasha lord


@pytest.mark.asyncio
async def test_orchestrator_other_user_forbidden(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    orch = _build(
        llm=llm,
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
    )
    with pytest.raises(UnauthorizedProfileError):
        await orch.answer(
            profile_id=OWNED_PROFILE,
            user_id=OTHER_USER,
            question="Tell me about my chart",
        )
    # LLM was never called.
    assert llm.calls == []


@pytest.mark.asyncio
async def test_orchestrator_transit_analysis_includes_transit_houses(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "Saturn transits Pisces."
    orch = _build(
        llm=llm,
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
    )
    result = await orch.answer(
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        question="What are my current transits?",
    )
    assert result.intent == "transit_analysis"
    assert "TRANSIT_HOUSES" in result.data_used
    assert "ACTIVE_DASHA" not in result.data_used


@pytest.mark.asyncio
async def test_orchestrator_llm_failure_propagates(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.raise_exc = LLMUnavailableError("ollama down")
    orch = _build(
        llm=llm,
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
    )
    with pytest.raises(LLMUnavailableError):
        await orch.answer(
            profile_id=OWNED_PROFILE,
            user_id=AUTH_USER,
            question="Tell me about my chart",
        )


@pytest.mark.asyncio
async def test_orchestrator_language_detection(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "ok"
    orch = _build(
        llm=llm,
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
    )
    result = await orch.answer(
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        question="Meri shaadi kab hogi?",
    )
    assert result.language == "hinglish"
    user_prompt = llm.calls[0]["messages"][1]["content"]
    assert "Hinglish" in user_prompt


@pytest.mark.asyncio
async def test_orchestrator_empty_question_rejected(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    orch = _build(
        llm=llm,
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
    )
    from app.ai_engine.exceptions import AstrologyServiceError

    with pytest.raises(AstrologyServiceError):
        await orch.answer(
            profile_id=OWNED_PROFILE,
            user_id=AUTH_USER,
            question="   ",
        )
    assert llm.calls == []


@pytest.mark.asyncio
async def test_orchestrator_records_tool_calls(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "ok"
    orch = _build(
        llm=llm,
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
    )
    result = await orch.answer(
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        question="What is happening in my current Mahadasha?",
    )
    tool_names = {rec["tool"] for rec in result.tool_calls}
    assert "get_birth_chart" in tool_names
    assert "get_active_dasha" in tool_names
    assert "get_shadbala" in tool_names

@pytest.mark.asyncio
async def test_orchestrator_dasha_includes_shadbala_in_data_used(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    """The plan fetches shadbala; its data must reach the context, not be dropped."""
    llm.response_text = "ok"
    orch = _build(
        llm=llm, chart_service=chart_service,
        dasha_service=dasha_service, transit_service=transit_service,
        profile_service=profile_service,
    )
    result = await orch.answer(
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        question="What is happening in my current Mahadasha?",
    )
    assert "D1" in result.data_used
    assert "ACTIVE_DASHA" in result.data_used
    # Phase 3.5: shadbala now flows through
    assert "SHADBALA" in result.data_used

@pytest.mark.asyncio
async def test_orchestrator_memory_persists_and_loads(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    """Two turns with the same conversation_id must persist and load history."""
    from app.ai_engine.memory.conversation_memory import ConversationMemory

    class _FakeRepo:
        def __init__(self):
            self.store: dict = {}
            self._counter = 0

        @staticmethod
        def generate_message_id() -> str:
            return f"msg_{id(object())}"

        @staticmethod
        def generate_conversation_id() -> str:
            return f"conv_{id(object())}"

        async def create(self, *, user_id, profile_id, title=None):
            from app.ai_engine.memory.conversation_models import ConversationDocument
            from datetime import datetime, timezone
            cid = f"conv_test_{len(self.store)}"
            now = datetime.now(timezone.utc)
            doc = ConversationDocument(
                conversation_id=cid,
                user_id=user_id,
                profile_id=profile_id,
                title=title or "New conversation",
                messages=[],
                created_at=now,
                updated_at=now,
            )
            self.store[cid] = doc
            return doc

        async def find_by_id(self, *, conversation_id, user_id):
            doc = self.store.get(conversation_id)
            if doc is None or doc.user_id != user_id:
                return None
            return doc

        async def append_message(self, *, conversation_id, user_id, message, max_messages=40):
            doc = self.store.get(conversation_id)
            if doc is None or doc.user_id != user_id:
                return None
            doc.messages.append(message)
            return doc

        async def update_title(self, *, conversation_id, user_id, title):
            doc = self.store.get(conversation_id)
            if doc is None or doc.user_id != user_id:
                return False
            doc.title = title
            return True

    memory = ConversationMemory(_FakeRepo())
    llm.response_text = "first answer"
    orch = Orchestrator(
        llm=llm,
        context_builder=ContextBuilder(),
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
        memory=memory,
    )
    turn1 = await orch.answer(
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        question="Tell me about my chart",
    )
    assert turn1.conversation_id is not None
    conv_id = turn1.conversation_id

    llm.response_text = "second answer"
    turn2 = await orch.answer(
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        question="And my dasha?",
        conversation_id=conv_id,
    )
    assert turn2.conversation_id == conv_id
    # LLM must have received history from turn 1 in turn 2's prompt.
    turn2_messages = llm.calls[-1]["messages"]
    user_turn_contents = [m["content"] for m in turn2_messages if m["role"] == "user"]
    # The first user turn must appear before the new question.
    assert any("Tell me about my chart" in c for c in user_turn_contents[:-1])
    assert "And my dasha?" in user_turn_contents[-1]
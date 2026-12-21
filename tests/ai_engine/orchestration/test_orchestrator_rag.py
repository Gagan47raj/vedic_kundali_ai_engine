"""Orchestrator RAG integration tests."""

from __future__ import annotations

import pytest

from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.orchestration.orchestrator import Orchestrator
from tests.ai_engine.orchestration.conftest import MockLLMProvider
from tests.ai_engine.tools.conftest import (
    AUTH_USER,
    OWNED_PROFILE,
)


class _FakeRetriever:
    def __init__(self, results: list[dict]) -> None:
        self.results = results
        self.calls = 0

    async def query_for_prompt(self, question: str) -> list[dict]:
        self.calls += 1
        return list(self.results)


def _build(llm, chart_service, dasha_service, transit_service, profile_service, retriever):
    return Orchestrator(
        llm=llm,
        context_builder=ContextBuilder(),
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
        retriever=retriever,
    )


@pytest.mark.asyncio
async def test_orchestrator_with_no_retriever_omits_retrieved_knowledge(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "ok"
    orch = _build(llm, chart_service, dasha_service, transit_service, profile_service, None)
    result = await orch.answer(
        profile_id=OWNED_PROFILE, user_id=AUTH_USER,
        question="Explain Saturn in my chart",
    )
    assert "RETRIEVED_KNOWLEDGE" not in result.data_used
    assert result.sources == []


@pytest.mark.asyncio
async def test_orchestrator_includes_retrieved_chunks_in_prompt(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    retriever = _FakeRetriever([
        {
            "id": 1,
            "title": "BPHS Vol I",
            "content": "Saturn in the 10th house gives authority.",
            "source": "bphs",
            "chapter": "21",
            "chapter_title": "Effects Of The 10th House",
            "sloka": "5",
            "page": 178,
        }
    ])
    llm.response_text = "Saturn in the 10th gives authority [1]."
    orch = _build(llm, chart_service, dasha_service, transit_service, profile_service, retriever)

    result = await orch.answer(
        profile_id=OWNED_PROFILE, user_id=AUTH_USER,
        question="Explain Saturn in my chart",
    )
    assert retriever.calls == 1
    assert "RETRIEVED_KNOWLEDGE" in result.data_used
    assert result.sources[0]["title"] == "BPHS Vol I"
    assert result.sources[0]["id"] == 1
    assert result.sources[0]["cited"] is True
    assert result.sources[0]["label"] == (
        "BPHS Vol I, Ch. 21 (Effects Of The 10th House), sloka 5, p. 178"
    )
    assert result.message_id.startswith("msg_")
    user_prompt = llm.calls[0]["messages"][-1]["content"]
    assert "Saturn in the 10th house gives authority" in user_prompt
    assert "REFERENCE PASSAGES" in user_prompt
    assert "[1] BPHS Vol I" in user_prompt
    assert "Ch. 21" not in user_prompt
    assert "sloka 5" not in user_prompt


@pytest.mark.asyncio
async def test_orchestrator_retriever_failure_is_swallowed(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    class _FailingRetriever:
        async def query_for_prompt(self, question):
            return []

    llm.response_text = "ok"
    orch = _build(llm, chart_service, dasha_service, transit_service, profile_service, _FailingRetriever())
    result = await orch.answer(
        profile_id=OWNED_PROFILE, user_id=AUTH_USER,
        question="Explain Saturn in my chart",
    )
    assert "RETRIEVED_KNOWLEDGE" not in result.data_used
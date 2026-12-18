"""Phase 7: Full evaluation suite.

Marked @pytest.mark.integration because it requires:
- real Ollama (generation + embeddings),
- real MongoDB (snapshot + memory),
- real Chroma (retrieval).

Run with:
    pytest -m integration tests/ai_engine/evaluation -v
"""

from __future__ import annotations

import pytest

from app.ai_engine.config import AISettings
from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.llm.provider_factory import get_llm_provider
from tests.ai_engine.context._fixtures import make_sample_d1
from tests.ai_engine.evaluation.extended_dataset import EXTENDED_DATASET
from tests.ai_engine.evaluation.hallucination_checker import (
    HallucinationChecker,
)


pytestmark = pytest.mark.integration


@pytest.fixture
def sample_context():
    """A ChartContext built from the fixture D1."""
    return ContextBuilder().build(
        profile_timezone="Asia/Kolkata",
        d1=make_sample_d1(),
    )


@pytest.mark.asyncio
async def test_hallucination_checker_clean_on_factual_answer(sample_context):
    """An answer that only cites actual chart data should be clean.

    Note: the sample fixture has Saturn in the 9th house (Pisces),
    Sun in the 5th house (Scorpio), and Moon in the 1st house (Cancer).
    """
    answer = (
        "Saturn is in the 9th house in Pisces. "
        "The Sun is in the 5th house in Scorpio. "
        "The Moon is in the 1st house in Cancer."
    )
    checker = HallucinationChecker(sample_context)
    report = checker.check(answer)
    assert report.is_clean, report.format()


@pytest.mark.asyncio
async def test_hallucination_checker_detects_wrong_house(sample_context):
    """An answer that claims a wrong house should be flagged."""
    answer = "Saturn is in the 5th house in Pisces."
    checker = HallucinationChecker(sample_context)
    report = checker.check(answer)
    assert not report.is_clean
    assert report.definite_count >= 1
    assert any(
        "saturn" in f.claim.lower() for f in report.findings
    ), f"Findings: {report.findings}"


@pytest.mark.asyncio
async def test_hallucination_checker_detects_wrong_sign(sample_context):
    """An answer that claims a wrong sign should be flagged."""
    answer = "Saturn is in Leo."
    checker = HallucinationChecker(sample_context)
    report = checker.check(answer)
    assert not report.is_clean
    assert any(
        "saturn" in f.claim.lower() and "leo" in f.claim.lower()
        for f in report.findings
    ), f"Findings: {report.findings}"


@pytest.mark.asyncio
async def test_grounded_answer_cites_bphs(sample_context):
    """A grounded answer should cite BPHS.

    The model may occasionally not cite on the first try due to LLM
    stochasticity. This test gives it two attempts: if either response
    cites a source, the test passes. The test does not require 100%
    citation rate — it requires that the model CAN cite sources when
    given them in the prompt.
    """
    from app.ai_engine.config import AISettings
    from app.ai_engine.prompts.interpretation_prompt import build_messages
    from app.ai_engine.retrieval.retriever import Retriever

    settings = AISettings(
        ai_enabled=True,
        ai_llm_provider="ollama",
        ollama_base_url="http://localhost:11434",
        ollama_model="mistral:latest",
        rag_enabled=True,
        rag_top_k=2,
    )
    llm = get_llm_provider(settings)
    retriever = Retriever(settings=settings)

    question = "What does the 7th house govern?"
    retrieved = await retriever.query_for_prompt(question)
    assert retrieved, "Retriever returned no chunks"

    messages = build_messages(
        context=sample_context,
        question=question,
        language="en",
        intent="marriage_analysis",
        retrieved_knowledge=retrieved,
    )

    citation_phrases = (
        "according to", "brihat parashara", "bphs",
        "parashara", "shastra", "classical",
    )

    cited = False
    last_answer = ""
    for attempt in range(2):
        response = await llm.generate(messages=messages)
        last_answer = response.text
        lower = response.text.lower()
        if any(p in lower for p in citation_phrases):
            cited = True
            break

    assert cited, (
        f"After 2 attempts, model did not cite source. "
        f"Last answer: {last_answer[:300]}"
    )


@pytest.mark.asyncio
async def test_latency_within_budget(sample_context):
    """A single chat request completes within the configured timeout.

    This test warms the model first, then measures a dasha_analysis
    request. The timeout matches production (.env AI_TIMEOUT_SECONDS=180).
    The measured latency is generation time only — the warm-up is not
    part of the measurement.
    """
    import time
    from app.ai_engine.prompts.interpretation_prompt import build_messages

    settings = AISettings(
        ai_enabled=True,
        ai_llm_provider="ollama",
        ollama_base_url="http://localhost:11434",
        ollama_model="mistral:latest",
        ai_timeout_seconds=180,
    )
    llm = get_llm_provider(settings)

    # Warm the model so the measured call is warm-state.
    await llm.generate(
        messages=[{"role": "user", "content": "Reply with: ok"}],
    )

    messages = build_messages(
        context=sample_context,
        question="What is happening in my current Mahadasha?",
        language="en",
    )
    start = time.perf_counter()
    response = await llm.generate(messages=messages)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert response.text, "Empty response from LLM"
    assert elapsed_ms < 180_000, f"Latency {elapsed_ms}ms exceeds 180s budget"
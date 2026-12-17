from __future__ import annotations

import pytest

from app.ai_engine.config import AISettings
from app.ai_engine.retrieval.retriever import Retriever
from tests.ai_engine.retrieval.evaluation.dataset import EVAL_DATASET
from tests.ai_engine.retrieval.evaluation.runner import run_evaluation

pytestmark = pytest.mark.integration


@pytest.fixture
def real_retriever() -> Retriever:
    settings = AISettings(
        rag_enabled=True,
        rag_top_k=2,
        rag_min_relevance=0.5,
    )
    return Retriever(settings=settings)


@pytest.mark.asyncio
async def test_retrieval_hit_rate_above_threshold(real_retriever):
    report = await run_evaluation(real_retriever)
    print(report.format())

    assert report.total == len(EVAL_DATASET)
    assert report.hit_rate >= 0.70, (
        f"Hit rate too low: {report.hit_rate:.0%}. "
        f"See per-question details above."
    )


@pytest.mark.asyncio
async def test_retrieval_returns_chunks_for_most_questions(real_retriever):
    report = await run_evaluation(real_retriever)
    misses = [r for r in report.results if r.retrieved_count == 0]
    assert len(misses) <= 2, (
        f"Too many questions returned zero chunks: {misses}"
    )
"""Compare grounded (RAG enabled) vs ungrounded (RAG disabled) answers.

For each question in the extended dataset:
1. Generate an answer with RAG enabled.
2. Generate an answer with RAG disabled.
3. Check both for hallucinations.
4. Check whether the grounded answer cites BPHS content.

The comparison is qualitative — the report shows both answers and the
hallucination counts, and the reviewer can judge whether grounding
improved faithfulness. It is not a formal scoring metric because
"better" is hard to quantify for astrology interpretations.

The automated signal is:
- Grounded answers should cite BPHS (source citation).
- Grounded answers should have fewer definite hallucinations.
- Grounded answers should mention specific classical terms (Kala,
  Bhava, etc.) that the RAG retrieval supplied.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.evaluation.hallucination_checker import HallucinationChecker
from app.ai_engine.llm.base import LLMProvider
from app.ai_engine.prompts.interpretation_prompt import build_messages

logger = logging.getLogger(__name__)


@dataclass
class ComparisonResult:
    question: str
    grounded_answer: str
    ungrounded_answer: str
    grounded_hallucinations: int
    ungrounded_hallucinations: int
    grounded_cites_source: bool
    grounded_has_retrieved_content: bool


@dataclass
class ComparisonReport:
    results: list[ComparisonResult] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def grounded_clean_count(self) -> int:
        return sum(1 for r in self.results if r.grounded_hallucinations == 0)

    @property
    def ungrounded_clean_count(self) -> int:
        return sum(1 for r in self.results if r.ungrounded_hallucinations == 0)

    @property
    def grounded_cites_count(self) -> int:
        return sum(1 for r in self.results if r.grounded_cites_source)

    def format(self) -> str:
        lines = [
            f"Grounded vs ungrounded comparison over {self.total} questions",
            f"  Grounded clean (no hallucinations):   "
            f"{self.grounded_clean_count}/{self.total}",
            f"  Ungrounded clean:                     "
            f"{self.ungrounded_clean_count}/{self.total}",
            f"  Grounded cites BPHS:                  "
            f"{self.grounded_cites_count}/{self.total}",
        ]
        return "\n".join(lines)


async def run_comparison(
    llm: LLMProvider,
    context: Any,
    questions: list[str],
) -> ComparisonReport:
    """Run grounded vs ungrounded comparison for each question."""
    builder = ContextBuilder()
    checker = HallucinationChecker(context)
    report = ComparisonReport()

    for question in questions:
        # Grounded: with retrieved knowledge
        retrieved = await _retrieve_grounded(question)
        messages_grounded = build_messages(
            context=context,
            question=question,
            language="en",
            retrieved_knowledge=retrieved,
            intent=None,
        )
        response_grounded = await llm.generate(messages=messages_grounded)
        grounded_report = checker.check(response_grounded.text)

        # Ungrounded: no retrieved knowledge
        messages_ungrounded = build_messages(
            context=context,
            question=question,
            language="en",
            retrieved_knowledge=None,
            intent=None,
        )
        response_ungrounded = await llm.generate(messages=messages_ungrounded)
        ungrounded_report = checker.check(response_ungrounded.text)

        grounded_cites = any(
            phrase in response_grounded.text.lower()
            for phrase in ("according to", "brihat parashara", "bphs", "parashara")
        )

        report.results.append(
            ComparisonResult(
                question=question,
                grounded_answer=response_grounded.text,
                ungrounded_answer=response_ungrounded.text,
                grounded_hallucinations=grounded_report.definite_count,
                ungrounded_hallucinations=ungrounded_report.definite_count,
                grounded_cites_source=grounded_cites,
                grounded_has_retrieved_content=bool(retrieved),
            )
        )

    return report


async def _retrieve_grounded(question: str) -> list[dict]:
    """Retrieve BPHS chunks for the question, using the real retriever."""
    try:
        from app.ai_engine.retrieval.retriever import Retriever
        from app.ai_engine.config import AISettings

        retriever = Retriever(settings=AISettings(rag_enabled=True, rag_top_k=2))
        return await retriever.query_for_prompt(question)
    except Exception as exc:
        logger.warning("grounded comparison: retrieval failed: %s", exc)
        return []
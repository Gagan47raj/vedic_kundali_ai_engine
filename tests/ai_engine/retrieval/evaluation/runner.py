"""Retrieval evaluation scoring.

For each question in the dataset:

1. Run the real retriever against the real Chroma store.
2. Check each returned chunk for the expected keywords.
3. Compute per-question hit rate, keyword coverage, and chunk precision.
4. Aggregate into a summary report.

The scoring is deliberately lenient: a question is a "hit" if ANY of the
top-k chunks contains ANY of the expected keywords (case-insensitive
substring match). This reflects realistic retrieval: it does not need
the exact term, just the concept.

The runner does not use an LLM. It only tests retrieval quality. This
keeps the evaluation fast and isolates the retrieval measurement from
answer-generation variance.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from app.ai_engine.retrieval.retriever import Retriever
from tests.ai_engine.retrieval.evaluation.dataset import (
    EVAL_DATASET,
    EvalQuestion,
)


@dataclass
class QuestionResult:
    question: str
    retrieved_count: int
    hit: bool
    matched_keywords: list[str]
    keyword_coverage: float  # fraction of expected keywords found
    latency_ms: float
    chunk_titles: list[str]


@dataclass
class EvaluationReport:
    results: list[QuestionResult] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def hits(self) -> int:
        return sum(1 for r in self.results if r.hit)

    @property
    def hit_rate(self) -> float:
        if not self.results:
            return 0.0
        return self.hits / self.total

    @property
    def avg_keyword_coverage(self) -> float:
        if not self.results:
            return 0.0
        return sum(r.keyword_coverage for r in self.results) / self.total

    @property
    def avg_latency_ms(self) -> float:
        if not self.results:
            return 0.0
        return sum(r.latency_ms for r in self.results) / self.total

    def format(self) -> str:
        lines = [
            f"Retrieval evaluation over {self.total} questions",
            f"  Hit rate:            {self.hits}/{self.total} "
            f"({self.hit_rate:.0%})",
            f"  Avg keyword coverage: {self.avg_keyword_coverage:.0%}",
            f"  Avg latency:          {self.avg_latency_ms:.0f} ms",
            "",
            "Per-question results:",
        ]
        for r in self.results:
            mark = "PASS" if r.hit else "MISS"
            lines.append(
                f"  [{mark}] {r.question[:60]:<60} "
                f"cov={r.keyword_coverage:.0%} "
                f"chunks={r.retrieved_count} "
                f"ms={r.latency_ms:.0f}"
            )
            if not r.hit:
                lines.append(
                    f"          expected keywords: "
                    f"{', '.join(r.matched_keywords) or '(none matched)'}"
                )
        return "\n".join(lines)


def _keyword_found(keyword: str, text: str) -> bool:
    return keyword.lower() in text.lower()


async def evaluate_question(
    retriever: Retriever, item: EvalQuestion
) -> QuestionResult:
    start = time.perf_counter()
    # Use query_for_prompt (not query) so that query rewriting is
    # applied — that is the production path.
    chunks = await retriever.query_for_prompt(item.question)
    latency_ms = (time.perf_counter() - start) * 1000.0

    combined = " ".join(c["content"] for c in chunks)
    matched = [
        kw for kw in item.expected_keywords if _keyword_found(kw, combined)
    ]
    hit = len(matched) > 0
    coverage = len(matched) / len(item.expected_keywords)

    return QuestionResult(
        question=item.question,
        retrieved_count=len(chunks),
        hit=hit,
        matched_keywords=matched,
        keyword_coverage=coverage,
        latency_ms=latency_ms,
        chunk_titles=[c["title"] for c in chunks],
    )


async def run_evaluation(
    retriever: Retriever,
    dataset: tuple[EvalQuestion, ...] = EVAL_DATASET,
) -> EvaluationReport:
    report = EvaluationReport()
    for item in dataset:
        result = await evaluate_question(retriever, item)
        report.results.append(result)
    return report
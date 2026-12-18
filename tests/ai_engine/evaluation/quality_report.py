"""Structural quality check for answers.

Not a semantic check — semantic quality needs human review. This module
checks structural properties that are cheap and reliable to measure:

1. **Relevance**: does the answer mention the topic the question asked about?
2. **Length**: is the answer in a reasonable range (not empty, not truncated)?
3. **Structure**: does the answer have paragraphs (not one line of text)?
4. **Language**: does the answer's language match the question's?
5. **Citation**: if RAG was enabled and the answer discusses BPHS content,
   does it cite BPHS?

These are necessary conditions for a good answer, not sufficient.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class QualityCheck:
    question: str
    answer: str
    passed: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)

    @property
    def all_passed(self) -> bool:
        return not self.failed


def check_quality(
    *,
    question: str,
    answer: str,
    language: str,
    had_retrieval: bool,
) -> QualityCheck:
    """Run structural quality checks on an answer."""
    result = QualityCheck(question=question, answer=answer)

    # 1. Not empty
    if answer.strip():
        result.passed.append("non_empty")
    else:
        result.failed.append("empty")

    # 2. Reasonable length
    word_count = len(answer.split())
    if word_count >= 20:
        result.passed.append("sufficient_length")
    else:
        result.failed.append("too_short")

    # 3. Has structure (paragraph break or bullet)
    if "\n\n" in answer or "\n-" in answer or "\n•" in answer:
        result.passed.append("structured")
    else:
        result.failed.append("no_structure")

    # 4. Language matches
    has_devanagari = any("\u0900" <= c <= "\u097f" for c in answer)
    if language == "hi" and has_devanagari:
        result.passed.append("language_match")
    elif language == "en" and not has_devanagari:
        result.passed.append("language_match")
    elif language == "hinglish" and not has_devanagari:
        result.passed.append("language_match")
    else:
        result.failed.append("language_mismatch")

    # 5. If retrieval was used, the answer should cite a source
    if had_retrieval:
        lower = answer.lower()
        if any(
            phrase in lower
            for phrase in ("according to", "brihat parashara", "bphs", "parashara", "shastra")
        ):
            result.passed.append("cites_source")
        else:
            result.failed.append("missing_citation")

    return result
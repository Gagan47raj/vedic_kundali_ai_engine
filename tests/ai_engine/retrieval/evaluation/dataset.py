"""Retrieval evaluation dataset.

Each entry is a question a real user would ask, plus:

- expected_keywords: terms that should appear in a relevant BPHS chunk.
  These are the signal that the right passage was retrieved.
- expected_source: which ingested source should provide it.

The keywords are deliberately broad (multiple synonyms) so that a
chunk containing "marriage" OR "spouse" OR "Kalatra" counts as a hit.
This matches how retrieval actually works: it does not need the exact
word from the question, just the concept.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EvalQuestion:
    question: str
    expected_keywords: tuple[str, ...]
    expected_source: str = "BPHS_Vol1"


EVAL_DATASET: tuple[EvalQuestion, ...] = (
    EvalQuestion(
        question="What does the 7th house govern?",
        expected_keywords=(
            "marriage", "spouse", "partner", "Kalatra", "wife", "husband",
        ),
    ),
    EvalQuestion(
        question="When will I get married?",
        expected_keywords=(
            "marriage", "spouse", "7th", "Kalatra", "Venus", "Jupiter",
        ),
    ),
    EvalQuestion(
        question="What does the 10th house represent?",
        expected_keywords=(
            "10th", "career", "Karma", "profession", "occupation", "fame",
        ),
    ),
    EvalQuestion(
        question="How will my career develop?",
        expected_keywords=(
            "career", "10th", "profession", "Karma", "Saturn", "occupation",
        ),
    ),
    EvalQuestion(
        question="What is the effect of Saturn in the 10th house?",
        expected_keywords=(
            "Saturn", "10th", "career", "Karma", "authority", "profession",
        ),
    ),
    EvalQuestion(
        question="What does Saturn in the 1st house indicate?",
        expected_keywords=(
            "Saturn", "1st", "ascendant", "Lagna", "body", "self",
        ),
    ),
    EvalQuestion(
        question="What does Jupiter in the 5th house mean?",
        expected_keywords=(
            "Jupiter", "5th", "children", "Putra", "education", "intelligence",
        ),
    ),
    EvalQuestion(
        question="What are the effects of the Sun in the 1st house?",
        expected_keywords=(
            "Sun", "1st", "ascendant", "Lagna", "self", "authority",
        ),
    ),
    EvalQuestion(
        question="What does Venus in the 7th house mean?",
        expected_keywords=(
            "Venus", "7th", "marriage", "spouse", "partner", "love",
        ),
    ),
    EvalQuestion(
        question="What does Mars in the 10th house indicate?",
        expected_keywords=(
            "Mars", "10th", "career", "Karma", "courage", "profession",
        ),
    ),
    EvalQuestion(
        question="What is the meaning of the 4th house?",
        expected_keywords=(
            "4th", "mother", "home", "property", "Matru", "happiness",
        ),
    ),
    EvalQuestion(
        question="What is the significance of the 5th house?",
        expected_keywords=(
            "5th", "children", "Putra", "education", "creativity", "intelligence",
        ),
    ),
    EvalQuestion(
        question="What does the 8th house represent?",
        expected_keywords=(
            "8th", "death", "longevity", "Ayu", "inheritance", "transformation",
        ),
    ),
    EvalQuestion(
        question="What is the role of the Moon in the chart?",
        expected_keywords=(
            "Moon", "Chandra", "mind", "emotions", "mother", "Manas",
        ),
    ),
    EvalQuestion(
        question="What is the significance of the ascendant?",
        expected_keywords=(
            "ascendant", "Lagna", "1st", "self", "body", "personality",
        ),
    ),
    EvalQuestion(
        question="What are Nakshatras?",
        expected_keywords=(
            "Nakshatra", "constellation", "lunar", "27", "star",
        ),
    ),
    EvalQuestion(
        question="What is a Raja Yoga?",
        expected_keywords=(
            "Raja", "yoga", "king", "Kendra", "Trikona", "lord",
        ),
    ),
    EvalQuestion(
        question="What is a Dhana Yoga?",
        expected_keywords=(
            "Dhana", "wealth", "money", "2nd", "11th", "lord",
        ),
    ),
    EvalQuestion(
        question="What is Kaal Sarp Dosha?",
        expected_keywords=(
            "Kaal", "Sarp", "Rahu", "Ketu", "dosha", "serpent",
        ),
    ),
    EvalQuestion(
        question="What is the effect of Rahu in the 1st house?",
        expected_keywords=(
            "Rahu", "1st", "ascendant", "Lagna", "illusion", "foreign",
        ),
    ),
)
"""Intent resolution tests."""

from __future__ import annotations

import pytest

from app.ai_engine.context.context_resolver import resolve_intent


@pytest.mark.parametrize(
    "question, expected_intent",
    [
        ("When will I get married?", "marriage_analysis"),
        ("How will my love life be?", "marriage_analysis"),
        ("Meri shaadi kab hogi?", "marriage_analysis"),
        ("How will my career be?", "career_analysis"),
        ("Naukri kab lagegi?", "career_analysis"),
        ("Explain Saturn in my chart.", "planet_analysis"),
        ("Shani ka prabhav kya hai?", "planet_analysis"),
        ("What is happening in my current Mahadasha?", "dasha_analysis"),
        ("Abhi kaun sa dasha chal raha hai?", "dasha_analysis"),
        ("What should I expect next year?", "yearly_forecast"),
        ("Do I have Raj Yoga?", "yoga_analysis"),
        ("Do I have kaal sarp dosha?", "yoga_analysis"),
        ("What are my current transits?", "transit_analysis"),
        ("How will the Saturn transit affect me?", "transit_analysis"),
    ],
)
def test_intent_classification(question, expected_intent):
    result = resolve_intent(question)
    assert result.intent == expected_intent
    assert result.confidence > 0.0


def test_marriage_requires_d9_and_dasha():
    result = resolve_intent("When will I get married?")
    r = result.requirements
    assert r.needs_d1
    assert r.needs_d9
    assert r.needs_active_dasha
    assert r.needs_dasha_timeline
    assert r.needs_transit_houses
    # Must not over-fetch.
    assert r.needs_d10 is False


def test_career_requires_d10_not_d9():
    result = resolve_intent("How will my career be?")
    r = result.requirements
    assert r.needs_d10
    assert r.needs_d9 is False


def test_planet_analysis_extracts_planet():
    result = resolve_intent("Explain Saturn in my first house")
    assert result.intent == "planet_analysis"
    assert "SATURN" in result.requirements.target_planets


def test_general_question_is_minimal():
    result = resolve_intent("Tell me about my chart")
    assert result.intent == "general_question"
    assert result.requirements.needs_d1
    # No dasha, no transits.
    assert result.requirements.needs_active_dasha is False
    assert result.requirements.needs_transit_houses is False


def test_empty_question_does_not_raise():
    result = resolve_intent("")
    assert result.intent == "general_question"
    assert result.confidence == 0.0


def test_language_detection_devanagari():
    result = resolve_intent("मेरी शादी कब होगी?")
    assert result.language == "hi"


def test_language_detection_hinglish():
    result = resolve_intent("meri shaadi kab hogi")
    assert result.language == "hinglish"


def test_language_detection_english():
    result = resolve_intent("When will I get married?")
    assert result.language == "en"


def test_explicit_language_override():
    result = resolve_intent("When will I get married?", requested_language="hi")
    assert result.language == "hi"
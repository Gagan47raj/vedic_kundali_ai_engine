"""Tests for intent-specific focus blocks in build_messages."""

from __future__ import annotations

from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.prompts.interpretation_prompt import build_messages
from tests.ai_engine.context._fixtures import make_sample_d1


def _sample_context():
    return ContextBuilder().build(
        profile_timezone="Asia/Kolkata", d1=make_sample_d1()
    )


def test_marriage_intent_focus_block_present():
    messages = build_messages(
        context=_sample_context(),
        question="When will I get married?",
        language="en",
        intent="marriage_analysis",
    )
    user_content = messages[-1]["content"]
    assert "INTENT-SPECIFIC FOCUS (marriage_analysis)" in user_content
    assert "7th house" in user_content
    assert "D9" in user_content


def test_career_intent_focus_block_present():
    messages = build_messages(
        context=_sample_context(),
        question="How will my career develop?",
        language="en",
        intent="career_analysis",
    )
    user_content = messages[-1]["content"]
    assert "INTENT-SPECIFIC FOCUS (career_analysis)" in user_content
    assert "10th house" in user_content
    assert "D10" in user_content


def test_yoga_intent_focus_block_present():
    messages = build_messages(
        context=_sample_context(),
        question="Do I have Raj Yoga?",
        language="en",
        intent="yoga_analysis",
    )
    user_content = messages[-1]["content"]
    assert "INTENT-SPECIFIC FOCUS (yoga_analysis)" in user_content
    assert "yoga combinations" in user_content


def test_dasha_intent_focus_block_present():
    messages = build_messages(
        context=_sample_context(),
        question="What is happening in my Mahadasha?",
        language="en",
        intent="dasha_analysis",
    )
    user_content = messages[-1]["content"]
    assert "INTENT-SPECIFIC FOCUS (dasha_analysis)" in user_content
    assert "Mahadasha" in user_content


def test_general_intent_has_focus_block():
    """general_question also has a focus block."""
    messages = build_messages(
        context=_sample_context(),
        question="Tell me about my chart",
        language="en",
        intent="general_question",
    )
    user_content = messages[-1]["content"]
    assert "INTENT-SPECIFIC FOCUS (general_question)" in user_content


def test_no_intent_no_focus_block():
    messages = build_messages(
        context=_sample_context(),
        question="Tell me about my chart",
        language="en",
    )
    user_content = messages[-1]["content"]
    assert "INTENT-SPECIFIC FOCUS" not in user_content


def test_unknown_intent_no_focus_block():
    messages = build_messages(
        context=_sample_context(),
        question="Tell me about my chart",
        language="en",
        intent="something_else",
    )
    user_content = messages[-1]["content"]
    assert "INTENT-SPECIFIC FOCUS" not in user_content
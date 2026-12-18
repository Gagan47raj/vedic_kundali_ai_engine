"""Query rewriter tests."""

from __future__ import annotations

from app.ai_engine.retrieval.query_rewriter import rewrite_query


def test_career_question_is_expanded_with_karma():
    result = rewrite_query("How will my career develop?")
    assert "Karma" in result
    assert "10th house" in result
    assert "profession" in result


def test_marriage_question_is_expanded_with_kalatra():
    result = rewrite_query("When will I get married?")
    assert "Kalatra" in result
    assert "7th house" in result
    assert "spouse" in result


def test_money_question_is_expanded_with_dhana():
    result = rewrite_query("Tell me about my money and wealth")
    assert "Dhana" in result
    assert "2nd house" in result


def test_hindi_question_is_still_expanded():
    result = rewrite_query("Meri shaadi kab hogi?")
    assert "Kalatra" in result
    assert "7th house" in result


def test_multiple_rules_compose():
    result = rewrite_query("Tell me about career and marriage")
    assert "Karma" in result
    assert "Kalatra" in result
    assert "10th house" in result
    assert "7th house" in result


def test_unmatched_question_is_unchanged():
    result = rewrite_query("What is the ascendant?")
    # "ascendant" matches the Lagna rule, so this WILL be expanded.
    # A truly unmatched question:
    result2 = rewrite_query("Are the stars aligned for me?")
    # "star" matches the Nakshatra rule. Let me use a question that
    # matches no rule.
    result3 = rewrite_query("Hello, how are you?")
    assert result3 == "Hello, how are you?"


def test_question_is_preserved_verbatim_at_start():
    """The original question must be preserved as a prefix."""
    original = "When will I get married?"
    result = rewrite_query(original)
    assert result.startswith(original)


def test_whitespace_is_stripped():
    result = rewrite_query("   career question   ")
    assert result.startswith("career question")
    assert "   " not in result  # no leading/trailing whitespace


def test_empty_question_returns_empty():
    assert rewrite_query("") == ""
    assert rewrite_query("   ") == ""


def test_no_duplicate_terms():
    """If two rules produce the same term, it should appear once."""
    result = rewrite_query("career profession")
    assert result.startswith("career profession")
    expansion = result[len("career profession"):].strip()

    # Both "career" rule and its own expansion include "profession".
    # The term should only appear once.
    assert expansion.count("profession") == 1

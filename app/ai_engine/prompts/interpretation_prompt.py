"""Build the user-turn prompt for one chat request.

The user turn has three sections:
  1. A short task description (interpret the question against the data).
  2. The structured chart context (JSON).
  3. The user's question.

Retrieved reference knowledge, when present (Phase 5), is inserted
between the chart context and the question, clearly labelled as
"Reference knowledge (general interpretation only)".

The system prompt is supplied separately via system_prompt.SYSTEM_PROMPT.
"""

from __future__ import annotations

import json
from typing import Any

from app.ai_engine.context.context_models import ChartContext
from app.ai_engine.llm.base import Message


def build_messages(
    *,
    context: ChartContext,
    question: str,
    language: str,
    retrieved_knowledge: list[dict[str, Any]] | None = None,
    conversation_history: list[dict] | None = None,
) -> list[Message]:
    """Return the messages list to send to the LLM.

    Parameters
    ----------
    context:
        Validated ChartContext from ContextBuilder.
    question:
        The user's raw question, already length-validated by the caller.
    language:
        'en' | 'hi' | 'hinglish'. Included in the prompt so the model
        commits to the requested response language.
    retrieved_knowledge:
        Optional RAG results. Phase 5 populates this; Phase 3 passes None.
        Each item must have at minimum {'title': str, 'content': str}.
        Metadata beyond that is preserved but not required by the prompt.

    Returns
    -------
    list[Message]
        System message is NOT included here — the caller prepends
        system_prompt.SYSTEM_PROMPT. This function returns the user turn
        only, so tests can assert its structure without duplicating the
        system prompt.
    """
    from app.ai_engine.prompts.system_prompt import SYSTEM_PROMPT

    chart_json = _serialize_context(context)
    knowledge_block = _serialize_knowledge(retrieved_knowledge)
    language_label = _language_label(language)

    sections: list[str] = []
    sections.append(
        "TASK: Interpret the user's question using the calculated chart "
        "data below. Follow every rule in the system prompt."
    )
    sections.append(f"RESPONSE LANGUAGE: {language_label}")

    sections.append("CALCULATED CHART DATA (JSON):\n" + chart_json)

    if knowledge_block is not None:
        sections.append(
            "REFERENCE KNOWLEDGE (general interpretation only, "
            "not user-specific facts):\n" + knowledge_block
        )

    sections.append("USER QUESTION:\n" + question.strip())

    user_turn = "\n\n".join(sections)

    result: list[Message] = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    for turn in conversation_history or []:
        role = turn["role"]
        if role not in ("user", "assistant"):
            continue
        result.append({"role": role, "content": turn["content"]})
    result.append({"role": "user", "content": user_turn})
    return result


def _serialize_context(context: ChartContext) -> str:
    """JSON-serialize the context.

    Uses model_dump(mode='json') so datetime fields become ISO strings
    and the payload is well-defined for the LLM. indent=2 makes the
    structure legible to the model and to a human debugging a prompt.
    """
    return json.dumps(
        context.model_dump(mode="json"),
        separators=(",", ":"),   # compact
        ensure_ascii=False,
    )


def _serialize_knowledge(
    knowledge: list[dict[str, Any]] | None,
) -> str | None:
    """Render retrieved reference snippets with their titles.

    If a snippet lacks a title, label it generically. Never fabricate a
    source. Return None when there is nothing to show.
    """
    if not knowledge:
        return None
    lines: list[str] = []
    for i, item in enumerate(knowledge, start=1):
        title = item.get("title") or f"Reference {i}"
        content = (item.get("content") or "").strip()
        if not content:
            continue
        lines.append(f"[{i}] {title}\n{content}")
    if not lines:
        return None
    return "\n\n".join(lines)


def _language_label(language: str) -> str:
    mapping = {
        "en": "English",
        "hi": "Hindi (Devanagari)",
        "hinglish": "Hinglish (Roman-script Hindi mixed with English)",
    }
    return mapping.get(language, "the same language as the user's question")
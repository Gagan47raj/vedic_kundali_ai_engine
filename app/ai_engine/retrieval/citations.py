"""Turn retrieved passages into API-facing source references.

The LLM is told to cite passages as [1], [2] ... in its answer. After
generation we parse those markers and return ONLY the passages the model
actually cited. This replaces "every retrieved chunk is a source", which
made the frontend show citations the answer never used.
"""

from __future__ import annotations

import re
from typing import Any

_MARKER_RE = re.compile(r"\[(\d{1,2})\]")


def format_label(p: dict[str, Any]) -> str:
    """Human label, e.g. 'BPHS Vol I, Ch. 24 (Effects Of The Bhava Lords), sloka 4, p. 205'."""
    parts = [p.get("title") or "Reference"]
    ch = p.get("chapter")
    if ch:
        ch_title = p.get("chapter_title")
        parts.append(f"Ch. {ch}" + (f" ({ch_title})" if ch_title else ""))
    if p.get("sloka"):
        parts.append(f"sloka {p['sloka']}")
    if p.get("page"):
        parts.append(f"p. {p['page']}")
    return ", ".join(parts)


def to_source_ref(p: dict[str, Any], *, cited: bool) -> dict[str, Any]:
    content = (p.get("content") or "").strip()
    snippet = content if len(content) <= 300 else content[:297].rstrip() + "..."
    return {
        "id": p.get("id"),
        "title": p.get("title", ""),
        "source": p.get("source", ""),
        "chapter": p.get("chapter"),
        "chapter_title": p.get("chapter_title"),
        "sloka": p.get("sloka"),
        "page": p.get("page"),
        "kind": p.get("kind"),
        "score": p.get("score"),
        "label": format_label(p),
        "snippet": snippet,
        "cited": cited,
    }


def cited_ids(answer: str, valid_ids: set[int]) -> list[int]:
    """Passage ids referenced as [n] in the answer, in order of first use."""
    seen: list[int] = []
    for m in _MARKER_RE.finditer(answer or ""):
        n = int(m.group(1))
        if n in valid_ids and n not in seen:
            seen.append(n)
    return seen


def build_sources(
    passages: list[dict[str, Any]], answer: str
) -> list[dict[str, Any]]:
    """Sources the answer actually cites (cited=True), de-duplicated.

    If the model cited nothing, return [] on purpose: no citation is more
    honest than attaching passages the answer did not use.
    """
    by_id = {p["id"]: p for p in passages if p.get("id") is not None}
    ids = cited_ids(answer, set(by_id))
    return [to_source_ref(by_id[i], cited=True) for i in ids]


def build_candidate_sources(
    passages: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """All retrieved passages, flagged cited=False (shown before the answer)."""
    return [to_source_ref(p, cited=False) for p in passages]

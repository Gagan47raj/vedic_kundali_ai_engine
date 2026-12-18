"""Retriever tests with mocked embedder and store."""

from __future__ import annotations

import pytest

from app.ai_engine.config import AISettings
from app.ai_engine.retrieval.retriever import Retriever


class _FakeEmbedder:
    async def embed(self, text: str) -> list[float]:
        return [1.0, 0.0, 0.0]


class _FakeStore:
    def __init__(self, results):
        self._results = results

    def count(self) -> int:
        return 1 if self._results else 0

    def query(self, *, embedding, top_k, where=None):
        return {
            "documents": [[r["text"] for r in self._results]],
            "metadatas": [[
                {"title": r["title"], "source": r["source"]}
                for r in self._results
            ]],
            "distances": [[r["distance"] for r in self._results]],
        }


@pytest.mark.asyncio
async def test_retriever_disabled_returns_empty():
    settings = AISettings(rag_enabled=False)
    r = Retriever(
        embedder=_FakeEmbedder(),
        store=_FakeStore([{"text": "x", "title": "t", "source": "s", "distance": 0.1}]),
        settings=settings,
    )
    assert await r.query("q") == []


@pytest.mark.asyncio
async def test_retriever_filters_by_relevance():
    settings = AISettings(rag_enabled=True, rag_min_relevance=0.5)
    results = [
        {"text": "high", "title": "t", "source": "s", "distance": 0.1},
        {"text": "low", "title": "t", "source": "s", "distance": 0.8},
    ]
    r = Retriever(
        embedder=_FakeEmbedder(),
        store=_FakeStore(results),
        settings=settings,
    )
    chunks = await r.query("q")
    assert [c.text for c in chunks] == ["high"]

@pytest.mark.asyncio
async def test_query_for_prompt_uses_rewritten_query():
    """The retriever applies query rewriting before embedding."""
    captured: list[str] = []

    class _RecordingEmbedder:
        async def embed(self, text: str) -> list[float]:
            captured.append(text)
            return [1.0, 0.0, 0.0]

    class _NonEmptyStore:
        def count(self) -> int:
            return 1

        def query(self, *, embedding, top_k, where=None):
            return {
                "documents": [["irrelevant"]],
                "metadatas": [[{"title": "t", "source": "s"}]],
                "distances": [[0.9]],  # above threshold; filtered out
            }

    settings = AISettings(rag_enabled=True, rag_top_k=2, rag_min_relevance=0.5)
    retriever = Retriever(
        embedder=_RecordingEmbedder(),
        store=_NonEmptyStore(),
        settings=settings,
    )

    await retriever.query_for_prompt("How will my career develop?")

    assert len(captured) == 1
    assert "Karma" in captured[0]
    assert "10th house" in captured[0]
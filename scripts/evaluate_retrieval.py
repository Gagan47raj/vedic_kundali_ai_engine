"""CLI: run retrieval evaluation and print the report.

Usage:
    python scripts/evaluate_retrieval.py

Requires:
- RAG_ENABLED=true
- Chroma store populated (run ingest_knowledge.py first)
- Ollama serving nomic-embed-text
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ai_engine.config import AISettings
from app.ai_engine.retrieval.retriever import Retriever
from tests.ai_engine.retrieval.evaluation.runner import run_evaluation


async def main() -> None:
    settings = AISettings(
        rag_enabled=True,
        rag_top_k=2,
        rag_min_relevance=0.5,
    )
    retriever = Retriever(settings=settings)
    report = await run_evaluation(retriever)
    print(report.format())

    if report.hit_rate < 0.70:
        print(
            "\n⚠ Hit rate below 70%. Consider:\n"
            "  - Ingesting more sources (Saravali, Phaladeepika)\n"
            "  - Query rewriting (expanding user questions with synonyms)\n"
            "  - Increasing RAG_TOP_K or lowering RAG_MIN_RELEVANCE",
            file=sys.stderr,
        )
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
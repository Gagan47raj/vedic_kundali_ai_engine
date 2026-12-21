"""CLI: ingest a text file into the RAG vector store.

Usage (BPHS Vol I, with chapter / sloka / page metadata for citations):
    python scripts/ingest_knowledge.py data/BPHS_Vol1.txt \
        --title "Brihat Parashara Hora Shastra Vol I" \
        --source BPHS_Vol1 --preset bphs-vol1

Re-running is safe: chunks of the same --source are replaced, not duplicated.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ai_engine.retrieval.document_processor import (  # noqa: E402
    BPHS_VOL1_CHAPTER_TITLES,
)
from app.ai_engine.retrieval.ingestion import ingest_file  # noqa: E402

PRESETS = {"bphs-vol1": BPHS_VOL1_CHAPTER_TITLES}


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument("--source", default=None)
    parser.add_argument("--chapter", default=None)
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        default=None,
        help="Known book layout; supplies clean chapter titles.",
    )
    args = parser.parse_args()

    if not args.path.exists():
        print(f"File not found: {args.path}", file=sys.stderr)
        sys.exit(1)

    count = await ingest_file(
        path=args.path,
        source=args.source,
        title=args.title,
        chapter=args.chapter,
        chapter_titles=PRESETS.get(args.preset) if args.preset else None,
    )
    print(f"Ingested {count} chunks from {args.path}")


if __name__ == "__main__":
    asyncio.run(main())

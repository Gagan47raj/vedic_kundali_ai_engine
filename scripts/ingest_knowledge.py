"""CLI: ingest a text file into the RAG vector store.

Usage:
    python scripts/ingest_knowledge.py path/to/bphs.txt --title "BPHS Vol I"
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ai_engine.retrieval.ingestion import ingest_file


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument("--source", default=None)
    parser.add_argument("--chapter", default=None)
    args = parser.parse_args()

    if not args.path.exists():
        print(f"File not found: {args.path}", file=sys.stderr)
        sys.exit(1)

    count = await ingest_file(
        path=args.path,
        source=args.source,
        title=args.title,
        chapter=args.chapter,
    )
    print(f"Ingested {count} chunks from {args.path}")


if __name__ == "__main__":
    asyncio.run(main())
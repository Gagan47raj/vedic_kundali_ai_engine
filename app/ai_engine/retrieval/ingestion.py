"""Ingestion: load -> chunk -> embed -> store."""

from __future__ import annotations

from pathlib import Path

from app.ai_engine.retrieval.document_processor import (
    chunk_text,
    load_text,
)
from app.ai_engine.retrieval.embeddings import OllamaEmbedder
from app.ai_engine.retrieval.vector_store import ChromaVectorStore


async def ingest_file(
    *,
    path: Path,
    source: str | None = None,
    title: str | None = None,
    chapter: str | None = None,
    embedder: OllamaEmbedder | None = None,
    store: ChromaVectorStore | None = None,
) -> int:
    """Ingest one text file. Returns number of chunks added.

    Deletes any existing chunks for the same source first, so repeated
    ingestion of the same file does not duplicate.
    """
    embedder = embedder or OllamaEmbedder()
    store = store or ChromaVectorStore()

    source_name = source or path.stem
    text = load_text(path)
    chunks = chunk_text(
        text, source=source_name, title=title or source_name, chapter=chapter
    )
    if not chunks:
        return 0

    store.delete_source(source_name)

    embeddings = await embedder.embed_batch([c.text for c in chunks])
    store.add(
        ids=[c.id for c in chunks],
        embeddings=embeddings,
        documents=[c.text for c in chunks],
        metadatas=[c.metadata for c in chunks],
    )
    return len(chunks)
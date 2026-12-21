"""Ingestion: load -> chunk -> embed -> store."""

from __future__ import annotations

from pathlib import Path

from app.ai_engine.retrieval.document_processor import (
    chunk_document,
    load_text,
)
from app.ai_engine.retrieval.embeddings import OllamaEmbedder
from app.ai_engine.retrieval.vector_store import ChromaVectorStore

_ADD_BATCH = 256


async def ingest_file(
    *,
    path: Path,
    source: str | None = None,
    title: str | None = None,
    chapter: str | None = None,
    chapter_titles: dict[int, str] | None = None,
    embedder: OllamaEmbedder | None = None,
    store: ChromaVectorStore | None = None,
) -> int:
    """Ingest one text file. Returns number of chunks added.

    BPHS-style scans are parsed into sloka / commentary chunks that carry
    chapter, sloka and page metadata; other text falls back to paragraph
    chunking.

    Order matters: everything is embedded BEFORE the old chunks are
    deleted. If Ollama fails half-way, the existing corpus stays intact
    (previously it was deleted first and a failure left the store empty).
    Re-ingesting the same file replaces its chunks, so it never duplicates.
    """
    embedder = embedder or OllamaEmbedder()
    store = store or ChromaVectorStore()

    source_name = source or path.stem
    text = load_text(path)
    chunks = chunk_document(
        text,
        source=source_name,
        title=title or source_name,
        chapter=chapter,
        chapter_titles=chapter_titles,
    )
    if not chunks:
        return 0

    # May raise (Ollama down). Nothing has been modified yet if it does.
    embeddings = await embedder.embed_batch(
        [c.embed_text or c.text for c in chunks]
    )

    store.delete_source(source_name)
    for i in range(0, len(chunks), _ADD_BATCH):
        part = chunks[i : i + _ADD_BATCH]
        store.add(
            ids=[c.id for c in part],
            embeddings=embeddings[i : i + _ADD_BATCH],
            documents=[c.text for c in part],
            metadatas=[c.metadata for c in part],
        )
    return len(chunks)

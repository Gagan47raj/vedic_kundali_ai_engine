import pytest
from pathlib import Path

from app.ai_engine.retrieval.ingestion import ingest_file
from app.ai_engine.retrieval.vector_store import ChromaVectorStore
from app.ai_engine.config import AISettings


class _FakeEmbedder:
    async def embed_batch(self, texts):
        return [[float(i), 0.0, 0.0] for i in range(len(texts))]


@pytest.mark.asyncio
async def test_ingest_and_count(tmp_path):
    store = ChromaVectorStore(
        AISettings(
            rag_vector_store_path=str(tmp_path / "chroma"),
            rag_collection_name="test",
        )
    )
    file = tmp_path / "doc.txt"
    file.write_text("First paragraph.\n\nSecond paragraph.")
    count = await ingest_file(
        path=file,
        source="test_doc",
        title="Test Doc",
        embedder=_FakeEmbedder(),
        store=store,
    )
    assert count >= 1
    assert store.count() == count


@pytest.mark.asyncio
async def test_ingest_is_idempotent(tmp_path):
    store = ChromaVectorStore(
        AISettings(
            rag_vector_store_path=str(tmp_path / "chroma"),
            rag_collection_name="test2",
        )
    )
    file = tmp_path / "doc.txt"
    file.write_text("Paragraph.")
    await ingest_file(
        path=file, source="s", title="T",
        embedder=_FakeEmbedder(), store=store,
    )
    await ingest_file(
        path=file, source="s", title="T",
        embedder=_FakeEmbedder(), store=store,
    )
    # Second ingestion replaces; count stays the same.
    assert store.count() == 1

@pytest.mark.asyncio
async def test_failed_embedding_keeps_existing_chunks(tmp_path):
    """Ollama failing mid-ingest must not wipe the existing corpus."""
    store = ChromaVectorStore(
        AISettings(
            rag_vector_store_path=str(tmp_path / "chroma"),
            rag_collection_name="test3",
        )
    )
    file = tmp_path / "doc.txt"
    file.write_text("Paragraph.")
    await ingest_file(
        path=file, source="s", title="T",
        embedder=_FakeEmbedder(), store=store,
    )
    assert store.count() == 1

    class _Broken:
        async def embed_batch(self, texts):
            raise RuntimeError("ollama down")

    with pytest.raises(RuntimeError):
        await ingest_file(
            path=file, source="s", title="T", embedder=_Broken(), store=store,
        )
    assert store.count() == 1

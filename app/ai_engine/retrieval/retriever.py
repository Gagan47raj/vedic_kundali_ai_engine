"""Query the vector store for relevant knowledge chunks."""

from __future__ import annotations

from dataclasses import dataclass

from app.ai_engine.config import AISettings, get_ai_settings
from app.ai_engine.retrieval.embeddings import OllamaEmbedder
from app.ai_engine.retrieval.vector_store import ChromaVectorStore


@dataclass
class RetrievedChunk:
    text: str
    title: str
    source: str
    chapter: str | None
    distance: float  # 1 - cosine_similarity


class Retriever:
    def __init__(
        self,
        *,
        embedder: OllamaEmbedder | None = None,
        store: ChromaVectorStore | None = None,
        settings: AISettings | None = None,
    ) -> None:
        self._settings = settings or get_ai_settings()
        self._embedder = embedder or OllamaEmbedder(self._settings)
        self._store = store or ChromaVectorStore(self._settings)

    async def query(self, question: str) -> list[RetrievedChunk]:
        if not self._settings.rag_enabled:
            return []
        if self._store.count() == 0:
            return []
        embedding = await self._embedder.embed(question)
        result = self._store.query(
            embedding=embedding,
            top_k=self._settings.rag_top_k,
        )
        chunks: list[RetrievedChunk] = []
        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        dists = result.get("distances", [[]])[0]
        for text, meta, dist in zip(docs, metas, dists):
            if dist > (1 - self._settings.rag_min_relevance):
                continue
            chunks.append(
                RetrievedChunk(
                    text=text,
                    title=meta.get("title", ""),
                    source=meta.get("source", ""),
                    chapter=meta.get("chapter"),
                    distance=dist,
                )
            )
        return chunks

    async def query_for_prompt(
        self, question: str
    ) -> list[dict]:
        """Return retrieved chunks as dicts suitable for the prompt.

        Returns [] if RAG is disabled, the store is empty, or the query
        fails. Never raises — retrieval is a best-effort enhancement.
        """

        from app.ai_engine.retrieval.query_rewriter import rewrite_query

        try:
            expanded = rewrite_query(question)
            chunks = await self.query(expanded)
        except Exception as exc:  # noqa: BLE001
            import logging
            logging.getLogger(__name__).warning(
                "retriever: query failed: %s", exc
            )
            return []
        return [
            {
                "title": c.title,
                "content": c.text[:600],
                "source": c.source,
                "chapter": c.chapter,
            }
            for c in chunks
        ] 
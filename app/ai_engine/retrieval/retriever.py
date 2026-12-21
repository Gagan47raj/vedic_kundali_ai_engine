"""Query the vector store for relevant knowledge chunks."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.ai_engine.config import AISettings, get_ai_settings
from app.ai_engine.retrieval.embeddings import OllamaEmbedder
from app.ai_engine.retrieval.vector_store import ChromaVectorStore

logger = logging.getLogger(__name__)

# Passage text sent to the LLM. Chunks are <= ~1000 chars after the
# structured ingest, so this only guards against legacy oversized chunks.
MAX_PASSAGE_CHARS = 1100


@dataclass
class RetrievedChunk:
    text: str
    title: str
    source: str
    chapter: str | None
    distance: float  # 1 - cosine_similarity
    chapter_no: int | None = None
    chapter_title: str | None = None
    sloka: str | None = None
    page: int | None = None
    kind: str | None = None  # "sloka" | "commentary" | "text"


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
            meta = meta or {}
            chapter_no = meta.get("chapter")
            chunks.append(
                RetrievedChunk(
                    text=text,
                    title=meta.get("title", ""),
                    source=meta.get("source", ""),
                    chapter=str(chapter_no) if chapter_no is not None else None,
                    distance=dist,
                    chapter_no=chapter_no if isinstance(chapter_no, int) else None,
                    chapter_title=meta.get("chapter_title"),
                    sloka=meta.get("sloka"),
                    page=meta.get("page"),
                    kind=meta.get("kind"),
                )
            )
        return chunks

    async def query_for_prompt(self, question: str) -> list[dict]:
        """Return retrieved passages as dicts for the prompt and the API.

        Each passage has a stable 1-based ``id`` so the LLM can cite it as
        [n] and the server can map the marker back to full metadata.

        Returns [] if RAG is disabled, the store is empty, or the query
        fails. Never raises: retrieval is a best-effort enhancement.
        """
        from app.ai_engine.retrieval.query_rewriter import rewrite_query

        try:
            expanded = rewrite_query(question)
            chunks = await self.query(expanded)
        except Exception as exc:  # noqa: BLE001
            logger.warning("retriever: query failed: %s", exc)
            return []

        passages: list[dict] = []
        for i, c in enumerate(chunks, start=1):
            passages.append(
                {
                    "id": i,
                    "title": c.title,
                    "content": c.text[:MAX_PASSAGE_CHARS],
                    "source": c.source,
                    "chapter": c.chapter,
                    "chapter_title": c.chapter_title,
                    "sloka": c.sloka,
                    "page": c.page,
                    "kind": c.kind,
                    "score": round(max(0.0, 1.0 - c.distance), 3),
                }
            )
        return passages

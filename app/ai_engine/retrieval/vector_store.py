"""Chroma vector store wrapper.

Chroma is embedded (no server). It writes to a local directory.
The wrapper exposes only what the retriever and ingestion need:
add(), query(), delete_source(), count().
"""

from __future__ import annotations

from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.ai_engine.config import AISettings, get_ai_settings


class ChromaVectorStore:
    def __init__(self, settings: AISettings | None = None) -> None:
        self._settings = settings or get_ai_settings()
        Path(self._settings.rag_vector_store_path).mkdir(
            parents=True, exist_ok=True
        )
        self._client = chromadb.PersistentClient(
            path=self._settings.rag_vector_store_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=self._settings.rag_collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add(
        self,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict],
    ) -> None:
        self._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def query(
        self,
        *,
        embedding: list[float],
        top_k: int,
        where: dict | None = None,
    ) -> dict:
        return self._collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

    def delete_source(self, source: str) -> None:
        self._collection.delete(where={"source": source})

    def count(self) -> int:
        return self._collection.count()
"""Dense retrieval over the chunk index.

The collection is injected rather than created here, so the retriever is
unit-testable without a running Chroma instance: anything answering
`query(query_embeddings, n_results, where)` works.
"""

from __future__ import annotations

from dataclasses import dataclass

from .clients import EmbeddingClient

DEFAULT_TOP_K = 6


@dataclass(frozen=True)
class RetrievedChunk:
    id: str
    mevzuat_no: str
    law_title: str
    article_label: str | None
    article_number: int | None
    source_url: str
    text: str
    distance: float


class ChunkRetriever:
    def __init__(
        self,
        embedder: EmbeddingClient,
        collection,
        top_k: int = DEFAULT_TOP_K,
    ) -> None:
        self._embedder = embedder
        self._collection = collection
        self._top_k = top_k

    def retrieve(
        self,
        query: str,
        *,
        top_k: int | None = None,
        law_filter: str | None = None,
    ) -> list[RetrievedChunk]:
        """Embed the query and return the nearest chunks, best first."""
        k = top_k or self._top_k
        vector = self._embedder.embed([query])[0]
        result = self._collection.query(
            query_embeddings=[vector],
            n_results=k,
            where={"mevzuat_no": law_filter} if law_filter else None,
        )
        return self._to_chunks(result)

    @staticmethod
    def _to_chunks(result: dict) -> list[RetrievedChunk]:
        ids = result["ids"][0]
        documents = result["documents"][0]
        metadatas = result["metadatas"][0]
        distances = result["distances"][0]
        chunks: list[RetrievedChunk] = []
        for chunk_id, document, metadata, distance in zip(
            ids, documents, metadatas, distances, strict=False
        ):
            chunks.append(
                RetrievedChunk(
                    id=chunk_id,
                    mevzuat_no=metadata.get("mevzuat_no", ""),
                    law_title=metadata.get("law_title", ""),
                    article_label=metadata.get("article_label"),
                    article_number=metadata.get("article_number"),
                    source_url=metadata.get("source_url", ""),
                    text=document,
                    distance=distance,
                )
            )
        return chunks

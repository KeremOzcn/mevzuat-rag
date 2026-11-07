"""Build the Chroma vector index from ingestion output.

Embeddings come from the local Ollama bge-m3 model (ADR-0002/0004); the
collection uses cosine space. Already-embedded chunk ids are skipped, so
re-running after new ingestions is incremental.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import chromadb

from ..chat.clients import EmbeddingClient, OllamaClient

COLLECTION_NAME = "chunks"
_EMBED_BATCH = 32


@dataclass(frozen=True)
class IndexStats:
    collection_chunks: int
    newly_embedded: int


def _iter_chunk_records(chunks_dir: Path) -> list[dict]:
    records: list[dict] = []
    for path in sorted(chunks_dir.glob("[0-9]*.jsonl")):
        for line in path.open(encoding="utf-8"):
            records.append(json.loads(line))
    return records


def get_collection(index_dir: Path, *, rebuild: bool = False):
    """Open (or recreate) the persistent chunk collection."""
    client = chromadb.PersistentClient(path=str(index_dir))
    if rebuild:
        client.delete_collection(COLLECTION_NAME)
    return client.get_or_create_collection(name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"})


def build_index(
    chunks_dir: Path,
    index_dir: Path,
    embedder: EmbeddingClient,
    *,
    rebuild: bool = False,
    batch_size: int = _EMBED_BATCH,
) -> IndexStats:
    """Embed and upsert every not-yet-indexed chunk. Returns stats."""
    collection = get_collection(index_dir, rebuild=rebuild)
    records = _iter_chunk_records(chunks_dir)
    existing = set(collection.get(include=[])["ids"])

    new_records = [record for record in records if record["id"] not in existing]
    for start in range(0, len(new_records), batch_size):
        batch = new_records[start : start + batch_size]
        embeddings = embedder.embed([record["text"] for record in batch])
        metadatas = [
            {
                "mevzuat_no": record["mevzuat_no"],
                "law_title": record["law_title"],
                "article_label": record["article_label"],
                "article_number": record["article_number"] or -1,
                "source_url": record["source_url"],
                "kind": record["kind"],
            }
            for record in batch
        ]
        collection.upsert(
            ids=[record["id"] for record in batch],
            embeddings=embeddings,
            documents=[record["text"] for record in batch],
            metadatas=metadatas,
        )
    return IndexStats(
        collection_chunks=collection.count(),
        newly_embedded=len(new_records),
    )


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        prog="mevzuat-rag index",
        description="Build the Chroma vector index from data/chunks.",
    )
    parser.add_argument("--chunks-dir", type=Path, default=Path("data/chunks"))
    parser.add_argument("--index-dir", type=Path, default=Path("data/index"))
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args(argv)

    embedder = OllamaClient()
    stats = build_index(args.chunks_dir, args.index_dir, embedder, rebuild=args.rebuild)
    print(
        f"index ready: {stats.collection_chunks} chunks "
        f"({stats.newly_embedded} newly embedded, model={embedder.embed_model_name()})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

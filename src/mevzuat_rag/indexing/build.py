"""Build the Chroma vector index from ingestion output.

Embeddings come from the local Ollama bge-m3 model (ADR-0002/0004); the
collection uses cosine space. Content fingerprints make repeated builds
incremental while keeping amended provisions and citation metadata current.
"""

from __future__ import annotations

import hashlib
import json
import math
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.errors import NotFoundError

from ..chat.clients import EmbeddingClient, OllamaClient

COLLECTION_NAME = "chunks"
_EMBED_BATCH = 32
_CHUNK_FIELDS = {
    "id",
    "mevzuat_no",
    "law_title",
    "source_url",
    "kind",
    "article_label",
    "article_number",
    "part_index",
    "part_count",
    "text",
}


@dataclass(frozen=True)
class IndexStats:
    collection_chunks: int
    newly_embedded: int
    deleted_chunks: int = 0
    updated_metadata: int = 0


def _validate_record(record: object) -> dict:
    """Validate the complete ingestion schema before any collection mutation."""
    if not isinstance(record, dict):
        raise ValueError("Chunk record must be a JSON object")
    missing, unknown = _CHUNK_FIELDS - record.keys(), record.keys() - _CHUNK_FIELDS
    if missing or unknown:
        raise ValueError(
            f"Invalid chunk fields: missing={sorted(missing)}, unknown={sorted(unknown)}"
        )
    for key in ("id", "mevzuat_no", "law_title", "source_url", "text"):
        if not isinstance(record[key], str) or not record[key].strip():
            raise ValueError(f"Chunk {key} must be a nonempty string")
    if record["kind"] not in ("article", "preamble"):
        raise ValueError("Chunk kind must be 'article' or 'preamble'")
    for key in ("part_index", "part_count"):
        if type(record[key]) is not int or record[key] < 1:
            raise ValueError(f"Chunk {key} must be a positive integer")
    if record["part_index"] > record["part_count"]:
        raise ValueError("Chunk part_index cannot exceed part_count")
    if record["kind"] == "article":
        if not isinstance(record["article_label"], str) or not record["article_label"].strip():
            raise ValueError("Article chunk must have an article_label")
        if type(record["article_number"]) is not int or record["article_number"] < 1:
            raise ValueError("Article chunk must have a positive integer article_number")
    elif record["article_label"] is not None or record["article_number"] is not None:
        raise ValueError("Preamble chunk must have null article_label and article_number")
    return record


def _load_chunk_records(chunks_dir: Path) -> tuple[list[dict], set[str]]:
    """Read and validate each supplied statute before mutating the index."""
    if not chunks_dir.is_dir():
        raise FileNotFoundError(f"Chunk directory does not exist: {chunks_dir}")
    records: list[dict] = []
    statutes: set[str] = set()
    ids: set[str] = set()
    for path in sorted(chunks_dir.glob("*.jsonl")):
        if not path.stem.isdecimal():
            continue
        statutes.add(path.stem)
        with path.open(encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue
                record = _validate_record(json.loads(line))
                chunk_id = record["id"]
                if record["mevzuat_no"] != path.stem or not chunk_id.startswith(f"{path.stem}:"):
                    raise ValueError(f"Chunk {chunk_id!r} does not belong to statute {path.stem}")
                if chunk_id in ids:
                    raise ValueError(f"Duplicate chunk id: {chunk_id}")
                ids.add(chunk_id)
                records.append(record)
    return records, statutes


def _metadata(record: dict) -> dict:
    metadata = {key: value for key, value in record.items() if key not in {"id", "text"}}
    canonical = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    metadata["content_fingerprint"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return metadata


def _embed_batch(embedder: EmbeddingClient, batch: list[dict], dimension: int | None):
    embeddings = embedder.embed([record["text"] for record in batch])
    if len(embeddings) != len(batch):
        raise ValueError("Embedder returned an unexpected number of vectors")
    dimensions = {len(vector) for vector in embeddings}
    if len(dimensions) != 1 or 0 in dimensions:
        raise ValueError("Embedder returned inconsistent vector dimensions; run index --rebuild")
    batch_dimension = dimensions.pop()
    if dimension is not None and batch_dimension != dimension:
        raise ValueError("Embedding dimensions changed; run index --rebuild")
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
        for vector in embeddings
        for value in vector
    ):
        raise ValueError("Embedder returned a non-finite or nonnumeric vector")
    return embeddings, batch_dimension


def get_collection(index_dir: Path, *, rebuild: bool = False):
    """Open (or recreate) the persistent chunk collection."""
    client = chromadb.PersistentClient(path=str(index_dir))
    if rebuild:
        # A rebuild is also valid on a fresh data directory.
        with suppress(NotFoundError):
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
    """Synchronize supplied statutes, preserving statutes absent from chunks_dir.

    Each numeric JSONL file is the complete chunk snapshot for that statute;
    an empty file removes its chunks. Removing a file alone does not delete
    a statute, so a partial ingestion cannot erase unrelated corpus content.
    Embedding identity changes and unverified legacy indexes require rebuild.
    """
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    records, statutes = _load_chunk_records(chunks_dir)
    model_name = (
        embedder.embed_model_name()
        if hasattr(embedder, "embed_model_name")
        else embedder.model_name()
    )
    if not isinstance(model_name, str) or not model_name.strip():
        raise ValueError("Embedding model identity must be a nonempty string")
    metadatas = {record["id"]: _metadata(record) for record in records}
    prepared_embeddings: dict[str, list[float]] = {}
    if rebuild:
        # An embedding/provider failure must not discard a usable collection.
        # Buffer validated vectors before the explicitly requested replacement.
        prepared_dimension = None
        for start in range(0, len(records), batch_size):
            batch = records[start : start + batch_size]
            vectors, prepared_dimension = _embed_batch(embedder, batch, prepared_dimension)
            prepared_embeddings.update(
                zip((record["id"] for record in batch), vectors, strict=True)
            )
    collection = get_collection(index_dir, rebuild=rebuild)
    stored = collection.get(include=["documents", "metadatas"])
    existing = {
        chunk_id: (text, metadata)
        for chunk_id, text, metadata in zip(
            stored["ids"], stored["documents"], stored["metadatas"], strict=True
        )
    }
    collection_metadata = dict(collection.metadata or {})
    previous_model = collection_metadata.get("embedding_model")
    dimension = collection_metadata.get("embedding_dimension")
    if existing and (previous_model is None or dimension is None):
        raise ValueError("Index embedding identity is unverified; run index --rebuild")
    if previous_model is not None and previous_model != model_name:
        raise ValueError("Embedding model changed; run index --rebuild")

    to_embed: list[dict] = []
    to_update: list[dict] = []
    for record in records:
        old = existing.get(record["id"])
        if old is None or old[0] != record["text"]:
            to_embed.append(record)
        elif (old[1] or {}).get("content_fingerprint") != metadatas[record["id"]][
            "content_fingerprint"
        ]:
            to_update.append(record)

    for start in range(0, len(to_embed), batch_size):
        batch = to_embed[start : start + batch_size]
        if rebuild:
            embeddings = [prepared_embeddings[record["id"]] for record in batch]
            dimension = len(embeddings[0])
        else:
            embeddings, dimension = _embed_batch(embedder, batch, dimension)
        collection.upsert(
            ids=[record["id"] for record in batch],
            embeddings=embeddings,
            documents=[record["text"] for record in batch],
            metadatas=[metadatas[record["id"]] for record in batch],
        )

    # hnsw:space belongs to collection creation/configuration; Chroma rejects
    # that key in modify(), even when its value has not changed.
    collection_metadata.pop("hnsw:space", None)
    collection_metadata["embedding_model"] = model_name
    if dimension is not None:
        collection_metadata["embedding_dimension"] = dimension
    if collection_metadata != collection.metadata:
        collection.modify(metadata=collection_metadata)

    for start in range(0, len(to_update), batch_size):
        batch = to_update[start : start + batch_size]
        collection.update(
            ids=[record["id"] for record in batch],
            metadatas=[metadatas[record["id"]] for record in batch],
        )

    obsolete = [
        chunk_id
        for chunk_id, (_, metadata) in existing.items()
        if (metadata or {}).get("mevzuat_no") in statutes and chunk_id not in metadatas
    ]
    if obsolete:
        collection.delete(ids=obsolete)
    return IndexStats(
        collection_chunks=collection.count(),
        newly_embedded=len(to_embed),
        deleted_chunks=len(obsolete),
        updated_metadata=len(to_update),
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
        f"({stats.newly_embedded} embedded, {stats.updated_metadata} metadata updates, "
        f"{stats.deleted_chunks} removed, model={embedder.embed_model_name()})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

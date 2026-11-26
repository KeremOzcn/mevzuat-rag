"""Persistent indexing behavior at the build/retrieval boundary."""

import json
from pathlib import Path

import pytest

from mevzuat_rag.indexing.build import build_index, get_collection


class FakeEmbedder:
    def __init__(self, model: str = "test-embed-v1", dimensions: int = 3):
        self.model = model
        self.dimensions = dimensions
        self.embedded: list[str] = []

    def embed_model_name(self) -> str:
        return self.model

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.embedded.extend(texts)
        return [[float(len(text)), *([1.0] * (self.dimensions - 1))] for text in texts]


def record(law: str, number: int, text: str, **metadata) -> dict:
    return {
        "id": f"{law}:madde-{number}:1",
        "mevzuat_no": law,
        "law_title": f"Statute {law}",
        "source_url": f"https://example.test/{law}",
        "kind": "article",
        "article_label": f"MADDE {number}",
        "article_number": number,
        "part_index": 1,
        "part_count": 1,
        "text": text,
        **metadata,
    }


def write_statute(chunks_dir: Path, law: str, records: list[dict]) -> None:
    chunks_dir.mkdir(exist_ok=True)
    (chunks_dir / f"{law}.jsonl").write_text(
        "".join(json.dumps(item) + "\n" for item in records), encoding="utf-8"
    )


def test_fresh_rebuild_indexes_chunks_and_repeat_build_embeds_nothing(tmp_path):
    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    write_statute(chunks_dir, "6563", [record("6563", 1, "Initial provision.")])
    embedder = FakeEmbedder()

    first = build_index(chunks_dir, index_dir, embedder, rebuild=True)
    embedder.embedded.clear()
    repeat = build_index(chunks_dir, index_dir, embedder)

    assert first.collection_chunks == first.newly_embedded == 1
    assert repeat.collection_chunks == 1
    assert repeat.newly_embedded == 0
    assert embedder.embedded == []
    stored = get_collection(index_dir).get(include=["metadatas"])["metadatas"][0]
    assert stored["content_fingerprint"]
    assert stored["part_count"] == 1


def test_changed_and_new_chunks_replace_old_text_without_reembedding_unchanged(tmp_path):
    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    write_statute(
        chunks_dir,
        "6563",
        [record("6563", 1, "Old provision."), record("6563", 2, "Unchanged provision.")],
    )
    embedder = FakeEmbedder()
    build_index(chunks_dir, index_dir, embedder)
    embedder.embedded.clear()
    write_statute(
        chunks_dir,
        "6563",
        [
            record("6563", 1, "Amended provision."),
            record("6563", 2, "Unchanged provision."),
            record("6563", 3, "New provision."),
        ],
    )

    stats = build_index(chunks_dir, index_dir, embedder)

    assert stats.newly_embedded == 2
    assert embedder.embedded == ["Amended provision.", "New provision."]
    collection = get_collection(index_dir)
    assert collection.count() == 3
    assert collection.get(ids=["6563:madde-1:1"])["documents"] == ["Amended provision."]


def test_metadata_changes_are_retrievable_without_reembedding_the_text(tmp_path):
    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    original = record("6563", 1, "Provision.")
    write_statute(chunks_dir, "6563", [original])
    embedder = FakeEmbedder()
    build_index(chunks_dir, index_dir, embedder)
    embedder.embedded.clear()
    original["law_title"] = "Corrected title"
    write_statute(chunks_dir, "6563", [original])

    stats = build_index(chunks_dir, index_dir, embedder)

    assert stats.newly_embedded == 0
    assert embedder.embedded == []
    assert get_collection(index_dir).get()["metadatas"][0]["law_title"] == "Corrected title"


def test_partial_build_removes_obsolete_chunks_only_for_the_supplied_statutes(tmp_path):
    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    write_statute(
        chunks_dir, "6563", [record("6563", 1, "Retained."), record("6563", 2, "Removed.")]
    )
    write_statute(chunks_dir, "6698", [record("6698", 1, "Other statute.")])
    embedder = FakeEmbedder()
    build_index(chunks_dir, index_dir, embedder)
    partial_dir = tmp_path / "partial"
    write_statute(partial_dir, "6563", [record("6563", 1, "Retained.")])

    stats = build_index(partial_dir, index_dir, embedder)

    assert stats.collection_chunks == 2
    assert stats.deleted_chunks == 1
    assert set(get_collection(index_dir).get(include=[])["ids"]) == {
        "6563:madde-1:1",
        "6698:madde-1:1",
    }
    write_statute(partial_dir, "6563", [])
    build_index(partial_dir, index_dir, embedder)
    assert get_collection(index_dir).get(include=[])["ids"] == ["6698:madde-1:1"]


@pytest.mark.parametrize(("model", "dimensions"), [("other-model", 3), ("test-embed-v1", 4)])
def test_incompatible_embeddings_require_rebuild_and_preserve_existing_chunks(
    tmp_path, model, dimensions
):
    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    write_statute(chunks_dir, "6563", [record("6563", 1, "Original.")])
    build_index(chunks_dir, index_dir, FakeEmbedder())
    write_statute(chunks_dir, "6563", [record("6563", 1, "Amended.")])
    incompatible = FakeEmbedder(model=model, dimensions=dimensions)

    with pytest.raises(ValueError, match="--rebuild"):
        build_index(chunks_dir, index_dir, incompatible)

    assert get_collection(index_dir).get()["documents"] == ["Original."]
    stats = build_index(chunks_dir, index_dir, incompatible, rebuild=True)
    assert stats.newly_embedded == 1
    assert get_collection(index_dir).get()["documents"] == ["Amended."]


def test_preamble_can_be_indexed_without_fabricating_article_metadata(tmp_path):
    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    preamble = record(
        "6563",
        1,
        "Statute front matter.",
        id="6563:preamble:1",
        kind="preamble",
        article_label=None,
        article_number=None,
    )
    write_statute(chunks_dir, "6563", [preamble])

    build_index(chunks_dir, index_dir, FakeEmbedder())

    stored = get_collection(index_dir).get()["metadatas"][0]
    assert stored.get("article_label") is None
    assert stored.get("article_number") is None


def test_unverified_legacy_index_requires_explicit_rebuild(tmp_path):
    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    write_statute(chunks_dir, "6563", [record("6563", 1, "Current provision.")])
    legacy = get_collection(index_dir)
    legacy.upsert(
        ids=["6563:madde-1:1"],
        embeddings=[[1.0, 1.0, 1.0]],
        documents=["Unverified legacy provision."],
        metadatas=[{"mevzuat_no": "6563"}],
    )

    with pytest.raises(ValueError, match="unverified.*--rebuild"):
        build_index(chunks_dir, index_dir, FakeEmbedder())

    assert legacy.get()["documents"] == ["Unverified legacy provision."]


def test_statute_scope_is_validated_before_a_rebuild_deletes_existing_index(tmp_path):
    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    write_statute(chunks_dir, "6563", [record("6563", 1, "Original provision.")])
    build_index(chunks_dir, index_dir, FakeEmbedder())
    write_statute(chunks_dir, "6563", [record("6698", 1, "Misfiled provision.")])

    with pytest.raises(ValueError, match="does not belong to statute 6563"):
        build_index(chunks_dir, index_dir, FakeEmbedder(), rebuild=True)

    assert get_collection(index_dir).get()["documents"] == ["Original provision."]


@pytest.mark.parametrize("rebuild", [False, True])
@pytest.mark.parametrize(
    "missing_field",
    [
        "id",
        "mevzuat_no",
        "text",
        "law_title",
        "source_url",
        "kind",
        "article_label",
        "article_number",
        "part_index",
        "part_count",
    ],
)
def test_incomplete_record_preserves_the_existing_index(tmp_path, rebuild, missing_field):
    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    write_statute(chunks_dir, "6563", [record("6563", 1, "Original provision.")])
    build_index(chunks_dir, index_dir, FakeEmbedder())
    original = get_collection(index_dir).get()
    incomplete = record("6563", 3, "Incomplete provision.")
    del incomplete[missing_field]
    write_statute(chunks_dir, "6563", [record("6563", 2, "Valid candidate."), incomplete])

    with pytest.raises((ValueError, KeyError, TypeError)) as failure:
        build_index(chunks_dir, index_dir, FakeEmbedder(), rebuild=rebuild, batch_size=1)

    assert get_collection(index_dir).get() == original
    assert isinstance(failure.value, ValueError)


@pytest.mark.parametrize("rebuild", [False, True])
@pytest.mark.parametrize(
    "invalid_values",
    [
        {"id": 3},
        {"mevzuat_no": 6563},
        {"text": None},
        {"text": ["Not a document string."]},
        {"text": "  "},
        {"law_title": ["Not a title string."]},
        {"source_url": None},
        {"kind": "unknown"},
        {"article_label": False},
        {"article_number": "3"},
        {"article_number": True},
        {"article_number": 0},
        {"part_index": True},
        {"part_count": "1"},
        {"part_count": 0},
        {"part_index": 2, "part_count": 1},
        {"kind": "preamble", "article_label": None},
        {"unexpected_metadata": {"nested": "invalid"}},
    ],
)
def test_invalid_record_preserves_the_existing_index(tmp_path, rebuild, invalid_values):
    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    write_statute(chunks_dir, "6563", [record("6563", 1, "Original provision.")])
    build_index(chunks_dir, index_dir, FakeEmbedder())
    original = get_collection(index_dir).get()
    invalid = record("6563", 3, "Invalid provision.")
    invalid.update(invalid_values)
    write_statute(chunks_dir, "6563", [record("6563", 2, "Valid candidate."), invalid])

    with pytest.raises((ValueError, KeyError, TypeError)) as failure:
        build_index(chunks_dir, index_dir, FakeEmbedder(), rebuild=rebuild, batch_size=1)

    assert get_collection(index_dir).get() == original
    assert isinstance(failure.value, ValueError)


def test_embedding_failure_during_rebuild_preserves_the_existing_index(tmp_path):
    class FailingEmbedder(FakeEmbedder):
        def embed(self, texts):
            if texts == ["Unavailable embedding."]:
                raise RuntimeError("Embedding provider unavailable")
            return super().embed(texts)

    chunks_dir, index_dir = tmp_path / "chunks", tmp_path / "index"
    write_statute(chunks_dir, "6563", [record("6563", 1, "Original provision.")])
    build_index(chunks_dir, index_dir, FakeEmbedder())
    original = get_collection(index_dir).get()
    write_statute(
        chunks_dir,
        "6563",
        [
            record("6563", 2, "Valid replacement."),
            record("6563", 3, "Unavailable embedding."),
        ],
    )

    with pytest.raises(RuntimeError, match="Embedding provider unavailable"):
        build_index(chunks_dir, index_dir, FailingEmbedder(), rebuild=True, batch_size=1)

    assert get_collection(index_dir).get() == original

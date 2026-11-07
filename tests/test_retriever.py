"""Tests for the Chroma-backed retriever using a fake collection."""

from helpers import FakeEmbedder, chroma_response, make_chunk
from mevzuat_rag.chat.retriever import ChunkRetriever


def test_retrieve_maps_chroma_response_in_order():
    collection = type("FakeCollection", (), {})()
    collection.query = lambda **kwargs: chroma_response(
        [make_chunk(), make_chunk(chunk_id="6563:madde-6:1")]
    )
    retriever = ChunkRetriever(FakeEmbedder(), collection)

    chunks = retriever.retrieve("kimlik doğrulama")

    assert [c.id for c in chunks] == ["6563:madde-5:1", "6563:madde-6:1"]
    assert chunks[0].law_title.startswith("6563 sayılı")
    assert chunks[0].distance == 0.2


def test_retrieve_passes_law_filter_and_top_k():
    captured = {}

    def fake_query(**kwargs):
        captured.update(kwargs)
        return chroma_response([])

    collection = type("FakeCollection", (), {})()
    collection.query = fake_query
    retriever = ChunkRetriever(FakeEmbedder(), collection, top_k=6)

    retriever.retrieve("soru", top_k=3, law_filter="6698")

    assert captured["n_results"] == 3
    assert captured["where"] == {"mevzuat_no": "6698"}


def test_retrieve_without_filter_passes_none():
    captured = {}

    def fake_query(**kwargs):
        captured.update(kwargs)
        return chroma_response([])

    collection = type("FakeCollection", (), {})()
    collection.query = fake_query

    ChunkRetriever(FakeEmbedder(), collection).retrieve("soru")

    assert captured["where"] is None

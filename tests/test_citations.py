"""Tests for citation-contract parsing and validation (ADR-0003)."""

from helpers import make_chunk
from mevzuat_rag.chat.citations import parse_markers, validate


def test_parse_markers_unique_in_first_appearance_order():
    assert parse_markers("Önce [2] sonra [1] ve tekrar [2].") == [2, 1]
    assert parse_markers("no markers at all") == []


def test_validate_binds_markers_to_retrieved_chunks():
    retrieved = [make_chunk(chunk_id="6563:madde-5:1"), make_chunk(chunk_id="6563:madde-6:1")]
    answer = "Aracı hizmet sağlayıcı yükümlüdür [1] ve reklamlar gerçeği yansıtmalıdır [2]."

    result = validate(answer, retrieved)

    assert result.has_markers
    assert result.cited_chunk_ids == ["6563:madde-5:1", "6563:madde-6:1"]
    assert [s.marker for s in result.sources] == [1, 2]
    assert result.sources[0].article_label == "MADDE 5"
    assert result.sources[0].quote.startswith("MADDE 5 –")
    assert result.invalid_markers == []


def test_validate_flags_out_of_range_markers():
    retrieved = [make_chunk()]
    result = validate("Cevap [1] ve uydurma [3].", retrieved)

    assert result.cited_chunk_ids == ["6563:madde-5:1"]
    assert result.invalid_markers == [3]


def test_validate_without_markers():
    result = validate("Cevap işaretsiz.", [make_chunk()])
    assert not result.has_markers
    assert result.sources == []

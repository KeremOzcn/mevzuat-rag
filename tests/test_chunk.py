"""Tests for article-aware chunking."""

import pytest

from mevzuat_rag.ingest.chunk import (
    DEFAULT_MAX_CHARS,
    chunk_document,
    paragraph_units,
    split_articles,
)
from mevzuat_rag.ingest.manifest import DocumentMeta

META = DocumentMeta(
    mevzuat_no="6563",
    tertip=5,
    title="6563 sayılı Elektronik Ticaretin Düzenlenmesi Hakkında Kanun",
    short_name="E-Ticaret Kanunu",
    year=2015,
)

SAMPLE = (
    "6563 sayılı Elektronik Ticaretin Düzenlenmesi Hakkında Kanun\n\n"
    "Kanun No: 6563  Kabul Tarihi: 5/11/2015\n\n"
    "Amaç ve kapsam maddeleri aşağıdadır.\n\n"
    "MADDE 1 – (1) Bu Kanunun amacı elektronik ticarete ilişkin esasları düzenlemektir.\n\n"
    "MADDE 2 – (1) Bu Kanunda geçen tanımlar şunlardır.\n\n"
    "GEÇİCİ MADDE 1 – (1) Bu Kanun yayımına giren hâllerde uygulanır.\n\n"
    "EK MADDE 2 – (1) Ek hüküm uygulanır.\n\n"
)


def _fikra(count: int, marker: int) -> str:
    return f"({marker}) {'Bu fıkra örnek bir uygulama hükmünü düzenlemektedir. ' * count}".strip()


def test_split_articles_extracts_preamble_labels_and_order():
    preamble, articles = split_articles(SAMPLE)

    assert "Kanun No: 6563" in preamble
    assert [a.label for a in articles] == [
        "MADDE 1",
        "MADDE 2",
        "GEÇİCİ MADDE 1",
        "EK MADDE 2",
    ]
    assert [a.number for a in articles] == [1, 2, 1, 2]
    assert articles[0].text.startswith("MADDE 1 –")
    assert articles[-1].text.endswith("Ek hüküm uygulanır.")


def test_paragraph_units_split_on_fikra_markers_only():
    # The heading fragment before the first marker is its own unit; packing
    # merges it into the first part later.
    units = paragraph_units("MADDE 2 – (1) Birinci. (2) İkinci metin")
    assert len(units) == 3
    assert units[0] == "MADDE 2 –"
    assert paragraph_units("(1) Birinci. (2) İkinci metin") == [
        "(1) Birinci.",
        "(2) İkinci metin",
    ]
    assert paragraph_units("Başlığı olmayan düz metin") == ["Başlığı olmayan düz metin"]


def test_chunk_document_metadata_and_ids():
    chunks = chunk_document(META, SAMPLE)

    assert all(c.mevzuat_no == "6563" and c.law_title == META.title for c in chunks)
    assert all(c.source_url == META.detail_url for c in chunks)
    assert [c.kind for c in chunks] == ["preamble", "article", "article", "article", "article"]
    assert [c.article_label for c in chunks] == [
        None,
        "MADDE 1",
        "MADDE 2",
        "GEÇİCİ MADDE 1",
        "EK MADDE 2",
    ]
    assert chunks[1].id == "6563:madde-1:1"
    assert chunks[3].id == "6563:gecici-madde-1:1"
    assert all(c.part_index == 1 and c.part_count == 1 for c in chunks)
    assert all(c.text == c.text.strip() for c in chunks)


def test_long_article_overflows_at_fikra_boundaries():
    long_article = f"MADDE 3 – {_fikra(14, 1)} {_fikra(14, 2)} {_fikra(14, 3)} {_fikra(14, 4)}"
    chunks = chunk_document(META, long_article, max_chars=1000)

    parts = [c for c in chunks if c.article_label == "MADDE 3"]
    assert len(parts) > 1
    assert all(c.part_count == len(parts) for c in parts)
    assert [c.part_index for c in parts] == list(range(1, len(parts) + 1))
    assert all(len(c.text) <= 1000 for c in parts)
    assert parts[0].text.startswith("MADDE 3 –")
    # Every part boundary must fall between fıkra units: the following part
    # always starts at a (n) marker or the article heading.
    for part in parts[1:]:
        assert part.text.startswith("(")


def test_default_budget_matches_published_default():
    chunks = chunk_document(META, SAMPLE)
    assert all(len(c.text) <= DEFAULT_MAX_CHARS for c in chunks)


@pytest.mark.parametrize(
    ("label", "number", "slug"),
    [
        ("MADDE 6/A", 6, "madde-6-a"),
        ("MADDE 8/A", 8, "madde-8-a"),
        ("MADDE 9/A", 9, "madde-9-a"),
        ("MADDE 60/A", 60, "madde-60-a"),
        ("EK MADDE 2/A", 2, "ek-madde-2-a"),
        ("GEÇİCİ MADDE 1/A", 1, "gecici-madde-1-a"),
    ],
)
def test_lettered_article_is_a_distinct_citable_unit(label, number, slug):
    text = f"MADDE {number} – (1) Önceki hüküm.\n{label}- (1) Eklenen hüküm."

    chunks = chunk_document(META, text)

    assert len(chunks) == 2
    assert "Eklenen hüküm" not in chunks[0].text
    assert chunks[1].article_label == label
    assert chunks[1].article_number == number
    assert chunks[1].id == f"6563:{slug}:1"
    assert chunks[1].text == f"{label}- (1) Eklenen hüküm."


def test_oversized_fikra_stays_whole_with_its_article_heading():
    first_fikra = "(1) " + "Birinci hüküm. İkinci hüküm. " * 30
    second_fikra = "(2) İkinci fıkra."
    text = f"MADDE 8/A – {first_fikra.strip()} {second_fikra}"

    chunks = chunk_document(META, text, max_chars=100)

    assert [chunk.text for chunk in chunks] == [
        f"MADDE 8/A – {first_fikra.strip()}",
        second_fikra,
    ]
    assert len(chunks[0].text) > 100
    assert [chunk.part_index for chunk in chunks] == [1, 2]
    assert all(chunk.part_count == 2 for chunk in chunks)

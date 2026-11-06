"""Tests for PDF text extraction helpers."""

from mevzuat_rag.ingest.extract import join_pages


def test_join_pages_skips_empty_and_separates_with_blank_lines():
    assert join_pages(["sayfa bir\nmetin", "", "  \n", "sayfa iki"]) == (
        "sayfa bir\nmetin\n\nsayfa iki"
    )


def test_join_pages_all_empty():
    assert join_pages(["", "  "]) == ""

"""Tests for text normalization repairs."""

from mevzuat_rag.ingest.normalize import (
    collapse_spaces,
    fix_letter_splits,
    join_lines,
    normalize_text,
    normalize_unicode,
)


def test_normalize_unicode_nfc_and_nbsp():
    assert normalize_unicode("cafe\u00a0a\u0301") == "cafe á"


def test_collapse_spaces():
    assert collapse_spaces("kelime   arası\t\tiki  boşluk") == "kelime arası iki boşluk"


def test_fix_letter_splits_joins_heading_fragments():
    assert fix_letter_splits("E lektronik ticaretin düzenlenmesi") == (
        "Elektronik ticaretin düzenlenmesi"
    )


def test_fix_letter_splits_leaves_normal_text_alone():
    assert fix_letter_splits("E-Ticaret Kanunu ve Ayrıca") == "E-Ticaret Kanunu ve Ayrıca"
    assert fix_letter_splits("Ayrıca bkz. madde 5") == "Ayrıca bkz. madde 5"


def test_join_lines_repairs_hyphenated_break():
    assert join_lines("Bu sistem-\nsel yaklaşım") == "Bu sistemsel yaklaşım"


def test_join_lines_merges_wraps_keeps_paragraphs():
    assert join_lines("birinci satır\nikinci satır\n\nüçüncü paragraf") == (
        "birinci satır ikinci satır\n\nüçüncü paragraf"
    )


def test_normalize_text_full_pipeline():
    # No blank lines, so all hard-wrapped lines merge into one paragraph line.
    raw = "Kanun No:\u00a06563  Kabul:  5/11/2015\nMADDE 1 -\n Amaç bu\nE lektronik alanıdır."
    assert normalize_text(raw) == (
        "Kanun No: 6563 Kabul: 5/11/2015 MADDE 1 - Amaç bu Elektronik alanıdır."
    )

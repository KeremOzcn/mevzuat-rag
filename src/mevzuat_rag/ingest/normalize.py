"""Repair PDF-extraction artifacts in Turkish statute text.

pypdf output from mevzuat.gov.tr documents carries justification artifacts:
doubled spaces, hyphenated line breaks, hard wraps inside sentences, and
word-internal spaces from stretched headings ("E lektronik"). The helpers
below repair what is safe to repair mechanically.

Known limitation (accepted for v1, to be measured in Week 3): word-internal
splits with a multi-letter first fragment ("ar acı" for "aracı") cannot be
repaired without a Turkish lexicon, so they are left in place. Multilingual
embedding models tolerate some noise; the golden-set evaluation will tell us
whether this actually hurts retrieval before we invest in smarter repair.
"""

from __future__ import annotations

import re
import unicodedata

# "kanun-\nunın" style breaks: a hyphen at end of line joining two letters.
# Lookaround keeps the letters themselves out of the match so only "-\n"
# is removed.
_HYPHENATED_BREAK = re.compile(r"(?<=[^\W\d_])-\n(?=[^\W\d_])")

# Stretched headings leave a single capital letter followed by the rest of the
# word ("E lektronik"). Deliberately conservative: only single capitals merge
# with a following lowercase run of 3+ letters, and this can still mis-merge a
# rare standalone letter token ("A grubu" -> "Agrubu"); see module docstring.
_LETTER_SPLIT = re.compile(r"(?:(?<=\s)|^)([A-ZÇĞİÖŞÜ])\s+([a-zçğıöşü]{3,})")

_MULTI_SPACES = re.compile(r"[ \t]{2,}")


def normalize_unicode(text: str) -> str:
    """Normalize to NFC and replace non-breaking spaces with plain spaces."""
    return unicodedata.normalize("NFC", text).replace("\u00a0", " ")


def collapse_spaces(text: str) -> str:
    """Collapse runs of horizontal whitespace to a single space."""
    return _MULTI_SPACES.sub(" ", text)


def fix_letter_splits(text: str) -> str:
    """Join single-capital fragments left by justified headings."""

    def _merge(match: re.Match[str]) -> str:
        return match.group(1) + match.group(2)

    return _LETTER_SPLIT.sub(_merge, text)


def join_lines(text: str) -> str:
    """Rebuild paragraphs: de-hyphenate line breaks, join wrapped lines.

    Blank lines are treated as paragraph boundaries and preserved; all other
    line breaks are hard wraps introduced by the PDF layout.
    """
    text = _HYPHENATED_BREAK.sub("", text)
    paragraphs = re.split(r"\n\s*\n", text)
    return "\n\n".join(" ".join(paragraph.split("\n")) for paragraph in paragraphs)


def normalize_text(text: str) -> str:
    """Full artifact-repair pipeline.

    Collapsing runs last: joining wrapped lines creates new double spaces at
    the seams, so whitespace repair only means something after line joining.
    """
    text = normalize_unicode(text)
    text = fix_letter_splits(text)
    text = join_lines(text)
    return collapse_spaces(text)

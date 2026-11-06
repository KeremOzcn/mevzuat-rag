"""Article-aware chunking of statute text.

The article (MADDE) is the atomic retrieval and citation unit: one chunk per
article, split further only when an article exceeds the size budget — and
then only at fıkra (paragraph) boundaries, never inside one. The preamble
(front matter before the first article) becomes its own chunk. Every chunk
carries the metadata the citation contract needs: law number, title, article
label and number, and its position among the article's parts.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass
from typing import Any

from .manifest import DocumentMeta

DEFAULT_MAX_CHARS = 1600

# Article headings: "MADDE 5 –", with optional GEÇİCİ/EK prefixes. Case
# sensitive on purpose: mevzuat.gov.tr consolidated texts always use uppercase
# headings, and lowercase "madde" appears in running text only as references
# that never carry the "number + dash" shape matched here.
_ARTICLE_HEAD = re.compile(r"(?:(?<=\s)|^)((?:GEÇİCİ|EK)\s+)?MADDE\s+(\d+)\s*[–—-]")

# Fıkra markers open every numbered paragraph of an article.
_FIKRA_BOUNDARY = re.compile(r"(?=\(\d+\))")

# Fallback split point when a single fıkra still exceeds the size budget.
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?;:])\s")


@dataclass(frozen=True)
class Article:
    label: str
    number: int
    text: str


@dataclass(frozen=True)
class Chunk:
    id: str
    mevzuat_no: str
    law_title: str
    source_url: str
    kind: str  # "preamble" | "article"
    article_label: str | None
    article_number: int | None
    part_index: int
    part_count: int
    text: str

    def to_record(self) -> dict[str, Any]:
        return asdict(self)


def _slugify(label: str) -> str:
    decomposed = unicodedata.normalize("NFKD", label.casefold())
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", "-", stripped).strip("-")


def split_articles(text: str) -> tuple[str, list[Article]]:
    """Split statute text into (preamble, articles) in document order."""
    matches = list(_ARTICLE_HEAD.finditer(text))
    if not matches:
        return text.strip(), []

    preamble = text[: matches[0].start()].strip()
    articles: list[Article] = []
    for match, next_match in zip(matches, [*matches[1:], None], strict=False):
        end = next_match.start() if next_match else len(text)
        prefix = match.group(1) or ""
        label = f"{prefix}MADDE {match.group(2)}"
        articles.append(
            Article(label=label, number=int(match.group(2)), text=text[match.start() : end].strip())
        )
    return preamble, articles


def paragraph_units(text: str) -> list[str]:
    """Split into fıkra units; text without (n) markers stays one unit."""
    return [unit.strip() for unit in _FIKRA_BOUNDARY.split(text) if unit.strip()]


def _pack_units(units: list[str], max_chars: int) -> list[str]:
    """Greedy-pack units into parts within max_chars.

    A single unit longer than the budget is first divided at sentence
    boundaries; anything still longer is kept as one oversized part rather
    than cut mid-sentence.
    """

    def _split_long(unit: str) -> list[str]:
        if len(unit) <= max_chars:
            return [unit.strip()]
        pieces: list[str] = []
        current: list[str] = []
        size = 0
        for sentence in _SENTENCE_BOUNDARY.split(unit):
            if current and size + len(sentence) + 1 > max_chars:
                pieces.append(" ".join(current).strip())
                current, size = [], 0
            current.append(sentence)
            size += len(sentence) + 1
        if current:
            pieces.append(" ".join(current).strip())
        return pieces

    expanded = [piece for unit in units for piece in _split_long(unit)]
    parts: list[str] = []
    current: list[str] = []
    size = 0
    for unit in expanded:
        if current and size + len(unit) + 1 > max_chars:
            parts.append(" ".join(current).strip())
            current, size = [], 0
        current.append(unit)
        size += len(unit) + 1
    if current:
        parts.append(" ".join(current).strip())
    return parts


def chunk_document(
    meta: DocumentMeta,
    text: str,
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> list[Chunk]:
    """Turn normalized statute text into citation-ready chunks."""
    preamble, articles = split_articles(text)
    chunks: list[Chunk] = []

    preamble_parts = _pack_units(paragraph_units(preamble), max_chars) if preamble else []
    for index, part in enumerate(preamble_parts, start=1):
        chunks.append(
            Chunk(
                id=f"{meta.mevzuat_no}:preamble:{index}",
                mevzuat_no=meta.mevzuat_no,
                law_title=meta.title,
                source_url=meta.detail_url,
                kind="preamble",
                article_label=None,
                article_number=None,
                part_index=index,
                part_count=len(preamble_parts),
                text=part,
            )
        )

    for article in articles:
        parts = _pack_units(paragraph_units(article.text), max_chars)
        slug = _slugify(article.label)
        for index, part in enumerate(parts, start=1):
            chunks.append(
                Chunk(
                    id=f"{meta.mevzuat_no}:{slug}:{index}",
                    mevzuat_no=meta.mevzuat_no,
                    law_title=meta.title,
                    source_url=meta.detail_url,
                    kind="article",
                    article_label=article.label,
                    article_number=article.number,
                    part_index=index,
                    part_count=len(parts),
                    text=part,
                )
            )
    return chunks

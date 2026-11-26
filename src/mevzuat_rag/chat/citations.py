"""Citation-contract parsing and validation (ADR-0003).

An answer is only as good as its citations being checkable: every `[n]`
marker in the answer text must resolve to one of the chunks that were in
the retrieved context for that answer. Anything else is a mechanical
failure, not a style issue.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

MARKER_PATTERN = re.compile(r"\[(\d+)\]")
QUOTE_CHARS = 280


@dataclass(frozen=True)
class CitedSource:
    """A chunk-backed reference behind one answer marker."""

    marker: int
    chunk_id: str
    law_title: str
    article_label: str | None
    quote: str
    url: str
    mevzuat_no: str = ""


@dataclass(frozen=True)
class ValidatedAnswer:
    text: str
    sources: list[CitedSource]
    cited_chunk_ids: list[str]
    invalid_markers: list[int]
    has_markers: bool
    contract_errors: list[str] = field(default_factory=list)


def parse_markers(text: str) -> list[int]:
    """Extract citation markers in first-appearance order, deduplicated."""
    seen: list[int] = []
    for match in MARKER_PATTERN.finditer(text):
        marker = int(match.group(1))
        if marker not in seen:
            seen.append(marker)
    return seen


def validate(text: str, retrieved: Sequence) -> ValidatedAnswer:
    """Bind every marker in the answer to a retrieved chunk, or flag it.

    retrieved is a sequence of RetrievedChunk; markers are 1-based over the
    order in which the chunks were passed to the generator.
    """
    markers = parse_markers(text)
    sources: list[CitedSource] = []
    invalid: list[int] = []
    for marker in markers:
        if 1 <= marker <= len(retrieved):
            chunk = retrieved[marker - 1]
            sources.append(
                CitedSource(
                    marker=marker,
                    chunk_id=chunk.id,
                    law_title=chunk.law_title,
                    article_label=chunk.article_label,
                    quote=chunk.text[:QUOTE_CHARS].strip(),
                    url=chunk.source_url,
                    mevzuat_no=chunk.mevzuat_no,
                )
            )
        else:
            invalid.append(marker)
    errors: list[str] = []
    if not markers:
        errors.append("missing_citations")
    if invalid:
        errors.append("unresolved_citations")
    if any(not MARKER_PATTERN.fullmatch(value) for value in re.findall(r"\[[^\]\n]*\]", text)):
        errors.append("malformed_citations")
    return ValidatedAnswer(
        text=text,
        sources=sources,
        cited_chunk_ids=[source.chunk_id for source in sources],
        invalid_markers=invalid,
        has_markers=bool(markers),
        contract_errors=errors,
    )

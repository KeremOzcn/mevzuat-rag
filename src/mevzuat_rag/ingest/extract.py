"""PDF text extraction with pypdf."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader


def join_pages(pages: list[str]) -> str:
    """Join per-page text, keeping blank-line separation between pages."""
    return "\n\n".join(page.strip() for page in pages if page.strip())


def extract_pdf(path: Path) -> str:
    """Extract the raw text of a statute PDF, page by page."""
    reader = PdfReader(path)
    return join_pages([page.extract_text() or "" for page in reader.pages])

"""Polite downloader for mevzuat.gov.tr statute PDFs (ADR-0001).

Downloads are cached (an existing valid PDF is never re-fetched), spaced out
with a fixed delay, and retried with exponential backoff — the portal
occasionally drops a connection, and a wrong mevzuat number returns an HTML
error page instead of the document, so every payload is validated as a PDF
before it is trusted.
"""

from __future__ import annotations

import time
from pathlib import Path

import requests

from .manifest import DocumentMeta

USER_AGENT = "mevzuat-rag/0.1 (portfolio project; https://github.com/KeremOzcn/mevzuat-rag)"
REQUEST_DELAY_SECONDS = 2.0
MAX_RETRIES = 3

_PDF_MAGIC = b"%PDF-"


class InvalidPdfError(RuntimeError):
    """The portal answered, but not with a PDF (e.g. an HTML error page)."""


def _looks_like_pdf(payload: bytes) -> bool:
    return payload[: len(_PDF_MAGIC)] == _PDF_MAGIC


def download_pdf(
    meta: DocumentMeta,
    out_dir: Path,
    *,
    delay: float = REQUEST_DELAY_SECONDS,
    retries: int = MAX_RETRIES,
) -> Path:
    """Fetch the statute PDF into out_dir, returning the local path.

    Raises RuntimeError after the final retry instead of a requests exception,
    so one bad manifest entry cannot masquerade as a network bug.
    """
    out_path = out_dir / f"{meta.mevzuat_no}.pdf"
    if out_path.is_file() and out_path.stat().st_size > 0:
        if _looks_like_pdf(out_path.read_bytes()):
            return out_path
        out_path.unlink()  # stale corrupt download; refetch below

    out_dir.mkdir(parents=True, exist_ok=True)
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(
                meta.pdf_url,
                headers={"User-Agent": USER_AGENT},
                timeout=30.0,
            )
            response.raise_for_status()
            if not _looks_like_pdf(response.content):
                raise InvalidPdfError(
                    f"expected a PDF, got {response.headers.get('Content-Type', 'unknown')}"
                )
            out_path.write_bytes(response.content)
            time.sleep(delay)
            return out_path
        except (requests.RequestException, InvalidPdfError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(delay * 2 ** (attempt - 1))
    msg = f"failed to download {meta.pdf_url} after {retries} attempts: {last_error}"
    raise RuntimeError(msg) from last_error

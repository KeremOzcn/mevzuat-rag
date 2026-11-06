"""Corpus manifest: the list of statutes this project ingests (ADR-0001)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

MEVZUAT_BASE_URL = "https://www.mevzuat.gov.tr"


@dataclass(frozen=True)
class DocumentMeta:
    """One corpus document and everything needed to fetch and cite it."""

    mevzuat_no: str
    tertip: int
    title: str
    short_name: str
    year: int

    @property
    def pdf_url(self) -> str:
        return f"{MEVZUAT_BASE_URL}/mevzuatmetin/1.{self.tertip}.{self.mevzuat_no}.pdf"

    @property
    def detail_url(self) -> str:
        return (
            f"{MEVZUAT_BASE_URL}/mevzuat?MevzuatNo={self.mevzuat_no}"
            f"&MevzuatTur=1&MevzuatTertip={self.tertip}"
        )


def load_manifest(path: Path) -> list[DocumentMeta]:
    """Read corpus/manifest.json into DocumentMeta records, in listed order."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [
        DocumentMeta(
            mevzuat_no=str(doc["mevzuat_no"]),
            tertip=int(doc["tertip"]),
            title=doc["title"],
            short_name=doc["short_name"],
            year=int(doc["year"]),
        )
        for doc in payload["documents"]
    ]

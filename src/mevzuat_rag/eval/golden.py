"""Golden-set schema and loader."""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

GOLDEN_SET_PACKAGE_PATH = "golden_set.json"


@dataclass(frozen=True)
class GoldenQuestion:
    id: str
    question: str
    language: str
    expected_law: str | None
    expected_article: str | None
    answerable: bool


def load_golden_set(path: Path | None = None) -> list[GoldenQuestion]:
    """Load the golden set, from a file or from the packaged default."""
    if path is not None:
        payload = json.loads(path.read_text(encoding="utf-8"))
    else:
        raw = (
            resources.files("mevzuat_rag.eval")
            .joinpath(GOLDEN_SET_PACKAGE_PATH)
            .read_text(encoding="utf-8")
        )
        payload = json.loads(raw)
    return [
        GoldenQuestion(
            id=item["id"],
            question=item["question"],
            language=item["language"],
            expected_law=item["expected_law"],
            expected_article=item["expected_article"],
            answerable=item["answerable"],
        )
        for item in payload["questions"]
    ]

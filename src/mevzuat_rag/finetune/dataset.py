"""Validate traceable examples before exporting the model-facing training data."""

from __future__ import annotations

import re
from types import SimpleNamespace

from mevzuat_rag.chat.citations import parse_markers, validate
from mevzuat_rag.chat.generator import REFUSAL_EN, REFUSAL_TR


def _normalized(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def validate_records(records: list[dict], golden: list[dict]) -> None:
    """Reject split leakage, reserved articles, broken evidence, and false review claims.

    Article exclusion is deliberately broader than question string matching. Neither
    check proves semantic non-overlap: authored questions also need source review.
    """
    golden_questions = {_normalized(q["question"]) for q in golden}
    reserved = {
        (q.get("expected_law"), q.get("expected_article")) for q in golden if q.get("expected_law")
    }
    ids: set[str] = set()
    questions: set[str] = set()
    article_splits: dict[tuple[str, str], str] = {}
    group_splits: dict[str, str] = {}
    for r in records:
        split, group = r["split"], r["group"]
        if split not in {"train", "valid", "test"} or r["language"] not in {"tr", "en"}:
            raise ValueError("Invalid split or language")
        question = _normalized(r["question"])
        if r["id"] in ids or question in questions:
            raise ValueError("Duplicate ID or question")
        ids.add(r["id"])
        questions.add(question)
        if question in golden_questions:
            raise ValueError("A golden question entered the experiment dataset")
        if group in group_splits and group_splits[group] != split:
            raise ValueError("Related group crosses splits")
        group_splits[group] = split
        context = {c["id"]: c for c in r["context"]}
        if len(context) != len(r["context"]) or not context:
            raise ValueError("Context must contain distinct sources")
        for c in context.values():
            article = c["mevzuat_no"], c["article_label"]
            if split in {"train", "valid"} and article in reserved:
                raise ValueError("A golden article entered training or validation")
            if article in article_splits and article_splits[article] != split:
                raise ValueError("An article crosses experiment splits")
            article_splits[article] = split
        provenance = r["provenance"]
        if not provenance.get("method") or not provenance.get("semantic_review"):
            raise ValueError("Missing source authoring/review provenance")
        if provenance.get("human_review") is not None:
            raise ValueError("This dataset has no attributed human review")
        support = r["support"]
        if not r["answerable"]:
            refusal = REFUSAL_TR if r["language"] == "tr" else REFUSAL_EN
            if r["target"] != refusal or support:
                raise ValueError("Negative labels require canonical refusal and no support")
            continue
        evidence_sources: set[str] = set()
        for span in support:
            c = context.get(span["source_id"])
            if c is None or not span["quote"].strip() or span["quote"] not in c["text"]:
                raise ValueError("Supporting source span does not occur in context")
            evidence_sources.add(c["id"])
        markers = set(parse_markers(r["target"]))
        contract_context = [
            SimpleNamespace(**{"law_title": "", "source_url": "", **c}) for c in r["context"]
        ]
        if validate(r["target"], contract_context).contract_errors:
            raise ValueError("Target fails the publication citation contract")
        if not markers or any(n < 1 or n > len(r["context"]) for n in markers):
            raise ValueError("Target has missing or invalid citation markers")
        cited = {r["context"][n - 1]["id"] for n in markers}
        if cited != evidence_sources:
            raise ValueError("Citations do not bind to the supporting sources")

"""Freeze reviewed source-authored iteration data without touching the first experiment."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict
from pathlib import Path

from mevzuat_rag.chat.clients import OllamaClient
from mevzuat_rag.chat.generator import REFUSAL_EN, REFUSAL_TR, SYSTEM_PROMPT, build_user_prompt
from mevzuat_rag.chat.retriever import ChunkRetriever, RetrievedChunk
from mevzuat_rag.finetune.dataset import validate_records
from mevzuat_rag.finetune.prepare import contextual_question, digest
from mevzuat_rag.indexing.build import get_collection

# Entire related groups, not merely the exact question articles, stay out of updates.
FINAL_GROUPS = {("6698", f"MADDE {n}") for n in range(14, 19)} | {
    ("5809", f"MADDE {n}") for n in range(15, 22)
}
OLD_FRESH_GROUPS = {("5809", f"MADDE {n}") for n in (31, 32, 34, *range(47, 55))}


def validate_iteration(records: list[dict], golden: list[dict], old_fresh: list[dict]) -> None:
    reserved = golden + [
        {
            "question": r["question"],
            "expected_law": c["mevzuat_no"],
            "expected_article": c["article_label"],
        }
        for r in old_fresh
        for c in r["context"]
    ]
    validate_records(records, reserved)
    for r in records:
        if r["provenance"].get("agent_review_status") != "accepted":
            raise ValueError("Every label needs explicit agent source-review acceptance")
        for c in r["context"]:
            article = c["mevzuat_no"], c["article_label"]
            if r["split"] in {"train", "valid"} and article in FINAL_GROUPS | OLD_FRESH_GROUPS:
                raise ValueError("Reserved final/regression group entered updates")
        for span in r["support"]:
            source = next(c for c in r["context"] if c["id"] == span["source_id"])
            if source["text"][span["start"] : span["end"]] != span["quote"]:
                raise ValueError("Supporting span offsets are incorrect")


def validate_review(seeds_path: Path, review: str) -> None:
    """Bind acceptance to the exact reviewed input, not merely stable record IDs."""
    reviewed = re.search(r"Reviewed input:.*?SHA-256\s*`([a-f0-9]{64})`", review, re.S)
    if reviewed is None or reviewed[1] != digest(seeds_path):
        raise ValueError("Seeds differ from the exact agent-reviewed input")


def bind_reference(seed: dict, context: list[RetrievedChunk]) -> str | None:
    """A missing source has no numeric citation in the actual inference context."""
    if not seed["answerable"]:
        return REFUSAL_EN if seed["language"] == "en" else REFUSAL_TR
    for marker, chunk in enumerate(context, 1):
        if chunk.id == seed["source_id"]:
            return seed["target"].replace("[E]", f"[{marker}]")
    return None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds", type=Path, default=Path("experiments/lora-v2/seeds.json"))
    p.add_argument("--root", type=Path, default=Path("data/experiments/lora-v2"))
    p.add_argument(
        "--review", type=Path, default=Path("docs/experiments/v2-dataset-source-review.md")
    )
    args = p.parse_args()
    dataset = args.root / "dataset"
    evaluation = args.root / "evaluation.json"
    if dataset.exists() or evaluation.exists():
        raise SystemExit("Iteration freeze exists; choose a new root")
    seeds = json.loads(args.seeds.read_text())["records"]
    review = args.review.read_text()
    validate_review(args.seeds, review)
    for seed in seeds:
        if f"| {seed['id']} | accepted |" not in review:
            raise ValueError(f"Missing accepted source review: {seed['id']}")
    all_chunks = {}
    for path in Path("data/chunks").glob("*.jsonl"):
        for line in path.read_text().splitlines():
            chunk = json.loads(line)
            if chunk.get("article_label"):
                all_chunks[chunk["id"]] = chunk
    group_articles = {}
    for seed in seeds:
        if seed.get("source_id"):
            c = all_chunks[seed["source_id"]]
            group_articles.setdefault(seed["split"], set()).add(
                (c["mevzuat_no"], c["article_label"])
            )
    client = OllamaClient()
    retriever = ChunkRetriever(client, get_collection(Path("data/index")))
    records = []
    final_cases = []
    for seed in seeds:
        query = seed.get("resolved") or seed["question"]
        ranked = retriever.retrieve(query, top_k=313)
        allowed = group_articles[seed["split"]]
        filtered = [c for c in ranked if (c.mevzuat_no, c.article_label) in allowed]
        context = filtered[:6]
        support = []
        anchored = False
        if seed["answerable"]:
            source = next(c for c in filtered if c.id == seed["source_id"])
            if source.id not in {c.id for c in context}:
                context = context[:5] + [source]
                anchored = True
            quote = seed["quote"]
            start = source.text.index(quote)
            support = [
                {"source_id": source.id, "quote": quote, "start": start, "end": start + len(quote)}
            ]
            marker = next(n for n, c in enumerate(context, 1) if c.id == source.id)
            target = seed["target"].replace("[E]", f"[{marker}]")
        else:
            target = REFUSAL_EN if seed["language"] == "en" else REFUSAL_TR
        record = {
            **{k: seed[k] for k in ("id", "split", "group", "question", "language", "answerable")},
            "target": target,
            "context": [asdict(c) for c in context],
            "support": support,
            "resolved": seed.get("resolved"),
            "history": seed.get("history", []),
            "provenance": {
                "method": "Codex source-grounded authoring; no teacher-model bulk labels",
                "semantic_review": str(args.review),
                "agent_review_status": "accepted",
                "agent_review_sha256": digest(args.review),
                "human_review": None,
                "legal_validation": None,
                "seed_sha256": digest(args.seeds),
                "source_files_sha256": {
                    p.name: digest(p) for p in Path("data/chunks").glob("*.jsonl")
                },
                "retrieval": (
                    "bge-m3 full ranking filtered to split-allowed articles; up to six chunks"
                ),
                "source_anchored": anchored,
                "full_ranked_ids": [c.id for c in ranked],
            },
        }
        records.append(record)
        if seed["split"] != "test":
            continue
        # Actual full-index retrieval, without source injection or split filtering.
        hits = ranked[:6]
        if seed.get("resolved"):
            ids = {c.id for c in hits}
            hits += [c for c in retriever.retrieve(seed["question"], top_k=3) if c.id not in ids]
        source = all_chunks[seed["source_id"]] if seed["answerable"] else None
        final_cases.append(
            {
                "id": seed["id"],
                "suite": "final",
                "question": seed["question"],
                "contextual_question": contextual_question(record),
                "query": query,
                "language": seed["language"],
                "answerable": seed["answerable"],
                "history": seed.get("history", []),
                "expected_sources": [source["id"]] if source else [],
                "expected_law": source["mevzuat_no"] if source else None,
                "expected_article": source["article_label"] if source else None,
                "context": [asdict(c) for c in hits],
                "reference_target": bind_reference(seed, hits),
                "reference_target_source_bound": seed.get("target"),
                "reference_support": support,
                "first_user_prompt": build_user_prompt(
                    contextual_question(record), hits, language=seed["language"]
                ),
            }
        )
    golden = json.loads(Path("src/mevzuat_rag/eval/golden_set.json").read_text())["questions"]
    old_fresh = [
        json.loads(line)
        for line in Path("data/experiments/lora/dataset/test-records.jsonl")
        .read_text()
        .splitlines()
    ]
    validate_iteration(records, golden, old_fresh)
    dataset.mkdir(parents=True)
    manifest = {
        "seed_sha256": digest(args.seeds),
        "review_sha256": digest(args.review),
        "splits": {},
        "reserved_final_groups": sorted(FINAL_GROUPS),
        "reserved_old_fresh_groups": sorted(OLD_FRESH_GROUPS),
        "test_policy": (
            "New final article groups frozen before pilot; never loaded by training; "
            "no tuning after final scoring"
        ),
    }
    for split in ("train", "valid", "test"):
        subset = [r for r in records if r["split"] == split]
        path = args.root / f"{split}-records.jsonl"
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in subset))
        manifest["splits"][split] = {
            "count": len(subset),
            "sha256": digest(path),
            "positive": sum(r["answerable"] for r in subset),
            "groups": sorted({r["group"] for r in subset}),
            "source_anchored": sum(r["provenance"]["source_anchored"] for r in subset),
        }
        if split == "test":
            continue
        path = dataset / f"{split}.jsonl"
        messages = []
        for r in subset:
            messages.append(
                {
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {
                            "role": "user",
                            "content": build_user_prompt(
                                contextual_question(r),
                                [RetrievedChunk(**c) for c in r["context"]],
                                language=r["language"],
                            ),
                        },
                        {"role": "assistant", "content": r["target"]},
                    ]
                }
            )
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in messages))
        manifest["splits"][split]["messages_sha256"] = digest(path)
    (dataset / "manifest.json").write_text(json.dumps(manifest, indent=2))
    old_eval = json.loads(Path("data/experiments/lora/evaluation.json").read_text())
    for row in old_eval["cases"]:
        row["suite"] = "old-fresh-regression" if row["suite"] == "fresh" else "golden"
    old_eval.update(
        cases=final_cases + old_eval["cases"],
        dataset_manifest_sha256=digest(dataset / "manifest.json"),
        regression_origin_sha256=digest(Path("data/experiments/lora/evaluation.json")),
    )
    evaluation.write_text(json.dumps(old_eval, ensure_ascii=False, indent=2))
    (args.root / "freeze.json").write_text(
        json.dumps(
            {
                "evaluation_sha256": digest(evaluation),
                "dataset_manifest_sha256": digest(dataset / "manifest.json"),
                "source_review_sha256": digest(args.review),
            },
            indent=2,
        )
    )
    print(json.dumps(manifest, indent=2))
    print(f"Frozen {len(final_cases)} new final + 64 regression cases: {digest(evaluation)}")


if __name__ == "__main__":
    main()

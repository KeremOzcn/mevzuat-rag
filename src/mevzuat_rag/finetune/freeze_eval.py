"""Freeze full-index retrieval for the fresh probes and unchanged golden regression set."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from mevzuat_rag.chat.clients import OllamaClient
from mevzuat_rag.chat.generator import SYSTEM_PROMPT, build_user_prompt
from mevzuat_rag.chat.retriever import ChunkRetriever
from mevzuat_rag.finetune.prepare import contextual_question, digest
from mevzuat_rag.indexing.build import get_collection


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/experiments/lora/dataset"))
    parser.add_argument(
        "--output", type=Path, default=Path("data/experiments/lora/evaluation.json")
    )
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("Evaluation freeze exists; use a new path")
    golden_path = Path("src/mevzuat_rag/eval/golden_set.json")
    golden = json.loads(golden_path.read_text())["questions"]
    fresh = [json.loads(x) for x in (args.dataset / "test-records.jsonl").read_text().splitlines()]
    client = OllamaClient()
    retriever = ChunkRetriever(client, get_collection(Path("data/index")))
    rows = []
    for suite, cases in (("fresh", fresh), ("golden", golden)):
        for r in cases:
            query = r.get("resolved") or r["question"]
            # Reference resolution is frozen, so both arms receive identical evidence.
            # Follow-up probes assess grounded answering after resolution, not rewrite quality.
            hits = retriever.retrieve(query)
            if r.get("resolved"):
                ids = {x.id for x in hits}
                hits += [x for x in retriever.retrieve(r["question"], top_k=3) if x.id not in ids]
            row = {
                "id": r["id"],
                "suite": suite,
                "question": r["question"],
                "contextual_question": contextual_question(r),
                "query": query,
                "language": r["language"],
                "answerable": r["answerable"],
                "history": r.get("history", []),
                "expected_sources": (
                    [s["source_id"] for s in r["support"]] if suite == "fresh" else []
                ),
                "expected_law": r.get("expected_law", "5809" if r["answerable"] else None),
                "expected_article": r.get("expected_article"),
                "context": [asdict(x) for x in hits],
                "reference_target": r.get("target"),
                "reference_support": r.get("support"),
            }
            if suite == "fresh" and r["answerable"]:
                sid = row["expected_sources"][0]
                source = next(c for c in r["context"] if c["id"] == sid)
                row["expected_article"] = source["article_label"]
            row["first_user_prompt"] = build_user_prompt(
                row["contextual_question"], hits, language=r["language"]
            )
            rows.append(row)
    artifact = {
        "system_prompt": SYSTEM_PROMPT,
        "dataset_manifest_sha256": digest(args.dataset / "manifest.json"),
        "golden_sha256": digest(golden_path),
        "corpus_sha256": {p.name: digest(p) for p in Path("data/chunks").glob("*.jsonl")},
        "generation": {"temperature": 0, "seed": 0, "max_tokens": 768},
        "reviewer": "qwen2.5:7b; original publication gate and one repair",
        "cases": rows,
    }
    args.output.write_text(json.dumps(artifact, ensure_ascii=False, indent=2))
    print(f"Frozen {len(rows)} cases: {args.output}, sha256={digest(args.output)}")


if __name__ == "__main__":
    main()

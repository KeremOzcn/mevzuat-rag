"""Prepare a small, traceable source-authored dataset; never silently replace a freeze."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from mevzuat_rag.chat.clients import OllamaClient
from mevzuat_rag.chat.generator import REFUSAL_EN, REFUSAL_TR, SYSTEM_PROMPT, build_user_prompt
from mevzuat_rag.chat.retriever import ChunkRetriever, RetrievedChunk
from mevzuat_rag.finetune.dataset import validate_records
from mevzuat_rag.indexing.build import get_collection


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contextual_question(record: dict) -> str:
    question = record["question"]
    if record.get("resolved"):
        question += (
            f"\nResolved reference query: {record['resolved']}\n"
            "The reference query may be imperfect. Preserve the original question's "
            "intent, including requests for exceptions, limits or changes."
        )
    return question


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds", type=Path, default=Path("experiments/lora/seeds.json"))
    p.add_argument("--output", type=Path, default=Path("data/experiments/lora/dataset"))
    args = p.parse_args()
    if args.output.exists():
        raise SystemExit(
            "Dataset output exists; use another output directory to preserve its freeze"
        )
    seeds = json.loads(args.seeds.read_text())
    golden_path = Path("src/mevzuat_rag/eval/golden_set.json")
    golden = json.loads(golden_path.read_text())["questions"]
    collection = get_collection(Path("data/index"))
    client = OllamaClient()
    groups = {}
    for seed in seeds["positive"]:
        groups.setdefault(seed["split"], set()).add(f"MADDE {seed['article']}")
    records = []
    candidates = []
    for seed in seeds["positive"]:
        for lang in ("tr", "en"):
            candidates.append(
                {
                    **seed,
                    "language": lang,
                    "question": seed[f"{lang}_q"],
                    "target": seed[f"{lang}_a"],
                    "answerable": True,
                }
            )
    candidates += [{**x, "answerable": False} for x in seeds["negative"]]
    candidates += [{**x, "answerable": True} for x in seeds["followups"]]
    for i, c in enumerate(candidates, start=1):
        # Retrieve within one split's article group. Select the authored source and
        # best distractor, retaining rank order. This distribution differs from app top-6.
        labels = sorted(groups[c["split"]])
        query = c.get("resolved", c["question"])
        hits = collection.query(
            query_embeddings=client.embed([query]),
            n_results=20,
            where={"$and": [{"mevzuat_no": "5809"}, {"article_label": {"$in": labels}}]},
        )
        ranked = ChunkRetriever._to_chunks(hits)
        support = []
        if c["answerable"]:
            source_id = f"5809:madde-{c['article']}:{c.get('part', 1)}"
            source = next(x for x in ranked if x.id == source_id)
            start = source.text.index(c["span"])
            end = source.text.index(c["end"], start) + len(c["end"])
            support = [
                {
                    "source_id": source.id,
                    "quote": source.text[start:end],
                    "start": start,
                    "end": end,
                }
            ]
            other = next(x for x in ranked if x.id != source_id)
            selected_ids = {source_id, other.id}
            context = [x for x in ranked if x.id in selected_ids]
            marker = next(n for n, x in enumerate(context, 1) if x.id == source_id)
            target = c["target"].replace("[E]", f"[{marker}]")
        else:
            context = ranked[:2]
            target = REFUSAL_TR if c["language"] == "tr" else REFUSAL_EN
        record = {
            "id": f"local-{i:03}",
            "split": c["split"],
            "group": c["group"],
            "question": c["question"],
            "language": c["language"],
            "answerable": c["answerable"],
            "target": target,
            "context": [asdict(x) for x in context],
            "support": support,
            "resolved": c.get("resolved"),
            "history": (
                [[c["history_question"], c["history_answer"]]] if c.get("history_question") else []
            ),
            "provenance": {
                "method": "Codex source-grounded authoring, no teacher-model generation",
                "semantic_review": "Codex author plus separate agent source review; see review doc",
                "human_review": None,
                "legal_validation": None,
                "seed_file": str(args.seeds),
                "seed_sha256": digest(args.seeds),
                "retrieval": "bge-m3 split-local ranking; authored source plus best distractor",
                "retrieved_ids": [x.id for x in ranked],
                "source_file": "data/chunks/5809.jsonl",
                "source_sha256": digest(Path("data/chunks/5809.jsonl")),
            },
        }
        records.append(record)
    validate_records(records, golden)
    args.output.mkdir(parents=True)
    manifest = {
        "schema_version": 1,
        "golden_sha256": digest(golden_path),
        "seed_sha256": digest(args.seeds),
        "splits": {},
        "test_policy": "Frozen before pilot; not loaded by training or used for selection",
    }
    for split in ("train", "valid", "test"):
        subset = [r for r in records if r["split"] == split]
        path = args.output / f"{split}-records.jsonl"
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in subset))
        manifest["splits"][split] = {
            "count": len(subset),
            "sha256": digest(path),
            "groups": sorted({r["group"] for r in subset}),
        }
        if split == "test":
            continue
        messages = []
        for r in subset:
            context = [RetrievedChunk(**x) for x in r["context"]]
            messages.append(
                {
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {
                            "role": "user",
                            "content": build_user_prompt(
                                contextual_question(r), context, language=r["language"]
                            ),
                        },
                        {"role": "assistant", "content": r["target"]},
                    ]
                }
            )
        path = args.output / f"{split}.jsonl"
        path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in messages))
        manifest["splits"][split]["messages_sha256"] = digest(path)
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

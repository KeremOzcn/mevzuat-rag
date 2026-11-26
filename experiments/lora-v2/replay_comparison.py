"""Reproduce final service outcomes from actual cached model responses, with no model calls."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from mevzuat_rag.chat.retriever import RetrievedChunk
from mevzuat_rag.chat.service import MevzuatChatService
from mevzuat_rag.finetune.batch_compare import DeferredClient, load_generation_cache
from mevzuat_rag.finetune.compare import FrozenRetriever, pipeline_hashes, verify_freeze
from mevzuat_rag.finetune.prepare import digest

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--root", type=Path, required=True)
parser.add_argument("--arm", choices=("base", "adapter"), required=True)
parser.add_argument("--cache", type=Path)
args = parser.parse_args()
root = args.root
result_path = root / f"{args.arm}-results.json"
result = json.loads(result_path.read_text())
if result["status"] != "completed" or result["pipeline_hashes"] != pipeline_hashes():
    raise ValueError("Only a completed unchanged pipeline can replay")
frozen_path = root / "evaluation.json"
if result["frozen_sha256"] != digest(frozen_path):
    raise ValueError("Frozen inputs changed")
frozen = json.loads(frozen_path.read_text())
verify_freeze(frozen)
generations = {}
if args.cache:
    generations, _ = load_generation_cache(args.cache, root, args.arm, frozen_path)
for path in (root / f"{args.arm}-phases").glob("generation-*.jsonl"):
    for line in path.read_text().splitlines():
        row = json.loads(line)
        generations[row["key"]] = {k: row[k] for k in ("response", "elapsed_seconds")}
reviews = json.loads((root / f"{args.arm}-phases/review-cache.json").read_text())


class NoLiveCalls:
    def chat_json(self, *args, **kwargs):
        raise AssertionError("Replay attempted a live review")


client = DeferredClient(generations, reviews, NoLiveCalls(), args.arm)
expected = {r["id"]: r for r in result["rows"]}
if set(expected) != {r["id"] for r in frozen["cases"]}:
    raise ValueError("Completed results do not cover the exact frozen cases")
for row in frozen["cases"]:
    client.calls = []
    answer = MevzuatChatService(
        client, FrozenRetriever([RetrievedChunk(**c) for c in row["context"]])
    ).ask(row["contextual_question"], language=row["language"])
    if asdict(answer) != expected[row["id"]]["answer"]:
        raise ValueError(f"Replay differs for {row['id']}")
proof = {
    "arm": args.arm,
    "all_final_outcomes_replayed": len(expected),
    "actual_response_caches_only": True,
    "live_calls": 0,
    "results_sha256": digest(result_path),
    "evaluation_sha256": digest(frozen_path),
}
(root / f"{args.arm}-replay-proof.json").write_text(json.dumps(proof, indent=2))
print(json.dumps(proof, indent=2))

"""Freeze newly reviewed final questions/evidence before any v3 tuning."""

import json
import re
import shutil
from dataclasses import asdict
from pathlib import Path

import requests

from mevzuat_rag.chat.clients import OllamaClient
from mevzuat_rag.chat.generator import REFUSAL_EN, REFUSAL_TR, build_user_prompt
from mevzuat_rag.chat.retriever import ChunkRetriever
from mevzuat_rag.finetune.prepare import contextual_question, digest
from mevzuat_rag.indexing.build import get_collection

root = Path("data/experiments/lora-v3")
output = root / "evaluation.json"
if output.exists():
    raise ValueError("Final freeze exists; preserve it")
seeds_path = Path("experiments/lora-v3/final-seeds.json")
review_path = Path("docs/experiments/v3-final-source-review.md")
seeds = json.loads(seeds_path.read_text())
reviewed = re.search(r"Accepted seed SHA-256: `([a-f0-9]{64})`", review_path.read_text())
if reviewed is None or reviewed[1] != digest(seeds_path):
    raise ValueError("Final seeds differ from independent accepted review")
for source_path, expected_hash in seeds["source_files_sha256"].items():
    if digest(Path(source_path)) != expected_hash:
        raise ValueError("Reviewed source snapshot changed")
chunks = {
    r["id"]: r
    for p in Path("data/chunks").glob("*.jsonl")
    for r in map(json.loads, p.read_text().splitlines())
    if r.get("article_label")
}
for seed in seeds["records"]:
    if seed["answerable"]:
        source = chunks[seed["source_id"]]
        assert source["text"][seed["start"] : seed["end"]] == seed["quote"]
        assert seed["source_url"] == source["source_url"]
reserved = {("5809", f"MADDE {n}") for n in range(61, 67)} | {
    ("5651", "EK MADDE 4"),
    ("5651", "EK MADDE 5"),
}
for split in ("train", "valid"):
    records = Path(f"data/experiments/lora-v2/{split}-records.jsonl")
    for record in map(json.loads, records.read_text().splitlines()):
        assert not any((c["mevzuat_no"], c["article_label"]) in reserved for c in record["context"])
client = OllamaClient()
retriever = ChunkRetriever(client, get_collection(Path("data/index")))
rows = []
for seed in seeds["records"]:
    query = seed.get("resolved") or seed["question"]
    hits = retriever.retrieve(query)
    if seed.get("resolved"):
        ids = {c.id for c in hits}
        hits += [c for c in retriever.retrieve(seed["question"], top_k=3) if c.id not in ids]
    source = chunks[seed["source_id"]] if seed["answerable"] else None
    marker = next((n for n, c in enumerate(hits, 1) if source and c.id == source["id"]), None)
    target = (
        (seed["target"].replace("[E]", f"[{marker}]") if marker else None)
        if source
        else (REFUSAL_EN if seed["language"] == "en" else REFUSAL_TR)
    )
    row = {
        "id": seed["id"],
        "suite": "final-v3",
        "question": seed["question"],
        "contextual_question": contextual_question(seed),
        "query": query,
        "language": seed["language"],
        "answerable": seed["answerable"],
        "history": seed.get("history", []),
        "expected_sources": [source["id"]] if source else [],
        "expected_law": source["mevzuat_no"] if source else None,
        "expected_article": source["article_label"] if source else None,
        "context": [asdict(c) for c in hits],
        "reference_target": target,
        "reference_target_source_bound": seed.get("target"),
        "reference_support": [
            {
                "source_id": source["id"],
                "quote": seed["quote"],
                "start": seed["start"],
                "end": seed["end"],
            }
        ]
        if source
        else [],
        "first_user_prompt": build_user_prompt(
            contextual_question(seed), hits, language=seed["language"]
        ),
    }
    rows.append(row)
old_path = Path("data/experiments/lora-v2/evaluation.json")
old = json.loads(old_path.read_text())
for row in old["cases"]:
    if row["suite"] == "final":
        row["suite"] = "v2-final-regression"
old.update(
    cases=rows + old["cases"],
    regression_origin_sha256=digest(old_path),
    final_seed_sha256=digest(seeds_path),
    final_review_sha256=digest(review_path),
)
output.write_text(json.dumps(old, ensure_ascii=False, indent=2))
(root / "freeze.json").write_text(
    json.dumps(
        {
            "evaluation_sha256": digest(output),
            "final_seed_sha256": digest(seeds_path),
            "final_review_sha256": digest(review_path),
            "policy": (
                "Frozen before decoding/model/checkpoint tuning; final outcomes never tuning labels"
            ),
            "source_files_sha256": seeds["source_files_sha256"],
            "new_reserved_groups": sorted(reserved),
            "human_review": None,
            "legal_validation": None,
        },
        indent=2,
    )
)
(root / "dataset").mkdir()
for name in ("train.jsonl", "valid.jsonl", "manifest.json"):
    shutil.copyfile(Path("data/experiments/lora-v2/dataset") / name, root / "dataset" / name)
requests.post(
    "http://127.0.0.1:11434/api/generate",
    json={"model": client.embed_model_name(), "keep_alive": 0},
    timeout=30,
).raise_for_status()
print(f"Frozen {len(rows)} new final and78 regression cases: {digest(output)}")
print(
    "Expected final sources present:",
    sum(r["reference_target"] is not None for r in rows if r["answerable"]),
)

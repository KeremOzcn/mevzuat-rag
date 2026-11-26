"""Select exact checkpoints only after validation contract and source-review guards pass."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path

from mevzuat_rag.chat.citations import validate
from mevzuat_rag.chat.generator import REFUSAL_EN, REFUSAL_TR, SYSTEM_PROMPT, build_user_prompt
from mevzuat_rag.chat.retriever import RetrievedChunk
from mevzuat_rag.finetune.prepare import contextual_question, digest

QUALITY_FIELDS = (
    "supported",
    "responsive",
    "conditions_complete",
    "citations_correct",
    "language_correct",
)


def require(condition: bool, message: str) -> None:
    """Enforce provenance checks even when Python optimization is enabled."""
    if not condition:
        raise ValueError(message)


def bind_responses(reviewed: list[dict], actual: list[dict], records: list[dict]) -> None:
    """Bind each judgment to the exact response and original validation prompt."""
    expected = {r["id"]: r for r in records}
    require(
        len(reviewed) == len(actual) == len(expected)
        and {r["id"] for r in reviewed} == {r["id"] for r in actual} == set(expected),
        "Validation response coverage differs",
    )
    actual_by_id = {r["id"]: r for r in actual}
    for judgment in reviewed:
        row = actual_by_id[judgment["id"]]
        record = expected[row["id"]]
        require(
            digest_text(row["response"]) == judgment["response_sha256"],
            "Source judgment does not bind actual response",
        )
        prompt = build_user_prompt(
            contextual_question(record),
            [RetrievedChunk(**c) for c in record["context"]],
            language=record["language"],
        )
        require(
            row["system"] == SYSTEM_PROMPT and row["user"] == prompt,
            "Response was generated from a different validation prompt",
        )


def review_errors(
    baseline: list[dict], reviewed: list[dict], actual: list[dict], records: list[dict]
) -> list[str]:
    """Use attributed source judgments plus real responses, never loss as a factual score."""
    expected = {r["id"] for r in records}
    maps = [{r["id"]: r for r in rows} for rows in (baseline, reviewed, actual)]
    if any(len(rows) != len(records) for rows in (baseline, reviewed, actual)) or any(
        set(rows) != expected for rows in maps
    ):
        return ["validation_case_coverage_mismatch"]
    before, after, responses = maps
    errors = []
    for record in records:
        ident = record["id"]
        response = responses[ident]["response"].strip()
        if not record["answerable"]:
            refusal = REFUSAL_EN if record["language"] == "en" else REFUSAL_TR
            if response != refusal:
                errors.append(f"{ident}:noncanonical_negative")
            continue
        if response in (REFUSAL_EN, REFUSAL_TR):
            errors.append(f"{ident}:new_unnecessary_refusal")
        context = [RetrievedChunk(**c) for c in record["context"]]
        if validate(response, context).contract_errors or len(response.split()) > 150:
            errors.append(f"{ident}:citation_or_length_contract")
        for field in QUALITY_FIELDS:
            if before[ident].get(field) is True and after[ident].get(field) is not True:
                errors.append(f"{ident}:regressed_{field}")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument(
        "--baseline-review",
        type=Path,
        default=Path("docs/experiments/v3-qwen3-validation-review.json"),
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--decision-output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.decision_output.exists():
        raise ValueError("Selection artifacts exist; preserve them")
    baseline_report = json.loads(args.baseline_review.read_text())
    baseline = baseline_report["variants"]["greedy"]
    require(
        digest(Path(baseline["artifact"])) == baseline["artifact_sha256"],
        "Baseline response artifact changed",
    )
    base_metadata_path = Path(baseline["artifact"]).with_suffix(".metadata.json")
    require(
        digest(base_metadata_path) == baseline["metadata_sha256"],
        "Baseline generation metadata changed",
    )
    base_metadata = json.loads(base_metadata_path.read_text())
    review = json.loads(args.review.read_text())
    require(
        review["base_review_sha256"] == digest(args.baseline_review),
        "Baseline source review changed",
    )
    policy = json.loads(Path("experiments/lora-v3/validation-manifest.json").read_text())
    require(
        review["tasks_sha256"] in policy["allowed_task_hashes"],
        "Tasks are not approved validation tasks",
    )
    record_path = Path(policy["validation_records"])
    require(
        digest(record_path) == policy["validation_records_sha256"], "Validation records changed"
    )
    records = [json.loads(line) for line in record_path.read_text().splitlines()]
    bind_responses(
        baseline["rows"],
        [json.loads(line) for line in Path(baseline["artifact"]).read_text().splitlines()],
        records,
    )
    require(base_metadata["adapter"] is None, "Baseline must be unadapted")
    exact_path = args.run / "checkpoint-validation.json"
    exact = json.loads(exact_path.read_text())
    require(
        digest(exact_path) == review["exact_saved_checkpoint_loss_record_sha256"],
        "Exact saved-checkpoint loss record changed",
    )
    losses = {r["checkpoint"]: r["val_loss"] for r in exact["checkpoints"]}
    require(
        len(losses) == len(exact["checkpoints"]) and all(math.isfinite(v) for v in losses.values()),
        "Checkpoint losses must be unique and finite",
    )
    reviewed_names = {Path(e["saved_checkpoint"]).name for e in review["checkpoints"].values()}
    if reviewed_names != set(losses) or len(review["checkpoints"]) != len(losses):
        raise ValueError("Source review does not cover every exact saved checkpoint")
    candidates, decisions = [], []
    for entry in review["checkpoints"].values():
        weight = Path(entry["saved_checkpoint"])
        require(weight.resolve().parent == args.run.resolve(), "Checkpoint is outside run")
        require(digest(weight) == entry["saved_checkpoint_sha256"], "Checkpoint changed")
        require(
            digest(Path(entry["inference_adapter"]) / "adapters.safetensors") == digest(weight),
            "Reloaded adapter differs from saved checkpoint",
        )
        response_path = Path(entry["artifact"])
        metadata_path = response_path.with_suffix(".metadata.json")
        if digest(metadata_path) != entry["metadata_sha256"]:
            raise ValueError("Validation generation metadata changed")
        metadata = json.loads(metadata_path.read_text())
        require(
            metadata["adapter"] is not None
            and Path(metadata["adapter"]).resolve() == Path(entry["inference_adapter"]).resolve(),
            "Generation metadata names a different adapter",
        )
        require(
            digest(Path(entry["inference_adapter"]) / "adapter_config.json")
            == digest(args.run / "adapter_config.json"),
            "Reloaded adapter configuration differs from training run",
        )
        require(
            metadata["status"] == base_metadata["status"] == "completed",
            "Validation generation did not complete",
        )
        for field in (
            "model",
            "tasks_sha256",
            "temperature",
            "seed",
            "max_tokens",
            "repetition_penalty",
            "repetition_context",
            "top_p",
            "top_k",
        ):
            if metadata[field] != base_metadata[field]:
                raise ValueError("Baseline/checkpoint generation conditions differ")
        require(
            metadata["tasks_sha256"] == review["tasks_sha256"],
            "Response tasks differ from source review",
        )
        require(digest(response_path) == entry["artifact_sha256"], "Response artifact changed")
        actual = [json.loads(line) for line in response_path.read_text().splitlines()]
        bind_responses(entry["rows"], actual, records)
        errors = review_errors(baseline["rows"], entry["rows"], actual, records)
        decisions.append(
            {"checkpoint": weight.name, "validation_loss": losses[weight.name], "errors": errors}
        )
        if not errors:
            candidates.append((losses[weight.name], weight))
    decision = {
        "criterion": (
            "Minimum exact validation loss among canonical-negative, citation-safe "
            "and per-case source-nonregressing checkpoints"
        ),
        "candidates": decisions,
        "review_sha256": digest(args.review),
        "human_legal_validation": None,
    }
    if not candidates:
        decision["status"] = "no_qualifying_adapter"
        args.decision_output.write_text(json.dumps(decision, indent=2))
        print(json.dumps(decision, indent=2))
        raise SystemExit(1)
    loss, chosen = min(candidates)
    args.output.mkdir(parents=True)
    shutil.copyfile(chosen, args.output / "adapters.safetensors")
    shutil.copyfile(args.run / "adapter_config.json", args.output / "adapter_config.json")
    decision.update(
        status="selected",
        checkpoint=str(chosen),
        validation_loss=loss,
        adapter_sha256=digest(chosen),
    )
    (args.output / "selection.json").write_text(json.dumps(decision, indent=2))
    args.decision_output.write_text(json.dumps(decision, indent=2))
    print(json.dumps(decision, indent=2))


def digest_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


if __name__ == "__main__":
    main()

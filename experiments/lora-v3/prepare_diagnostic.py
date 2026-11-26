"""Lock one rejected adapter for a diagnostic holdout comparison, without promotion."""

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

from mevzuat_rag.finetune.compare import pipeline_hashes, verify_freeze
from mevzuat_rag.finetune.prepare import digest

root = Path("data/experiments/lora-v3")
out = root / "diagnostic-comparison"
weight = root / "full-lr5e5/0000016_adapters.safetensors"
expected_weight = "8a73a519be0e859e3a900ab18efa7eabdd4b93a52ce3db077947d2d415be332d"
expected_evaluation = "28d8941e81dbb76271c5a0fe452aebd4e7e9d5f9dab28909a9bcb0dd3eaa2aa9"
expected_model = "2a73c6c248601ab904e035548abd8e6abb65ea27dcb5f342fb0a8910eb44173f"
review_path = Path("docs/experiments/v3-lr5e5-checkpoint-review.json")
review = json.loads(review_path.read_text())["checkpoints"]["16"]
if out.exists():
    raise ValueError("Diagnostic artifacts exist; preserve them")
for path, expected in (
    (weight, expected_weight),
    (root / "evaluation.json", expected_evaluation),
    (root / "model/model.safetensors", expected_model),
):
    if digest(path) != expected:
        raise ValueError(f"Frozen artifact changed: {path}")
if review["saved_checkpoint_sha256"] != expected_weight:
    raise ValueError("Source review does not bind this adapter")
if not review["summary"]["passes_no_new_positive_regression_guard"]:
    raise ValueError("Diagnostic candidate gained a positive validation regression")
verify_freeze(json.loads((root / "evaluation.json").read_text()))
out.mkdir()
for name, target in (
    ("model", root / "model"),
    (".venv", Path("data/experiments/lora/.venv")),
    ("dataset", root / "dataset-repair-views"),
):
    (out / name).symlink_to(target.resolve(), target_is_directory=True)
for name in ("evaluation.json", "freeze.json"):
    shutil.copyfile(root / name, out / name)
(out / "selected").mkdir()
shutil.copyfile(weight, out / "selected/adapters.safetensors")
shutil.copyfile(weight.parent / "adapter_config.json", out / "selected/adapter_config.json")
decision = {
    "status": "diagnostic_only_not_promoted",
    "locked_at_utc": datetime.now(UTC).isoformat(),
    "checkpoint": str(weight),
    "adapter_sha256": expected_weight,
    "base_weight_sha256": expected_model,
    "evaluation_sha256": expected_evaluation,
    "validation_source_review_sha256": digest(review_path),
    "validation_summary": review["summary"],
    "reason": (
        "Strongest source-reviewed positive validation candidate: 5/6 strict answers "
        "versus base 4/6, with no per-case positive quality regression. It fails the "
        "canonical negative contract and remains rejected for promotion. The final "
        "comparison measures generalization; it cannot retroactively erase that failure."
    ),
    "selected_directory": "Existing runner interface name only; not a promotion decision",
    "further_tuning_after_this_lock": False,
    "application_default_changed": False,
    "pipeline_hashes": pipeline_hashes(),
    "human_legal_validation": None,
}
(out / "selected/selection.json").write_text(json.dumps(decision, indent=2))
(out / "diagnostic-lock.json").write_text(json.dumps(decision, indent=2))
print(json.dumps(decision, indent=2))

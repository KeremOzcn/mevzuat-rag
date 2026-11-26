"""Select a saved adapter using validation loss only, preserving all checkpoints."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from mevzuat_rag.finetune.prepare import digest


def select_checkpoint(run: Path, metrics: list[dict]) -> tuple[float, Path]:
    candidates = []
    for row in metrics:
        if row.get("checkpoint"):
            # Training callbacks run BEFORE the update; select only independently
            # evaluated saved weights, never infer a checkpoint from an iteration.
            path = run / row["checkpoint"]
            if path.is_file():
                candidates.append((row["val_loss"], path))
    if not candidates:
        raise ValueError("No saved checkpoint has a validation loss")
    return min(candidates)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("data/experiments/lora/full"))
    parser.add_argument("--output", type=Path, default=Path("data/experiments/lora/selected"))
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("Selection output exists; choose a new directory")
    metrics = json.loads((args.run / "checkpoint-validation.json").read_text())["checkpoints"]
    loss, checkpoint = select_checkpoint(args.run, metrics)
    args.output.mkdir(parents=True)
    shutil.copy2(checkpoint, args.output / "adapters.safetensors")
    shutil.copy2(args.run / "adapter_config.json", args.output / "adapter_config.json")
    selection = {
        "criterion": "minimum validation loss among full-run saved checkpoints; test not used",
        "checkpoint": str(checkpoint),
        "validation_loss": loss,
        "adapter_sha256": digest(args.output / "adapters.safetensors"),
    }
    (args.output / "selection.json").write_text(json.dumps(selection, indent=2))
    print(json.dumps(selection, indent=2))


if __name__ == "__main__":
    main()

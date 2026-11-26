"""Evaluate the exact saved adapter weights on validation only, in the MLX env."""

from __future__ import annotations

import argparse
import gc
import json
import shutil
import time
from pathlib import Path
from types import SimpleNamespace


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("data/experiments/lora/full"))
    args = parser.parse_args()
    output = args.run / "checkpoint-validation.json"
    if output.exists():
        raise SystemExit("Exact checkpoint validation exists; use a new run")
    import mlx.core as mx
    import numpy as np
    from mlx_lm import load
    from mlx_lm.tuner.datasets import CacheDataset, load_dataset
    from mlx_lm.tuner.trainer import evaluate

    config = json.loads((args.run / "adapter_config.json").read_text())
    # Fresh test data is neither loaded nor scored: its file is outside this directory.
    config["test"] = False
    mx.set_memory_limit(config.get("memory_limit_gib", 4) * 1024**3)
    if config.get("wired_limit_gib") is not None:
        mx.set_wired_limit(config["wired_limit_gib"] * 1024**3)
    mx.set_cache_limit(256 * 1024**2)
    results = []
    started = time.monotonic()
    for checkpoint in sorted(args.run.glob("[0-9]*_adapters.safetensors")):
        staged = args.run / "validation-adapters" / checkpoint.stem
        staged.mkdir(parents=True)
        shutil.copy2(checkpoint, staged / "adapters.safetensors")
        shutil.copy2(args.run / "adapter_config.json", staged / "adapter_config.json")
        np.random.seed(config["seed"])
        mx.random.seed(config["seed"])
        model, tokenizer = load(config["model"], adapter_path=str(staged))
        _, valid, _ = load_dataset(SimpleNamespace(**config), tokenizer)
        loss = evaluate(
            model,
            CacheDataset(valid),
            batch_size=1,
            num_batches=-1,
            max_seq_length=config["max_seq_length"],
        )
        results.append(
            {
                "checkpoint": checkpoint.name,
                "val_loss": float(loss),
                "completed_updates": int(checkpoint.name.split("_")[0]),
                "validation_examples": len(valid),
            }
        )
        print(json.dumps(results[-1]), flush=True)
        del model, tokenizer, valid
        gc.collect()
        mx.clear_cache()
    output.write_text(
        json.dumps(
            {
                "method": "exact saved weights, prompt-masked validation only; all batches",
                "checkpoints": results,
                "elapsed_seconds": time.monotonic() - started,
                "mlx_peak_memory_bytes": mx.get_peak_memory(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

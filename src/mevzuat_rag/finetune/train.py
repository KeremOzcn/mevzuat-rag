"""Run inside the isolated MLX environment; local JSONL metrics, no telemetry."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import re
import resource
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace


def swap_used_mib() -> float:
    text = subprocess.check_output(["sysctl", "vm.swapusage"], text=True)
    return float(re.search(r"used = ([\d.]+)M", text)[1])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    out = Path(config["adapter_path"])
    if out.exists():
        raise SystemExit("Run directory exists; choose a fresh adapter_path")
    out.mkdir(parents=True)
    # These imports are intentionally outside the application's dependency graph.
    import mlx.core as mx
    import numpy as np
    from mlx_lm import load
    from mlx_lm.lora import CONFIG_DEFAULTS, train_model
    from mlx_lm.tuner.callbacks import TrainingCallback
    from mlx_lm.tuner.datasets import load_dataset

    started = time.monotonic()
    initial_swap = swap_used_mib()
    mx.set_memory_limit(config.get("memory_limit_gib", 4) * 1024**3)
    if config.get("wired_limit_gib") is not None:
        mx.set_wired_limit(config["wired_limit_gib"] * 1024**3)
    mx.set_cache_limit(256 * 1024**2)
    settings = {**CONFIG_DEFAULTS, **config}
    settings["report_to"] = None
    settings["test"] = False
    settings["trust_remote_code"] = False
    ns = SimpleNamespace(**settings)
    np.random.seed(ns.seed)
    mx.random.seed(ns.seed)
    lengths = []
    metric_path = out / "metrics.jsonl"

    class Metrics(TrainingCallback):
        def write(self, kind, info):
            swap = swap_used_mib()
            row = {
                "kind": kind,
                **info,
                "elapsed_seconds": time.monotonic() - started,
                "swap_used_mib": swap,
                "swap_growth_mib": swap - initial_swap,
                "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            }
            with metric_path.open("a") as f:
                f.write(json.dumps(row) + "\n")
            if swap - initial_swap > 512:
                raise RuntimeError("Pilot safety stop: swap grew more than 512 MiB")

        def on_train_loss_report(self, info):
            self.write("train", info)

        def on_val_loss_report(self, info):
            self.write("validation", info)

    status, error = "failed", None
    try:
        model, tokenizer = load(ns.model)
        for split in ("train", "valid"):
            for line in (Path(ns.data) / f"{split}.jsonl").read_text().splitlines():
                sample = json.loads(line)
                lengths.append(len(tokenizer.apply_chat_template(sample["messages"])))
        if max(lengths) > ns.max_seq_length:
            raise ValueError(
                f"Refusing silent target truncation: {max(lengths)} > {ns.max_seq_length}"
            )
        datasets = load_dataset(ns, tokenizer)
        train_model(ns, model, datasets[0], datasets[1], Metrics())
        status = "completed"
    except Exception as exc:
        error = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        summary = {
            "status": status,
            "error": error,
            "elapsed_seconds": time.monotonic() - started,
            "mlx_peak_memory_bytes": mx.get_peak_memory(),
            "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "initial_swap_mib": initial_swap,
            "final_swap_mib": swap_used_mib(),
            "max_sequence_tokens": max(lengths, default=None),
            "min_sequence_tokens": min(lengths, default=None),
            "configuration": settings,
            "versions": {
                p: importlib.metadata.version(p)
                for p in ("mlx", "mlx-lm", "transformers", "numpy", "huggingface-hub")
            },
        }
        (out / "run.json").write_text(json.dumps(summary, indent=2))
        print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()

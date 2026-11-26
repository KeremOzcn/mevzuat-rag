"""Real MLX generation in an isolated subprocess; exits before reviewer residency."""

from __future__ import annotations

import argparse
import hashlib
import json
import resource
import time
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tasks", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--adapter", type=Path)
    p.add_argument("--model", type=Path, default=Path("data/experiments/lora/model"))
    p.add_argument("--memory-limit-gib", type=int, default=4)
    p.add_argument("--wired-limit-gib", type=int, default=2)
    args = p.parse_args()
    if args.output.exists():
        raise SystemExit("Generation output exists; choose a fresh path")
    import mlx.core as mx
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    from mevzuat_rag.finetune.train import swap_used_mib

    initial_swap = swap_used_mib()
    source_sha256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    swap_samples = []
    started = time.monotonic()
    load_seconds, tasks, completed = None, [], 0
    status, error = "failed", None
    try:
        mx.set_memory_limit(args.memory_limit_gib * 1024**3)
        mx.set_cache_limit(256 * 1024**2)
        mx.set_wired_limit(args.wired_limit_gib * 1024**3)
        model, tokenizer = load(
            str(args.model), adapter_path=str(args.adapter) if args.adapter else None
        )
        load_seconds = time.monotonic() - started
        tasks = json.loads(args.tasks.read_text())
        with args.output.open("w") as output:
            for n, task in enumerate(tasks, 1):
                mx.random.seed(0)
                prompt = tokenizer.apply_chat_template(
                    [
                        {"role": "system", "content": task["system"]},
                        {"role": "user", "content": task["user"]},
                    ],
                    tokenize=False,
                    add_generation_prompt=True,
                )
                start = time.monotonic()
                response = generate(
                    model,
                    tokenizer,
                    prompt=prompt,
                    max_tokens=768,
                    sampler=make_sampler(temp=0),
                    prefill_step_size=512,
                    verbose=False,
                ).strip()
                row = {**task, "response": response, "elapsed_seconds": time.monotonic() - start}
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
                output.flush()
                completed += 1
                swap = swap_used_mib()
                swap_samples.append(swap)
                if swap - initial_swap > 512:
                    raise RuntimeError("Generator safety stop: swap grew more than 512 MiB")
                mx.clear_cache()
                print(f"Generated {n}/{len(tasks)}", flush=True)
        status = "completed"
    except BaseException as exc:
        error = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        memory = {
            "status": status,
            "error": error,
            "completed_requests": completed,
            "generator_source_sha256": source_sha256,
            "requests": len(tasks),
            "model": str(args.model),
            "memory_limit_gib": args.memory_limit_gib,
            "wired_limit_gib": args.wired_limit_gib,
            "initial_swap_mib": initial_swap,
            "swap_samples_mib": swap_samples,
            "max_swap_growth_mib": max(swap_samples, default=initial_swap) - initial_swap,
            "adapter": str(args.adapter) if args.adapter else None,
            "mlx_peak_memory_bytes": mx.get_peak_memory(),
            "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "load_seconds": load_seconds,
            "elapsed_seconds": time.monotonic() - started,
            "scope": "Generator subprocess only; reviewer not resident",
            "generation": {"temperature": 0, "seed": 0, "max_tokens": 768},
            "prefill_step_size": 512,
            "prompt_cache_entries": 0,
        }
        args.output.with_suffix(".memory.json").write_text(json.dumps(memory, indent=2))


if __name__ == "__main__":
    main()

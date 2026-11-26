"""Run bounded, hash-allowlisted validation probes in the isolated MLX environment."""

import argparse
import hashlib
import json
import time
from pathlib import Path


def validate_tasks(tasks: Path, manifest: Path) -> list[dict]:
    policy = json.loads(manifest.read_text())
    if hashlib.sha256(tasks.read_bytes()).hexdigest() not in policy["allowed_task_hashes"]:
        raise ValueError("Probe tasks are not approved validation prompts")
    records = Path(policy["validation_records"])
    if hashlib.sha256(records.read_bytes()).hexdigest() != policy["validation_records_sha256"]:
        raise ValueError("Approved validation records changed")
    rows = json.loads(tasks.read_text())
    if len(rows) != len(policy["validation_ids"]) or {r["id"] for r in rows} != set(
        policy["validation_ids"]
    ):
        raise ValueError("Probe tasks do not cover the exact validation cases")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--adapter", type=Path)
    parser.add_argument(
        "--tasks", type=Path, default=Path("data/experiments/lora-v3/validation-tasks.json")
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--temperature", type=float, default=0)
    parser.add_argument("--repetition-penalty", type=float, default=1)
    parser.add_argument("--repetition-context", type=int, default=20)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Probe output exists; preserve it")
    rows = validate_tasks(args.tasks, Path("experiments/lora-v3/validation-manifest.json"))
    import mlx.core as mx
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_logits_processors, make_sampler

    from mevzuat_rag.finetune.train import swap_used_mib

    mx.set_memory_limit(8 * 1024**3)
    mx.set_cache_limit(256 * 1024**2)
    mx.set_wired_limit(4 * 1024**3)
    initial_swap = swap_used_mib()
    started = time.monotonic()
    samples = []
    load_seconds, status, error = None, "failed", None
    try:
        model, tokenizer = load(
            str(args.model), adapter_path=str(args.adapter) if args.adapter else None
        )
        load_seconds = time.monotonic() - started
        with args.output.open("x") as output:
            for row in rows:
                mx.random.seed(0)
                prompt = tokenizer.apply_chat_template(
                    [
                        {"role": "system", "content": row["system"]},
                        {"role": "user", "content": row["user"]},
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
                    sampler=make_sampler(temp=args.temperature, top_p=0.8, top_k=20),
                    logits_processors=make_logits_processors(
                        repetition_penalty=args.repetition_penalty,
                        repetition_context_size=args.repetition_context,
                    ),
                    prefill_step_size=512,
                    verbose=False,
                ).strip()
                output.write(
                    json.dumps(
                        {**row, "response": response, "elapsed_seconds": time.monotonic() - start},
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                output.flush()
                swap = swap_used_mib()
                samples.append(swap)
                if swap - initial_swap > 512:
                    raise RuntimeError("Probe stopped for >512 MiB swap growth")
                mx.clear_cache()
                print(row["id"], len(response.split()), "words", flush=True)
        status = "completed"
    except Exception as exc:
        error = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        args.output.with_suffix(".metadata.json").write_text(
            json.dumps(
                {
                    "status": status,
                    "error": error,
                    "scope": (
                        "Hash-allowlisted validation only; "
                        "no final questions or tuning labels generated"
                    ),
                    "model": str(args.model),
                    "adapter": str(args.adapter) if args.adapter else None,
                    "tasks_sha256": hashlib.sha256(args.tasks.read_bytes()).hexdigest(),
                    "generator_source_sha256": hashlib.sha256(
                        Path(__file__).read_bytes()
                    ).hexdigest(),
                    "temperature": args.temperature,
                    "repetition_penalty": args.repetition_penalty,
                    "repetition_context": args.repetition_context,
                    "top_p": 0.8,
                    "top_k": 20,
                    "seed": 0,
                    "max_tokens": 768,
                    "load_seconds": load_seconds,
                    "elapsed_seconds": time.monotonic() - started,
                    "mlx_peak_memory_bytes": mx.get_peak_memory(),
                    "initial_swap_mib": initial_swap,
                    "final_swap_mib": swap_used_mib(),
                    "swap_samples_mib": samples,
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()

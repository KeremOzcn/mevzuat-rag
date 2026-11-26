"""Download a pinned private MLX adapter and execute real inference."""

import argparse
import hashlib
import json
import time
from pathlib import Path

BASE = "mlx-community/Qwen2.5-1.5B-Instruct-4bit"
BASE_REVISION = "8b403126fc14f14cfc99bb4cfa72ecbc129ea677"
BASE_SHA256 = "0979f33d1bc58afcf696d13f57977644e7b11a6f0eec3e631d8e9463d18c0717"
ADAPTER_SHA256 = "86e0d1a438db88bd596a5bee1faf1db18d2bb7d6d418c76b8284d64c0523afd7"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True)
    p.add_argument("--revision", required=True)
    p.add_argument("--download-dir", type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    import mlx.core as mx
    from huggingface_hub import snapshot_download
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    adapter = snapshot_download(
        args.repo,
        revision=args.revision,
        local_dir=args.download_dir,
        allow_patterns=["adapters.safetensors", "adapter_config.json"],
    )
    base = snapshot_download(
        BASE, revision=BASE_REVISION, allow_patterns=["*.safetensors", "*.json", "*.txt", "*.jinja"]
    )
    if sha256(Path(adapter) / "adapters.safetensors") != ADAPTER_SHA256:
        raise ValueError("Downloaded adapter hash differs")
    if sha256(Path(base) / "model.safetensors") != BASE_SHA256:
        raise ValueError("Pinned base hash differs")
    mx.set_memory_limit(4 * 1024**3)
    mx.set_cache_limit(256 * 1024**2)
    mx.random.seed(0)
    started = time.monotonic()
    model, tokenizer = load(base, adapter_path=adapter)
    prompt = tokenizer.apply_chat_template(
        [
            {
                "role": "system",
                "content": (
                    "Answer only from the supplied source. "
                    "Use a numbered citation. Explain in English."
                ),
            },
            {
                "role": "user",
                "content": (
                    "[1] 6698 sayılı Kanun — MADDE 19: Kurumun karar organı Kuruldur.\n"
                    "Question: Which body is the Authority's decision-making organ?"
                ),
            },
        ],
        tokenize=False,
        add_generation_prompt=True,
    )
    response = generate(
        model, tokenizer, prompt=prompt, max_tokens=128, sampler=make_sampler(temp=0), verbose=False
    )
    if not response.strip():
        raise ValueError("Inference returned empty output")
    proof = {
        "repo": args.repo,
        "revision": args.revision,
        "download_location": adapter,
        "base": BASE,
        "base_revision": BASE_REVISION,
        "adapter_sha256": sha256(Path(adapter) / "adapters.safetensors"),
        "response": response,
        "elapsed_seconds": time.monotonic() - started,
        "mlx_peak_memory_bytes": mx.get_peak_memory(),
        "scope": (
            "Actual adapter download and inference; "
            "not a legal-quality or pipeline acceptance claim"
        ),
    }
    if args.output:
        args.output.write_text(json.dumps(proof, ensure_ascii=False, indent=2))
    print(json.dumps(proof, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

"""Measure a loopback MLX server's lifetime peak allocations in the isolated env."""

from __future__ import annotations

import argparse
import json
import resource
import signal
import sys
import time
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8088)
    args = parser.parse_args()
    if args.metrics.exists():
        raise SystemExit("Metrics file exists; choose a new path")
    import mlx.core as mx
    from mlx_lm import server

    mx.set_memory_limit(4 * 1024**3)
    mx.set_cache_limit(256 * 1024**2)
    # The server otherwise raises the wired limit to the device recommendation.
    # Keep this experiment within a small budget alongside the fixed reviewer.
    server.maybe_set_recommended_wired_limit = lambda: mx.set_wired_limit(2 * 1024**3)
    started = time.monotonic()
    sys.argv = [
        "mlx_lm.server",
        "--model",
        "data/experiments/lora/model",
        "--host",
        "127.0.0.1",
        "--port",
        str(args.port),
        "--prompt-cache-size",
        "0",
        "--prefill-step-size",
        "512",
    ]
    if args.adapter:
        sys.argv += ["--adapter-path", str(args.adapter)]

    def stop(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    try:
        server.main()
    finally:
        args.metrics.write_text(
            json.dumps(
                {
                    "mlx_peak_memory_bytes": mx.get_peak_memory(),
                    "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    "elapsed_seconds": time.monotonic() - started,
                    "adapter": str(args.adapter) if args.adapter else None,
                    "scope": "MLX server lifetime only; Ollama reviewer and application excluded",
                    "prompt_cache_entries": 0,
                    "prefill_step_size": 512,
                    "wired_limit_bytes": 2 * 1024**3,
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()

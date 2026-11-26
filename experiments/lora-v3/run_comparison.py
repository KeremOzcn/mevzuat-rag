"""Run the paired staged comparison with a global-swap safety supervisor."""

import argparse
import json
import os
import re
import signal
import subprocess
import time
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--root", type=Path, required=True)
parser.add_argument("--base-cache", type=Path)
parser.add_argument("--memory-limit-gib", type=int, default=8)
parser.add_argument("--wired-limit-gib", type=int, default=4)
args = parser.parse_args()
root = args.root


def swap():
    return float(
        re.search(
            r"used = ([\d.]+)M", subprocess.check_output(["sysctl", "vm.swapusage"], text=True)
        )[1]
    )


for arm in ["base", "adapter"]:
    baseline = swap()
    started = time.monotonic()
    high = 0
    with (
        (root / f"{arm}-supervisor-swap.jsonl").open("x") as mem,
        (root / f"{arm}-comparison.log").open("x") as log,
    ):
        proc = subprocess.Popen(
            [
                "uv",
                "run",
                "python",
                "-u",
                "-m",
                "mevzuat_rag.finetune.batch_compare",
                "--root",
                str(root),
                "--arm",
                arm,
                "--unload-after-review",
                "--memory-limit-gib",
                str(args.memory_limit_gib),
                "--wired-limit-gib",
                str(args.wired_limit_gib),
            ]
            + (
                ["--generation-cache", str(args.base_cache)]
                if arm == "base" and args.base_cache
                else []
            ),
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            while proc.poll() is None:
                used = swap()
                growth = used - baseline
                mem.write(
                    json.dumps(
                        {
                            "elapsed_seconds": time.monotonic() - started,
                            "global_swap_mib": used,
                            "growth_mib": growth,
                        }
                    )
                    + "\n"
                )
                mem.flush()
                high = high + 1 if growth > 512 else 0
                if high >= 3:
                    os.killpg(proc.pid, signal.SIGTERM)
                    proc.wait(timeout=30)
                    raise RuntimeError(f"{arm} stopped: >512 MiB swap growth for three samples")
                time.sleep(5)
            if proc.returncode:
                raise RuntimeError(f"{arm} exited {proc.returncode}; inspect retained logs")
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=30)
    print(arm, "completed", round(time.monotonic() - started, 1), "seconds", flush=True)

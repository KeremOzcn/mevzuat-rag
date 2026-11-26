"""Evaluate the unchanged service by staging generator and reviewer residency.

Real responses are cached by exact prompt. Missing generations suspend a case;
after the MLX subprocess exits the same service resumes through cached real calls.
This preserves repair/gate decisions without co-resident models or a weaker gate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from dataclasses import asdict
from pathlib import Path
from urllib.parse import urlparse

import requests

from mevzuat_rag.chat.clients import OLLAMA_BASE_URL, OllamaClient
from mevzuat_rag.chat.generator import SYSTEM_PROMPT
from mevzuat_rag.chat.retriever import RetrievedChunk
from mevzuat_rag.chat.service import MevzuatChatService
from mevzuat_rag.finetune.compare import FrozenRetriever, pipeline_hashes, summarize, verify_freeze
from mevzuat_rag.finetune.prepare import digest


def call_key(system: str, user: str, schema=None) -> str:
    content = json.dumps([system, user, schema], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(content.encode()).hexdigest()


class MissingGeneration(Exception):
    def __init__(self, system, user):
        self.system, self.user = system, user
        self.key = call_key(system, user)
        super().__init__(self.key)


class DeferredClient:
    def __init__(self, generations, reviews, reviewer, model, review_cache_path=None):
        self.generations, self.reviews, self.reviewer = generations, reviews, reviewer
        self.model, self.calls = model, []
        self.review_cache_path = review_cache_path

    def model_name(self):
        return self.model

    def chat(self, system, user):
        if system != SYSTEM_PROMPT:
            raise ValueError("Frozen evaluation must not perform live query rewriting")
        key = call_key(system, user)
        if key not in self.generations:
            raise MissingGeneration(system, user)
        row = self.generations[key]
        self.calls.append({"kind": "generation", "system": system, "user": user, **row})
        return row["response"]

    def chat_json(self, system, user, *, schema=None):
        key = call_key(system, user, schema)
        if key not in self.reviews:
            start = time.monotonic()
            response = self.reviewer.chat_json(system, user, schema=schema)
            self.reviews[key] = {"response": response, "elapsed_seconds": time.monotonic() - start}
            if self.review_cache_path is not None:
                self.review_cache_path.write_text(json.dumps(self.reviews, ensure_ascii=False))
        row = self.reviews[key]
        self.calls.append({"kind": "review", "system": system, "user": user, **row})
        return row["response"]


class UnloadingReviewer(OllamaClient):
    """Preserve every review request, then discard its model and accumulated prompt cache."""

    def chat_json(self, system: str, user: str, *, schema: dict | None = None) -> str:
        try:
            return super().chat_json(system, user, schema=schema)
        finally:
            requests.post(
                f"{self._base_url}/api/generate",
                json={"model": self.model_name(), "keep_alive": 0},
                timeout=30,
            ).raise_for_status()


def load_generation_cache(path: Path, root: Path, arm: str, frozen_path: Path) -> tuple[dict, dict]:
    """Reuse actual responses only when trace, model, arm and settings provenance match."""
    provenance = json.loads(path.with_suffix(".provenance.json").read_text())
    expected = {
        "trace_sha256": digest(path),
        "model_weight_sha256": digest(root / "model/model.safetensors"),
        "adapter_sha256": digest(root / "selected/adapters.safetensors")
        if arm == "adapter"
        else None,
        "generation": {"temperature": 0, "seed": 0, "max_tokens": 768},
        "frozen_sha256": digest(frozen_path),
        "arm": arm,
    }
    if any(provenance.get(k) != value for k, value in expected.items()):
        raise ValueError("Generation cache model/arm/settings/trace provenance differs")
    if not provenance.get("origin_artifacts"):
        raise ValueError("Generation cache requires retained origin artifacts")
    for artifact in provenance["origin_artifacts"]:
        if digest(Path(artifact["path"])) != artifact["sha256"]:
            raise ValueError("Generation cache origin artifact changed")
    cached = {}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        if call_key(row["system"], row["user"]) != row["key"]:
            raise ValueError("Cached generation key differs from its actual prompt")
        if row["key"] in cached:
            raise ValueError("Duplicate cached prompt")
        cached[row["key"]] = {k: row[k] for k in ("response", "elapsed_seconds")}
    return cached, provenance


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arm", choices=("base", "adapter"), required=True)
    p.add_argument("--generation-cache", type=Path)
    p.add_argument("--unload-after-review", action="store_true")
    p.add_argument("--root", type=Path, default=Path("data/experiments/lora"))
    p.add_argument("--memory-limit-gib", type=int, default=4)
    p.add_argument("--wired-limit-gib", type=int, default=2)
    args = p.parse_args()
    root = args.root
    output = root / f"{args.arm}-results.json"
    phase_dir = root / f"{args.arm}-phases"
    if output.exists() or phase_dir.exists():
        raise SystemExit("Staged output exists; use a fresh experiment root")
    if urlparse(OLLAMA_BASE_URL).hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Reviewer must be local")
    phase_dir.mkdir()
    frozen_path = root / "evaluation.json"
    if (root / "freeze.json").exists():
        freeze = json.loads((root / "freeze.json").read_text())
        if digest(frozen_path) != freeze["evaluation_sha256"]:
            raise ValueError("Evaluation differs from pre-training freeze")
    frozen = json.loads(frozen_path.read_text())
    verify_freeze(frozen)
    generations, reviews = {}, {}
    cache_provenance = None
    if args.generation_cache:
        generations, cache_provenance = load_generation_cache(
            args.generation_cache, root, args.arm, frozen_path
        )
    reviewer_type = UnloadingReviewer if args.unload_after_review else OllamaClient
    reviewer = reviewer_type(chat_model="qwen2.5:7b")
    client = DeferredClient(
        generations, reviews, reviewer, args.arm, phase_dir / "review-cache.json"
    )
    result = {
        "arm": args.arm,
        "mode": "staged_actual_model_responses",
        "frozen_sha256": digest(frozen_path),
        "model_path": str(root / "model"),
        "generator_memory_limit_gib": args.memory_limit_gib,
        "generator_wired_limit_gib": args.wired_limit_gib,
        "model_weight_sha256": digest(root / "model/model.safetensors"),
        "generation": frozen["generation"],
        "pipeline_hashes": pipeline_hashes(),
        "reviewer": "qwen2.5:7b",
        "reviewer_context_tokens": 16384,
        "unload_after_each_review": args.unload_after_review,
        "initial_generation_cache_provenance": cache_provenance,
        "initial_generation_cache_sha256": digest(args.generation_cache)
        if args.generation_cache
        else None,
        "latency_scope": (
            "Sum of actual generation/review call durations "
            "(review includes model unload when enabled); "
            "batch waits excluded; "
            "not interactive wall latency"
        ),
        "status": "running",
        "rows": [],
    }
    started = time.monotonic()
    try:
        for round_number in range(1, 4):
            pending, completed = {}, []
            for row in frozen["cases"]:
                client.calls = []
                retriever = FrozenRetriever([RetrievedChunk(**x) for x in row["context"]])
                try:
                    answer = MevzuatChatService(client, retriever).ask(
                        row["contextual_question"], language=row["language"]
                    )
                except MissingGeneration as missing:
                    pending[missing.key] = {
                        "key": missing.key,
                        "system": missing.system,
                        "user": missing.user,
                    }
                    continue
                completed.append(
                    {
                        "id": row["id"],
                        "suite": row["suite"],
                        "question": row["question"],
                        "language": row["language"],
                        "answerable": row["answerable"],
                        "expected_law": row["expected_law"],
                        "expected_article": row["expected_article"],
                        "expected_in_context": any(
                            c["mevzuat_no"] == row["expected_law"]
                            and c["article_label"] == row["expected_article"]
                            for c in row["context"]
                        ),
                        "answer": asdict(answer),
                        "calls": client.calls.copy(),
                        "elapsed_seconds": sum(c["elapsed_seconds"] for c in client.calls),
                    }
                )
                print(
                    args.arm,
                    "review pass",
                    round_number,
                    row["id"],
                    "published=" + str(not answer.is_refusal),
                    flush=True,
                )
            result.update(rows=completed, pending_generations=len(pending), round=round_number)
            output.write_text(json.dumps(result, ensure_ascii=False, indent=2))
            (phase_dir / "review-cache.json").write_text(json.dumps(reviews, ensure_ascii=False))
            if not pending:
                result.update(
                    status="completed",
                    summary=summarize(completed),
                    batch_wall_seconds=time.monotonic() - started,
                )
                output.write_text(json.dumps(result, ensure_ascii=False, indent=2))
                print(json.dumps(result["summary"], indent=2), flush=True)
                return
            # Explicitly unload only this experiment's reviewer before loading MLX.
            requests.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={"model": reviewer.model_name(), "keep_alive": 0},
                timeout=30,
            ).raise_for_status()
            tasks = phase_dir / f"generation-{round_number}-tasks.json"
            generated = phase_dir / f"generation-{round_number}.jsonl"
            tasks.write_text(json.dumps(list(pending.values()), ensure_ascii=False))
            cmd = [
                str(root / ".venv/bin/python"),
                "-u",
                "-m",
                "mevzuat_rag.finetune.generate_batch",
                "--memory-limit-gib",
                str(args.memory_limit_gib),
                "--wired-limit-gib",
                str(args.wired_limit_gib),
                "--model",
                str(root / "model"),
                "--tasks",
                str(tasks),
                "--output",
                str(generated),
            ]
            if args.arm == "adapter":
                cmd += ["--adapter", str(root / "selected")]
            env = dict(
                os.environ, PYTHONPATH="src", HF_HUB_OFFLINE="1", TOKENIZERS_PARALLELISM="false"
            )
            print(args.arm, "generating round", round_number, len(pending), flush=True)
            with (phase_dir / f"generation-{round_number}.log").open("w") as log:
                subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
            for line in generated.read_text().splitlines():
                item = json.loads(line)
                generations[item["key"]] = {k: item[k] for k in ("response", "elapsed_seconds")}
        raise RuntimeError("Service exceeded its two-generation bound")
    except Exception as exc:
        result.update(
            status="failed", error=f"{type(exc).__name__}: {exc}", failed_calls=client.calls
        )
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2))
        raise


if __name__ == "__main__":
    main()

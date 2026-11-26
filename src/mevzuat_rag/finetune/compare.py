"""Run the unchanged publication pipeline with frozen retrieval and a fixed reviewer."""

from __future__ import annotations

import argparse
import json
import statistics
import time
from dataclasses import asdict
from pathlib import Path

from mevzuat_rag.chat.clients import OllamaClient
from mevzuat_rag.chat.generator import SYSTEM_PROMPT, build_user_prompt
from mevzuat_rag.chat.retriever import RetrievedChunk
from mevzuat_rag.chat.service import MevzuatChatService
from mevzuat_rag.finetune.local_client import FixedReviewerClient, LocalMLXClient
from mevzuat_rag.finetune.prepare import digest


class FrozenRetriever:
    def __init__(self, chunks):
        self.chunks = chunks

    def retrieve(self, query, **kwargs):
        return self.chunks.copy()


def verify_freeze(frozen: dict) -> None:
    if frozen["system_prompt"] != SYSTEM_PROMPT:
        raise ValueError("Answer system prompt differs from the evaluation freeze")
    if frozen["generation"] != {"temperature": 0, "seed": 0, "max_tokens": 768}:
        raise ValueError("Generation settings differ from the evaluation freeze")
    for row in frozen["cases"]:
        prompt = build_user_prompt(
            row["contextual_question"],
            [RetrievedChunk(**x) for x in row["context"]],
            language=row["language"],
        )
        if prompt != row["first_user_prompt"]:
            raise ValueError(f"User prompt differs from freeze for {row['id']}")


def pipeline_hashes() -> dict:
    root = Path(__file__).parent.parent / "chat"
    return {p.name: digest(p) for p in root.glob("*.py")}


def summarize(rows: list[dict]) -> dict:
    summaries = {}
    for suite in {r["suite"] for r in rows}:
        selected = [r for r in rows if r["suite"] == suite]
        answerable = [r for r in selected if r["answerable"]]
        negatives = [r for r in selected if not r["answerable"]]
        published = [r for r in answerable if not r["answer"]["is_refusal"]]
        latencies = sorted(r["elapsed_seconds"] for r in selected)
        summaries[suite] = {
            "n": len(selected),
            "answerable": len(answerable),
            "gate_accepted_answerable": len(published),
            "answerable_withheld": len(answerable) - len(published),
            "expected_article_retrieved": sum(
                r.get("expected_in_context", True) for r in answerable
            ),
            "withheld_with_expected_article": sum(
                r.get("expected_in_context", True) and r["answer"]["is_refusal"] for r in answerable
            ),
            "out_of_scope_declined": sum(r["answer"]["is_refusal"] for r in negatives),
            "out_of_scope_total": len(negatives),
            "published_expected_article": sum(
                any(
                    s["mevzuat_no"] == r["expected_law"]
                    and s["article_label"] == r["expected_article"]
                    for s in r["answer"]["sources"]
                )
                for r in published
            ),
            "by_language": {
                lang: {
                    "answerable": sum(r["language"] == lang for r in answerable),
                    "gate_accepted": sum(r["language"] == lang for r in published),
                }
                for lang in ("en", "tr")
            },
            "latency_median_seconds": statistics.median(latencies),
            "latency_max_seconds": max(latencies),
            "semantic_quality": "Requires attributed review; gate approval is not legal accuracy",
        }
    return summaries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--frozen", type=Path, default=Path("data/experiments/lora/evaluation.json")
    )
    parser.add_argument("--url", default="http://127.0.0.1:8088")
    parser.add_argument("--model", default="data/experiments/lora/model")
    parser.add_argument("--arm", choices=("base", "adapter", "ollama-reference"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("Result exists; use a new output path")
    frozen = json.loads(args.frozen.read_text())
    verify_freeze(frozen)
    reviewer = OllamaClient()
    generator = reviewer if args.arm == "ollama-reference" else LocalMLXClient(args.url, args.model)
    client = FixedReviewerClient(generator, reviewer)
    result = {
        "arm": args.arm,
        "frozen_sha256": digest(args.frozen),
        "generation": frozen["generation"],
        "reviewer": reviewer.model_name(),
        "pipeline_hashes": pipeline_hashes(),
        "status": "running",
        "rows": [],
    }
    for row in frozen["cases"]:
        client.calls = []
        retriever = FrozenRetriever([RetrievedChunk(**x) for x in row["context"]])
        start = time.monotonic()
        try:
            answer = MevzuatChatService(client, retriever).ask(
                row["contextual_question"], language=row["language"]
            )
        except Exception as exc:
            result.update(
                status="failed",
                failed_case=row["id"],
                error=f"{type(exc).__name__}: {exc}",
                failed_calls=client.calls,
            )
            args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2))
            raise
        expected_in_context = any(
            c["mevzuat_no"] == row["expected_law"] and c["article_label"] == row["expected_article"]
            for c in row["context"]
        )
        result["rows"].append(
            {
                "id": row["id"],
                "suite": row["suite"],
                "question": row["question"],
                "language": row["language"],
                "answerable": row["answerable"],
                "expected_law": row["expected_law"],
                "expected_article": row["expected_article"],
                "expected_in_context": expected_in_context,
                "answer": asdict(answer),
                "calls": client.calls,
                "elapsed_seconds": round(time.monotonic() - start, 3),
            }
        )
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2))
        print(
            args.arm,
            row["suite"],
            row["id"],
            "published=" + str(not answer.is_refusal),
            "errors=" + str(answer.validation_errors),
            flush=True,
        )
    result.update(status="completed", summary=summarize(result["rows"]))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()

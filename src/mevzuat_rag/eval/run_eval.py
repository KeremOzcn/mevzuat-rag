"""Golden-set evaluation runner.

Two stages, independently runnable:

- Retrieval eval (fast, embeddings only): for every answerable golden
  question, score article-level hit@1/3/5 and MRR@10 under three
  configurations — dense top-6 (the app default), dense top-10, and an
  experimental lexical-rescue rerank of the top-20.
- Answer eval (slow, one LLM call per question): run the full pipeline per
  question with a fresh session, then check mechanically: refusal answers
  the unanswerable questions and nothing else; citation markers resolve;
  the expected article is among the cited sources.

Writes data/eval/report.json and prints a Markdown summary.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

from ..chat.clients import OllamaClient
from ..chat.retriever import ChunkRetriever
from ..chat.service import MevzuatChatService
from ..indexing.build import get_collection
from .golden import GoldenQuestion, load_golden_set
from .metrics import compute_answer_metrics, compute_retrieval_metrics, lexical_rescue_rerank

RETRIEVAL_MODES = ("dense-k6", "dense-k10", "lexical-rescue-k6")


def run_retrieval_eval(retriever: ChunkRetriever, questions: list[GoldenQuestion]) -> dict:
    expected = {q.id: (q.expected_law, q.expected_article) for q in questions if q.answerable}
    per_mode: dict[str, dict] = {}
    for mode in RETRIEVAL_MODES:
        started = time.time()
        retrieved: dict[str, list] = {}
        for question in questions:
            if not question.answerable:
                continue
            if mode == "dense-k6":
                chunks = retriever.retrieve(question.question)
            elif mode == "dense-k10":
                chunks = retriever.retrieve(question.question, top_k=10)
            else:
                chunks = lexical_rescue_rerank(
                    question.question, retriever.retrieve(question.question, top_k=20), top_k=6
                )
            retrieved[question.id] = chunks
        metrics = compute_retrieval_metrics(retrieved, expected)
        metrics["per_question"] = {
            question_id: [f"{chunk.mevzuat_no}:{chunk.article_label}" for chunk in chunks[:5]]
            for question_id, chunks in retrieved.items()
        }
        metrics["seconds"] = round(time.time() - started, 1)
        per_mode[mode] = metrics
    return per_mode


def run_answer_eval(
    service: MevzuatChatService, questions: list[GoldenQuestion]
) -> tuple[dict, list[dict]]:
    results: list[dict] = []
    started = time.time()
    for index, question in enumerate(questions, start=1):
        service.reset()
        answer = service.ask(question.question)
        results.append(
            {
                "id": question.id,
                "question": question.question,
                "language": question.language,
                "answerable": question.answerable,
                "is_refusal": answer.is_refusal,
                "has_markers": answer.has_markers,
                "invalid_markers": answer.invalid_markers,
                "cited_articles": sorted(
                    {s.article_label for s in answer.sources if s.article_label}
                ),
                "expected_article": question.expected_article,
                "text": answer.text,
            }
        )
        progress = f"[{index}/{len(questions)}] {question.id} refusal={answer.is_refusal}"
        print(f"{progress} sources={len(answer.sources)}")
    metrics = compute_answer_metrics(results)
    metrics["seconds"] = round(time.time() - started, 1)
    return metrics, results


def print_summary(report: dict) -> None:
    print("\n## Retrieval (article-level)")
    print("| mode | n | hit@1 | hit@3 | hit@5 | mrr@10 |")
    print("|---|---|---|---|---|---|")
    for mode, metrics in report.get("retrieval", {}).items():
        print(
            f"| {mode} | {metrics['n']} | {metrics['hit@1']} | {metrics['hit@3']} "
            f"| {metrics['hit@5']} | {metrics['mrr@10']} |"
        )
    print("\n## Answers")
    answers = report.get("answers", {})
    print("| metric | value |")
    print("|---|---|")
    for name in (
        "n",
        "n_answerable",
        "n_unanswerable",
        "refusal_correctness",
        "citation_validity",
        "cited_article_match",
    ):
        print(f"| {name} | {answers.get(name)} |")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mevzuat-rag eval", description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--golden", type=Path, default=None, help="override golden set file")
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--answers-only", action="store_true")
    parser.add_argument("--limit", type=int, default=None, help="only the first N questions")
    parser.add_argument("--output", type=Path, default=Path("data/eval/report.json"))
    args = parser.parse_args(argv)

    questions = load_golden_set(args.golden)
    if args.limit:
        questions = questions[: args.limit]

    client = OllamaClient()
    retriever = ChunkRetriever(client, get_collection(args.data_dir / "index"))

    report: dict = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "chat_model": client.model_name(),
        "embed_model": client.embed_model_name(),
        "golden_set": {
            "total": len(questions),
            "answerable": sum(1 for q in questions if q.answerable),
            "unanswerable": sum(1 for q in questions if not q.answerable),
        },
    }

    if not args.answers_only:
        print("running retrieval eval…")
        report["retrieval"] = run_retrieval_eval(retriever, questions)
    if not args.retrieval_only:
        print("running answer eval…")
        service = MevzuatChatService(client, retriever)
        metrics, detail = run_answer_eval(service, questions)
        report["answers"] = metrics
        report["answers_detail"] = detail

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nreport written to {args.output}")
    print_summary(report)
    return 0

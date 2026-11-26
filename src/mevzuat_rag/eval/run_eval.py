"""Golden-set evaluation runner.

Two stages, independently runnable:

- Retrieval eval (fast, embeddings only): for every answerable golden
  question, score article-level hit@1/3/5 and MRR@10 under three
  configurations — dense top-6 (the app default), dense top-10, and an
  experimental lexical-rescue rerank of the top-20.
- Answer eval (model generation and verification): run the full pipeline per
  question with a fresh session, then check mechanically: refusal answers
  the unanswerable questions and nothing else; citation markers resolve;
  the expected statute and article are among the cited sources. Language
  quality and faithfulness require an attributed manual review; the model's
  verification status is recorded only as a pipeline diagnostic.

Writes data/eval/report.json and prints a Markdown summary.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from dataclasses import asdict
from datetime import UTC, datetime
from importlib import resources
from pathlib import Path

from .. import __version__
from ..chat.clients import CHAT_OPTIONS, OllamaClient
from ..chat.generator import SYSTEM_PROMPT
from ..chat.retriever import DEFAULT_TOP_K, ChunkRetriever
from ..chat.service import _REWRITE_SYSTEM, MAX_HISTORY_TURNS, MevzuatChatService
from ..chat.verification import _REVIEW_SYSTEM
from ..indexing.build import get_collection
from ..ingest.chunk import DEFAULT_MAX_CHARS
from .golden import GOLDEN_SET_PACKAGE_PATH, GoldenQuestion, load_golden_set
from .metrics import compute_answer_metrics, compute_retrieval_metrics, lexical_rescue_rerank

RETRIEVAL_MODES = ("dense-k6", "dense-k10", "lexical-rescue-k6")


def _json_sha256(value: object) -> str:
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _snapshot(files: list[tuple[str, bytes]]) -> dict:
    entries = [
        {"path": name, "sha256": hashlib.sha256(content).hexdigest(), "size_bytes": len(content)}
        for name, content in sorted(files)
    ]
    return {"sha256": _json_sha256(entries), "files": entries}


def build_run_metadata(
    data_dir: Path, questions: list[GoldenQuestion], golden_path: Path | None = None
) -> dict:
    """Fingerprint exact inputs and runtime source, without depending on mtimes or paths."""
    corpus = _snapshot(
        [
            (f"chunks/{path.name}", path.read_bytes())
            for path in (data_dir / "chunks").glob("*.jsonl")
            if path.stem.isdecimal()
        ]
    )
    source_root = Path(__file__).resolve().parents[1]
    source = _snapshot(
        [
            (path.relative_to(source_root).as_posix(), path.read_bytes())
            for path in source_root.rglob("*.py")
        ]
    )
    golden_bytes = (
        golden_path.read_bytes()
        if golden_path is not None
        else resources.files("mevzuat_rag.eval").joinpath(GOLDEN_SET_PACKAGE_PATH).read_bytes()
    )
    configuration = {
        "chat_options": dict(CHAT_OPTIONS),
        "retrieval_modes": list(RETRIEVAL_MODES),
        "default_top_k": DEFAULT_TOP_K,
        "max_history_turns": MAX_HISTORY_TURNS,
        "chunk_default_max_chars": DEFAULT_MAX_CHARS,
    }
    prompts = {
        "answer_system": SYSTEM_PROMPT,
        "rewrite_system": _REWRITE_SYSTEM,
        "verification_system": _REVIEW_SYSTEM,
    }
    return {
        "provenance": {
            "schema_version": 1,
            "package_version": __version__,
            "corpus": corpus,
            "source_package": source,
            "prompts": {
                name: {"sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest()}
                for name, prompt in prompts.items()
            },
            "configuration": {"sha256": _json_sha256(configuration), "values": configuration},
        },
        "golden_set": {
            "source": golden_path.name if golden_path is not None else GOLDEN_SET_PACKAGE_PATH,
            "sha256": hashlib.sha256(golden_bytes).hexdigest(),
            "evaluated_questions_sha256": _json_sha256(
                [asdict(question) for question in questions]
            ),
            "total": len(questions),
            "answerable": sum(question.answerable for question in questions),
            "unanswerable": sum(not question.answerable for question in questions),
            "by_language": {
                language: {
                    "total": sum(question.language == language for question in questions),
                    "answerable": sum(
                        question.language == language and question.answerable
                        for question in questions
                    ),
                    "unanswerable": sum(
                        question.language == language and not question.answerable
                        for question in questions
                    ),
                }
                for language in sorted({question.language for question in questions})
            },
        },
    }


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
        question_started = time.monotonic()
        answer = service.new_session().ask(question.question, language=question.language)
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
                "cited_sources": [
                    {
                        "marker": source.marker,
                        "chunk_id": source.chunk_id,
                        "mevzuat_no": source.mevzuat_no,
                        "article_label": source.article_label,
                        "law_title": source.law_title,
                        "quote": source.quote,
                        "url": source.url,
                    }
                    for source in answer.sources
                ],
                "expected_law": question.expected_law,
                "expected_article": question.expected_article,
                "text": answer.text,
                "latency_seconds": round(time.monotonic() - question_started, 2),
                "refusal_reason": getattr(answer, "refusal_reason", ""),
                "verification_status": getattr(answer, "verification_status", ""),
                "validation_errors": getattr(answer, "validation_errors", []),
                "manual_review": {
                    "reviewer": None,
                    "language_correct": None,
                    "faithful": None,
                    "notes": "",
                },
            }
        )
        progress = f"[{index}/{len(questions)}] {question.id} refusal={answer.is_refusal}"
        print(
            f"{progress} sources={len(answer.sources)} reason={answer.refusal_reason} "
            f"checks={','.join(answer.validation_errors)}",
            flush=True,
        )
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
        "n_citation_required",
        "n_citation_valid",
        "n_missing_markers",
        "cited_article_match",
        "canonical_refusal_language_match",
        "n_canonical_refusals",
        "manual_language_correctness",
        "n_language_reviewed",
        "manual_faithfulness",
        "n_faithfulness_reviewed",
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
    collection = get_collection(args.data_dir / "index")
    metadata = collection.metadata or {}
    stored_model = metadata.get("embedding_model")
    dimension = metadata.get("embedding_dimension")
    rebuild_instruction = "run `python -m mevzuat_rag.indexing --rebuild` for this data directory"
    if not stored_model or type(dimension) is not int or dimension < 1:
        raise ValueError(f"Index embedding identity is unverified; {rebuild_instruction}")
    if stored_model != client.embed_model_name():
        raise ValueError(f"Embedding model differs from the index; {rebuild_instruction}")
    retriever = ChunkRetriever(client, collection)

    report: dict = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "chat_model": client.model_name(),
        "embed_model": client.embed_model_name(),
        **build_run_metadata(args.data_dir, questions, args.golden),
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

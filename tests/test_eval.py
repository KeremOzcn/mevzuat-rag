"""Tests for the golden set and evaluation metrics."""

from types import SimpleNamespace

import pytest

from helpers import make_chunk
from mevzuat_rag.chat.generator import REFUSAL_EN, REFUSAL_TR
from mevzuat_rag.chat.service import ChatAnswer
from mevzuat_rag.eval.golden import GoldenQuestion, load_golden_set
from mevzuat_rag.eval.metrics import (
    compute_answer_metrics,
    compute_retrieval_metrics,
    first_article_rank,
    lexical_rescue_rerank,
)
from mevzuat_rag.eval.run_eval import build_run_metadata, run_answer_eval
from mevzuat_rag.eval.run_eval import main as eval_main


def test_golden_set_loads_with_balanced_mix():
    questions = load_golden_set()
    answerable = [q for q in questions if q.answerable]
    unanswerable = [q for q in questions if not q.answerable]
    assert len(questions) >= 40
    assert len(unanswerable) >= 5
    assert {q.language for q in questions} == {"tr", "en"}
    assert all(q.expected_article for q in answerable)
    laws = {q.expected_law for q in answerable}
    assert laws == {"6563", "6698", "5651", "5809", "7194"}


def test_first_article_rank_matches_law_and_label():
    chunks = [make_chunk(chunk_id="5809:madde-55:1"), make_chunk(chunk_id="6563:madde-6:1")]
    assert first_article_rank(chunks, "6563", "MADDE 6") == 2
    assert first_article_rank(chunks, "6563", "MADDE 7") is None
    # same label, wrong law must not match
    assert first_article_rank(chunks, "5651", "MADDE 5") is None


def test_compute_retrieval_metrics_hit_and_mrr():
    q1_chunks = [make_chunk(chunk_id="6563:preamble:1"), make_chunk(chunk_id="6563:madde-6:1")]
    q2_chunks = [make_chunk(chunk_id="6563:madde-6:1")]
    q3_chunks = [make_chunk(chunk_id="6698:madde-4:1")]
    expected = {
        "q1": ("6563", "MADDE 6"),
        "q2": ("6563", "MADDE 6"),
        "q3": ("6563", "MADDE 6"),
    }
    metrics = compute_retrieval_metrics(
        {"q1": q1_chunks, "q2": q2_chunks, "q3": q3_chunks}, expected
    )

    assert metrics["n"] == 3
    assert metrics["hit@1"] == round(1 / 3, 4)  # only q2 hits at rank 1
    assert metrics["hit@3"] == round(2 / 3, 4)  # q1 hits at rank 2
    assert metrics["hit@5"] == round(2 / 3, 4)
    assert metrics["mrr@10"] == round((1 + 0.5) / 3, 4)


def test_compute_answer_metrics_counts_refusals_and_citations():
    answers = [
        {
            "answerable": True,
            "is_refusal": False,
            "has_markers": True,
            "invalid_markers": [],
            "cited_articles": ["MADDE 6"],
            "cited_sources": [{"mevzuat_no": "6563", "article_label": "MADDE 6"}],
            "expected_law": "6563",
            "expected_article": "MADDE 6",
        },
        {
            "answerable": True,
            "is_refusal": False,
            "has_markers": True,
            "invalid_markers": [7],
            "cited_articles": [],
            "cited_sources": [],
            "expected_law": "6563",
            "expected_article": "MADDE 6",
        },
        {
            "answerable": False,
            "is_refusal": True,
            "has_markers": False,
            "invalid_markers": [],
            "cited_articles": [],
            "cited_sources": [],
            "expected_law": None,
            "expected_article": None,
        },
    ]
    metrics = compute_answer_metrics(answers)

    assert metrics["n"] == 3
    assert metrics["refusal_correctness"] == 1.0  # refusal where needed, answers elsewhere
    assert metrics["citation_validity"] == 0.5  # one of two marked answers valid
    assert metrics["cited_article_match"] == 0.5


@pytest.mark.parametrize("uncited_answerable", [True, False])
def test_uncited_nonrefusals_fail_citation_contract_even_outside_corpus(uncited_answerable):
    answers = [
        {
            "answerable": True,
            "is_refusal": False,
            "has_markers": True,
            "invalid_markers": [],
            "cited_articles": ["MADDE 6"],
            "cited_sources": [{"mevzuat_no": "6563", "article_label": "MADDE 6"}],
            "expected_law": "6563",
            "expected_article": "MADDE 6",
        },
        {
            "answerable": uncited_answerable,
            "is_refusal": False,
            "has_markers": False,
            "invalid_markers": [],
            "cited_articles": [],
            "cited_sources": [],
            "expected_law": "6563" if uncited_answerable else None,
            "expected_article": "MADDE 6" if uncited_answerable else None,
        },
    ]

    metrics = compute_answer_metrics(answers)

    assert metrics["citation_validity"] == 0.5
    assert metrics["n_citation_required"] == 2
    assert metrics["n_citation_valid"] == 1
    assert metrics["n_missing_markers"] == 1


def test_cited_article_match_rejects_the_same_label_from_a_different_statute():
    answers = [
        {
            "answerable": True,
            "is_refusal": False,
            "has_markers": True,
            "invalid_markers": [],
            "cited_articles": ["MADDE 6"],
            "cited_sources": [{"mevzuat_no": "6563", "article_label": "MADDE 6"}],
            "expected_law": "6698",
            "expected_article": "MADDE 6",
        }
    ]

    metrics = compute_answer_metrics(answers)

    assert metrics["citation_validity"] == 1.0
    assert metrics["cited_article_match"] == 0.0


def test_answer_runner_preserves_source_identity_and_uses_fresh_language_scoped_sessions():
    source = SimpleNamespace(
        marker=1,
        chunk_id="6563:madde-6:1",
        mevzuat_no="6563",
        article_label="MADDE 6",
        law_title="E-commerce statute",
        quote="Example provision",
        url="https://www.mevzuat.gov.tr/",
    )

    class EvaluationService:
        def __init__(self):
            self.sessions = []
            self.calls = []
            self.reset_calls = 0

        def new_session(self):
            session = EvaluationService()
            self.sessions.append(session)
            return session

        def reset(self):
            self.reset_calls += 1

        def ask(self, question, *, language=None):
            self.calls.append((question, language))
            return ChatAnswer(text="Answer [1]", sources=[source], has_markers=True)

    questions = [
        GoldenQuestion("tr1", "Soru?", "tr", "6563", "MADDE 6", True),
        GoldenQuestion("en1", "Question?", "en", "6563", "MADDE 6", True),
    ]
    service = EvaluationService()

    metrics, results = run_answer_eval(service, questions)

    assert results[0]["expected_law"] == "6563"
    assert results[0]["cited_sources"][0] == vars(source)
    assert results[0]["manual_review"] == {
        "reviewer": None,
        "language_correct": None,
        "faithful": None,
        "notes": "",
    }
    assert results[0]["verification_status"] == ""
    assert results[0]["validation_errors"] == []
    assert service.calls == []
    assert service.reset_calls == 0
    assert [session.calls for session in service.sessions] == [
        [("Soru?", "tr")],
        [("Question?", "en")],
    ]
    assert metrics["cited_article_match"] == 1.0


@pytest.mark.parametrize(
    ("language", "text", "expected_match"),
    [("tr", REFUSAL_EN, 0.0), ("tr", REFUSAL_TR, 1.0), ("en", REFUSAL_TR, 0.0)],
)
def test_canonical_refusal_language_is_checked_without_claiming_answer_quality(
    language, text, expected_match
):
    result = {
        "answerable": False,
        "is_refusal": True,
        "has_markers": False,
        "invalid_markers": [],
        "language": language,
        "text": text,
        "verification_status": "accepted",
    }

    metrics = compute_answer_metrics([result])

    assert metrics["canonical_refusal_language_match"] == expected_match
    assert metrics["n_canonical_refusals"] == 1
    assert metrics["manual_language_correctness"] is None
    assert metrics["manual_faithfulness"] is None
    assert metrics["n_language_reviewed"] == 0
    assert metrics["n_faithfulness_reviewed"] == 0


def test_quality_metrics_use_only_attributed_manual_review_labels():
    reviews = [
        {"reviewer": "Reviewer", "language_correct": True, "faithful": False},
        {"reviewer": "Reviewer", "language_correct": False, "faithful": True},
        {"reviewer": None, "language_correct": True, "faithful": True},
    ]
    answers = [
        {
            "answerable": True,
            "is_refusal": False,
            "has_markers": False,
            "invalid_markers": [],
            "expected_law": "6563",
            "expected_article": "MADDE 6",
            "verification_status": "accepted",
            "manual_review": review,
        }
        for review in reviews
    ]

    metrics = compute_answer_metrics(answers)

    assert metrics["manual_language_correctness"] == 0.5
    assert metrics["manual_faithfulness"] == 0.5
    assert metrics["n_language_reviewed"] == 2
    assert metrics["n_faithfulness_reviewed"] == 2


def test_run_metadata_fingerprints_exact_content_independently_of_directory(tmp_path):
    questions = [
        GoldenQuestion("tr1", "Soru?", "tr", "6563", "MADDE 6", True),
        GoldenQuestion("en1", "Question?", "en", None, None, False),
    ]
    golden = tmp_path / "golden.json"
    golden.write_bytes(b"abc")
    for name in ("first", "second"):
        chunks = tmp_path / name / "chunks"
        chunks.mkdir(parents=True)
        (chunks / "6563.jsonl").write_bytes(b"abc")
        (chunks / "notes.jsonl").write_text("not part of the corpus", encoding="utf-8")

    first = build_run_metadata(tmp_path / "first", questions, golden)
    second = build_run_metadata(tmp_path / "second", questions, golden)

    assert first["provenance"]["corpus"] == second["provenance"]["corpus"]
    assert first["provenance"]["corpus"]["files"] == [
        {
            "path": "chunks/6563.jsonl",
            "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            "size_bytes": 3,
        }
    ]
    assert first["golden_set"]["sha256"] == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    assert first["golden_set"]["by_language"] == {
        "en": {"total": 1, "answerable": 0, "unanswerable": 1},
        "tr": {"total": 1, "answerable": 1, "unanswerable": 0},
    }

    (tmp_path / "second" / "chunks" / "6563.jsonl").write_bytes(b"abd")
    changed = build_run_metadata(tmp_path / "second", questions, golden)
    limited = build_run_metadata(tmp_path / "first", questions[:1], golden)
    golden.write_bytes(b"abd")
    changed_golden = build_run_metadata(tmp_path / "first", questions, golden)

    assert changed["provenance"]["corpus"]["sha256"] != first["provenance"]["corpus"]["sha256"]
    assert (
        limited["golden_set"]["evaluated_questions_sha256"]
        != (first["golden_set"]["evaluated_questions_sha256"])
    )
    assert changed_golden["golden_set"]["sha256"] != first["golden_set"]["sha256"]


@pytest.mark.parametrize(
    "metadata",
    [
        None,
        {"embedding_model": "old-embed", "embedding_dimension": 1024},
        {"embedding_model": "requested-embed"},
    ],
)
def test_evaluation_rejects_incompatible_or_unverified_index_before_retrieval(
    monkeypatch, tmp_path, metadata
):
    calls = []
    client = SimpleNamespace(
        model_name=lambda: "fake-chat", embed_model_name=lambda: "requested-embed"
    )
    collection = SimpleNamespace(metadata=metadata)
    output = tmp_path / "report.json"

    def evaluate(retriever, questions):
        calls.append("retrieval")
        return {}

    monkeypatch.setattr("mevzuat_rag.eval.run_eval.OllamaClient", lambda: client)
    monkeypatch.setattr("mevzuat_rag.eval.run_eval.get_collection", lambda path: collection)
    monkeypatch.setattr("mevzuat_rag.eval.run_eval.run_retrieval_eval", evaluate)

    with pytest.raises(ValueError, match="--rebuild"):
        eval_main(["--data-dir", str(tmp_path), "--retrieval-only", "--output", str(output)])

    assert calls == []
    assert collection.metadata == metadata
    assert not output.exists()


def test_lexical_rescue_rerank_pulls_exact_wording_up():
    query = "esnaf ve tacirlere onay alinmaksizin ileti"
    paraphrase_chunk = make_chunk(
        chunk_id="5809:madde-55:1", text="Abone kimlik ve iletişim bilgileri korunur."
    )
    exact_chunk = make_chunk(
        chunk_id="6563:madde-6:1",
        text=(
            "Ticari elektronik iletiler, alıcılara ancak önceden onayları alınmak kaydıyla "
            "gönderilebilir. Esnaf ve tacirlere önceden onay alınmaksızın ileti gönderilebilir."
        ),
    )
    candidates = [paraphrase_chunk, exact_chunk]

    reranked = lexical_rescue_rerank(query, candidates, top_k=2)

    assert reranked[0].id == "6563:madde-6:1"

"""Tests for the golden set and evaluation metrics."""

from helpers import make_chunk
from mevzuat_rag.eval.golden import load_golden_set
from mevzuat_rag.eval.metrics import (
    compute_answer_metrics,
    compute_retrieval_metrics,
    first_article_rank,
    lexical_rescue_rerank,
)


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
            "expected_article": "MADDE 6",
        },
        {
            "answerable": True,
            "is_refusal": False,
            "has_markers": True,
            "invalid_markers": [7],
            "cited_articles": [],
            "expected_article": "MADDE 6",
        },
        {
            "answerable": False,
            "is_refusal": True,
            "has_markers": False,
            "invalid_markers": [],
            "cited_articles": [],
            "expected_article": None,
        },
    ]
    metrics = compute_answer_metrics(answers)

    assert metrics["n"] == 3
    assert metrics["refusal_correctness"] == 1.0  # refusal where needed, answers elsewhere
    assert metrics["citation_validity"] == 0.5  # one of two marked answers valid
    assert metrics["cited_article_match"] == 0.5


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

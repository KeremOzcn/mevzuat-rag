"""Evaluation metrics, kept as pure functions for unit testing.

Retrieval is scored at the article level: a question about MADDE 6 of the
e-commerce law is a hit if any retrieved chunk belongs to that law and
carries that article label — any part of the article counts, because the
citation contract and the UI surface article identity, not chunk offsets.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence

from ..chat.generator import REFUSAL_EN, REFUSAL_TR

K_VALUES = (1, 3, 5)
MRR_K = 10


def article_matches(chunk, expected_law: str | None, expected_article: str | None) -> bool:
    return (
        expected_law is not None
        and expected_article is not None
        and getattr(chunk, "mevzuat_no", None) == expected_law
        and getattr(chunk, "article_label", None) == expected_article
    )


def first_article_rank(
    chunks: Sequence, expected_law: str | None, expected_article: str | None
) -> int | None:
    """1-based rank of the first chunk matching the expected article, or None."""
    for rank, chunk in enumerate(chunks, start=1):
        if article_matches(chunk, expected_law, expected_article):
            return rank
    return None


def compute_retrieval_metrics(
    retrieved_per_question: dict[str, list], expected: dict[str, tuple[str, str]]
) -> dict:
    """hit@k and MRR@10 over article-level matches, answerable questions only."""
    hits = {f"hit@{k}": 0 for k in K_VALUES}
    reciprocal_ranks: list[float] = []
    n = 0
    for question_id, chunks in retrieved_per_question.items():
        if question_id not in expected:
            continue
        n += 1
        law, article = expected[question_id]
        rank = first_article_rank(chunks, law, article)
        for k in K_VALUES:
            if rank is not None and rank <= k:
                hits[f"hit@{k}"] += 1
        if rank is not None and rank <= MRR_K:
            reciprocal_ranks.append(1.0 / rank)
        else:
            reciprocal_ranks.append(0.0)
    return {
        "n": n,
        **{name: round(count / n, 4) if n else 0.0 for name, count in hits.items()},
        f"mrr@{MRR_K}": round(sum(reciprocal_ranks) / n, 4) if n else 0.0,
    }


def compute_answer_metrics(answers: list[dict]) -> dict:
    """Answer-side checks over per-question result dicts.

    Every non-refusal must carry resolving citations, including a generated
    answer to an out-of-corpus question. Refusals have no citation requirement.
    Statute/article matching is mechanical evidence, not faithfulness. General
    language quality and faithfulness are scored only from attributed manual
    review labels; same-model verification is never treated as ground truth.
    """
    total = len(answers)
    refusals_expected = [a for a in answers if not a["answerable"]]
    answers_given = [a for a in answers if a["answerable"]]
    refusal_correct = sum(1 for a in refusals_expected if a["is_refusal"]) + sum(
        1 for a in answers_given if not a["is_refusal"]
    )
    citation_required = [a for a in answers if not a["is_refusal"]]
    with_markers = [a for a in citation_required if a["has_markers"]]
    citations_valid = sum(
        1 for a in with_markers if not a["invalid_markers"] and a.get("cited_sources")
    )
    article_match = sum(
        1
        for a in answers_given
        if a.get("expected_law")
        and a.get("expected_article")
        and any(
            source.get("mevzuat_no") == a["expected_law"]
            and source.get("article_label") == a["expected_article"]
            for source in a.get("cited_sources", [])
        )
    )
    refusal_by_language = {"en": REFUSAL_EN, "tr": REFUSAL_TR}
    canonical_refusals = [
        answer
        for answer in answers
        if answer["is_refusal"]
        and answer.get("text", "").strip() in refusal_by_language.values()
        and answer.get("language") in refusal_by_language
    ]
    canonical_language_matches = sum(
        answer["text"].strip() == refusal_by_language[answer["language"]]
        for answer in canonical_refusals
    )
    reviews = [answer.get("manual_review") or {} for answer in answers]
    attributed_reviews = [
        review
        for review in reviews
        if isinstance(review.get("reviewer"), str) and review["reviewer"].strip()
    ]
    language_labels = [
        review["language_correct"]
        for review in attributed_reviews
        if isinstance(review.get("language_correct"), bool)
    ]
    faithfulness_labels = [
        review["faithful"]
        for review in attributed_reviews
        if isinstance(review.get("faithful"), bool)
    ]

    def rate(count: int, denom: int) -> float:
        return round(count / denom, 4) if denom else 0.0

    return {
        "n": total,
        "n_answerable": len(answers_given),
        "n_unanswerable": len(refusals_expected),
        "refusal_correctness": rate(refusal_correct, total),
        "citation_validity": rate(citations_valid, len(citation_required)),
        "cited_article_match": rate(article_match, len(answers_given)),
        "n_citation_required": len(citation_required),
        "n_citation_valid": citations_valid,
        "n_missing_markers": len(citation_required) - len(with_markers),
        "n_with_markers": len(with_markers),
        "canonical_refusal_language_match": (
            rate(canonical_language_matches, len(canonical_refusals))
            if canonical_refusals
            else None
        ),
        "n_canonical_refusals": len(canonical_refusals),
        "manual_language_correctness": (
            rate(sum(language_labels), len(language_labels)) if language_labels else None
        ),
        "manual_faithfulness": (
            rate(sum(faithfulness_labels), len(faithfulness_labels))
            if faithfulness_labels
            else None
        ),
        "n_language_reviewed": len(language_labels),
        "n_faithfulness_reviewed": len(faithfulness_labels),
    }


def _normalize_tokens(text: str) -> set[str]:
    """Lowercased, de-diacritized, lightly stemmed tokens for lexical overlap."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    tokens = {token for token in stripped.split() if len(token) >= 4}
    return {token[:6] for token in tokens}


def lexical_rescue_rerank(query: str, chunks: Sequence, top_k: int) -> list:
    """Rerank a dense candidate list by query–chunk token overlap.

    The dense retriever sometimes ranks a paraphrase-matched article below
    chunks that merely share legal boilerplate; a light lexical overlap
    score over the top candidates pulls exact-wording articles back up.
    Experimental (evaluated in Week 3), not the default retriever.
    """
    query_tokens = _normalize_tokens(query)
    scored = []
    for index, chunk in enumerate(chunks):
        chunk_tokens = _normalize_tokens(chunk.text[:800])
        overlap = len(query_tokens & chunk_tokens) / max(1, len(query_tokens))
        scored.append((-overlap, index, chunk))
    scored.sort(key=lambda item: (item[0], item[1]))
    return [chunk for _, _, chunk in scored[:top_k]]

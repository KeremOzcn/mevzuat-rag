"""Publication gates must reject unsupported or uncheckable model verdicts."""

import json

from helpers import FakeChatClient, make_chunk
from mevzuat_rag.chat.verification import verify_answer


def verdict(**changes):
    result = {
        "supported": True,
        "answers_question": True,
        "language_correct": True,
        "citations_correct": True,
        "evidence": [{"marker": 1, "quote": "örnek hüküm metni."}],
    }
    result.update(changes)
    return json.dumps(result, ensure_ascii=False)


def test_verification_accepts_only_checkable_supporting_passages():
    result = verify_answer(
        FakeChatClient([verdict()]),
        "What applies?",
        "A supported answer [1].",
        [make_chunk()],
        "en",
    )
    assert result.accepted
    assert result.evidence == {1: "örnek hüküm metni."}


def test_verification_rejects_a_real_quote_that_does_not_answer_the_question():
    result = verify_answer(
        FakeChatClient([verdict(answers_question=False)]),
        "What is the VAT rate?",
        "Digital services tax applies [1].",
        [make_chunk()],
        "en",
    )
    assert not result.accepted
    assert "answers_question" in result.errors


def test_verification_rejects_wrong_language_or_citation_identity():
    for field in ["language_correct", "citations_correct", "supported"]:
        result = verify_answer(
            FakeChatClient([verdict(**{field: False})]),
            "What applies?",
            "A draft [1].",
            [make_chunk()],
            "en",
        )
        assert not result.accepted
        assert field in result.errors


def test_verification_rejects_fabricated_quotes_and_missing_source_evidence():
    for evidence in [[], [{"marker": 1, "quote": "A passage that is not in the source."}]]:
        result = verify_answer(
            FakeChatClient([verdict(evidence=evidence)]),
            "What applies?",
            "A draft [1].",
            [make_chunk()],
            "en",
        )
        assert not result.accepted


def test_verification_rejects_malformed_or_truthy_string_verdicts():
    for reply in ["yes", "[]", "null", verdict(supported="true")]:
        result = verify_answer(
            FakeChatClient([reply]), "What applies?", "A draft [1].", [make_chunk()], "en"
        )
        assert not result.accepted


def test_named_tax_scope_is_checked_even_when_the_model_approves_a_different_tax():
    quote = "Dijital hizmet vergisi oranı %7,5’tir."
    chunk = make_chunk(
        chunk_id="7194:madde-5:1", text=quote, law_title="Dijital Hizmet Vergisi Kanunu"
    )
    for question in ["What is the VAT rate?", "KDV oranı nedir?", "Katma değer vergisi kaçtır?"]:
        result = verify_answer(
            FakeChatClient([verdict(evidence=[{"marker": 1, "quote": quote}])]),
            question,
            "Digital services tax is 7.5% [1].",
            [chunk],
            "en",
        )
        assert not result.accepted
        assert "unmatched_question_topic" in result.errors


def test_named_tax_scope_accepts_a_matching_verbatim_source():
    quote = "Katma değer vergisi hakkında örnek hüküm."
    chunk = make_chunk(
        chunk_id="3065:madde-1:1", text=quote, law_title="Katma Değer Vergisi Kanunu"
    )
    result = verify_answer(
        FakeChatClient([verdict(evidence=[{"marker": 1, "quote": quote}])]),
        "What does the VAT provision say?",
        "A VAT provision [1].",
        [chunk],
        "en",
    )
    assert result.accepted


def test_layout_whitespace_in_pdf_does_not_hide_a_real_supporting_passage():
    literal = "Onay, elektronik i letişim araçlarıyla alınabilir."
    quote = "Onay, elektronik iletişim araçlarıyla alınabilir."
    result = verify_answer(
        FakeChatClient([verdict(evidence=[{"marker": 1, "quote": quote}])]),
        "Onay nasıl alınabilir?",
        "Elektronik iletişimle alınabilir [1].",
        [make_chunk(text=literal)],
        "tr",
    )
    assert result.accepted
    assert result.evidence[1] == literal

"""Tests for the conversation service flow (rewrite, history, validation)."""

import json

from helpers import FakeChatClient, FakeRetriever, make_chunk
from mevzuat_rag.chat.generator import REFUSAL_TR
from mevzuat_rag.chat.service import MAX_HISTORY_TURNS, MevzuatChatService

ANSWER_WITH_MARKERS = "Aracı hizmet sağlayıcı yükümlüdür [1]."


def supported_verdict(marker: int = 1) -> str:
    return json.dumps(
        {
            "supported": True,
            "answers_question": True,
            "language_correct": True,
            "citations_correct": True,
            "evidence": [{"marker": marker, "quote": "örnek hüküm metni."}],
        },
        ensure_ascii=False,
    )


def test_first_ask_skips_rewrite_and_retrieves_question_directly():
    retriever = FakeRetriever([make_chunk()])
    client = FakeChatClient([ANSWER_WITH_MARKERS, supported_verdict()])
    service = MevzuatChatService(client, retriever)

    answer = service.ask("Kimlik doğrulama zorunlu mu?")

    assert answer.text == ANSWER_WITH_MARKERS
    assert answer.standalone_query == "Kimlik doğrulama zorunlu mu?"
    assert retriever.queries == ["Kimlik doğrulama zorunlu mu?"]
    assert answer.sources[0].chunk_id == "6563:madde-5:1"
    assert answer.sources[0].quote == "örnek hüküm metni."
    assert answer.verification_status == "accepted"
    assert len(client.calls) == 2  # generation, then the publication review
    assert not answer.is_refusal


def test_followup_triggers_rewrite_and_retrieves_standalone_query():
    retriever = FakeRetriever([make_chunk()])
    rewritten = "6563 sayılı Kanunda kimlik doğrulama yükümlülüğünün cezası nedir?"
    client = FakeChatClient(
        [
            ANSWER_WITH_MARKERS,  # first ask: generation
            supported_verdict(),
            rewritten,  # rewrite of the follow-up
            ANSWER_WITH_MARKERS,  # second ask: generation
            supported_verdict(),
        ]
    )
    service = MevzuatChatService(client, retriever)

    service.ask("Kimlik doğrulama zorunlu mu?")
    answer = service.ask("Ceza nedir?")

    assert answer.standalone_query == rewritten
    # union retrieval: standalone query first, then the raw follow-up
    assert retriever.queries[-2] == answer.standalone_query
    assert retriever.queries[-1] == "Ceza nedir?"
    assert answer.text == ANSWER_WITH_MARKERS
    assert "Kimlik doğrulama zorunlu mu?" in client.calls[2][1]
    assert ANSWER_WITH_MARKERS in client.calls[2][1]
    assert len(client.calls) == 5


def test_followup_unions_raw_question_retrieval():
    chunk_from_rewrite = make_chunk(chunk_id="6563:madde-6:1")
    chunk_from_raw = make_chunk(chunk_id="6563:madde-5:1")
    raw_question = "Esnaf ve tacirler için durum farklı mı?"
    retriever = FakeRetriever(
        [chunk_from_rewrite],
        per_query={raw_question: [chunk_from_rewrite, chunk_from_raw]},
    )
    client = FakeChatClient(
        [
            ANSWER_WITH_MARKERS,
            supported_verdict(),
            "ticari elektronik ileti onay istisnalar",  # rewrite
            "Tacir ve esnaf için istisna uygulanır [2].",
            supported_verdict(marker=2),
        ]
    )
    service = MevzuatChatService(client, retriever)

    service.ask("Ticari elektronik ileti koşulları?")
    answer = service.ask(raw_question)

    # standalone-query chunks first, raw-question chunks unioned in
    assert answer.retrieved_count == 2
    assert retriever.queries[-2] == "ticari elektronik ileti onay istisnalar"
    assert retriever.queries[-1] == raw_question
    assert answer.sources[0].chunk_id == chunk_from_raw.id
    generation_prompt = client.calls[3][1]
    assert generation_prompt.index("— MADDE 6") < generation_prompt.index("— MADDE 5")
    assert not answer.is_refusal


def test_followup_generation_uses_resolved_question_and_original_question_language():
    rewritten = "6563 sayılı Kanunda kimlik doğrulama yükümlülüğünün cezası nedir?"
    client = FakeChatClient(
        [
            "Identity verification is required [1].",
            supported_verdict(),
            rewritten,
            "A penalty applies [1].",
            supported_verdict(),
        ]
    )
    service = MevzuatChatService(client, FakeRetriever([make_chunk()]))

    service.ask("Who must verify identity?")
    answer = service.ask("What about its penalties?")

    generation_prompt = client.calls[3][1]
    assert f"Resolved reference query: {rewritten}\n" in generation_prompt
    assert "Question: What about its penalties?\n" in generation_prompt
    assert "Answer language: English." in generation_prompt
    assert answer.language == "en"
    assert answer.standalone_query == rewritten
    assert answer.text == "A penalty applies [1]."


def test_history_is_trimmed_to_limit():
    turn_count = MAX_HISTORY_TURNS + 3
    replies = [ANSWER_WITH_MARKERS, supported_verdict()]
    for index in range(1, turn_count):
        replies.extend([f"standalone query {index}", ANSWER_WITH_MARKERS, supported_verdict()])
    client = FakeChatClient(replies)
    service = MevzuatChatService(client, FakeRetriever([make_chunk()]))

    for index in range(turn_count):
        assert not service.ask(f"Question-{index}?").is_refusal

    assert len(service._history) == MAX_HISTORY_TURNS
    last_rewrite_prompt = client.calls[-3][1]
    assert "User: Question-0?" not in last_rewrite_prompt
    assert "User: Question-1?" not in last_rewrite_prompt
    for index in range(2, turn_count - 1):
        assert f"User: Question-{index}?" in last_rewrite_prompt


def test_reset_clears_history():
    client = FakeChatClient(
        [
            ANSWER_WITH_MARKERS,
            supported_verdict(),
            ANSWER_WITH_MARKERS,
            supported_verdict(),
        ]
    )
    service = MevzuatChatService(client, FakeRetriever([make_chunk()]))

    assert not service.ask("Birinci soru nedir?").is_refusal
    service.reset()
    assert not service.ask("İkinci soru nedir?").is_refusal

    # after reset, the second ask must not have triggered a rewrite call
    assert len(client.calls) == 4
    assert "Question: İkinci soru nedir?" in client.calls[2][1]
    assert "Conversation so far:" not in client.calls[2][1]


def test_refusal_is_detected_mechanically():
    client = FakeChatClient([REFUSAL_TR, REFUSAL_TR])
    service = MevzuatChatService(client, FakeRetriever([make_chunk()]))

    answer = service.ask("Bu konuda bir şey var mı?")

    assert answer.is_refusal
    assert answer.sources == []
    assert answer.refusal_reason == "model_refusal"
    assert len(client.calls) == 2

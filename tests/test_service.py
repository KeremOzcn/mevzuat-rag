"""Tests for the conversation service flow (rewrite, history, validation)."""

from helpers import FakeChatClient, FakeRetriever, make_chunk
from mevzuat_rag.chat.generator import REFUSAL_TR
from mevzuat_rag.chat.service import MAX_HISTORY_TURNS, MevzuatChatService

ANSWER_WITH_MARKERS = "Aracı hizmet sağlayıcı yükümlüdür [1]."


def test_first_ask_skips_rewrite_and_retrieves_question_directly():
    retriever = FakeRetriever([make_chunk()])
    service = MevzuatChatService(FakeChatClient([ANSWER_WITH_MARKERS]), retriever)

    answer = service.ask("Kimlik doğrulama zorunlu mu?")

    assert answer.text == ANSWER_WITH_MARKERS
    assert answer.standalone_query == "Kimlik doğrulama zorunlu mu?"
    assert retriever.queries == ["Kimlik doğrulama zorunlu mu?"]
    assert answer.sources[0].chunk_id == "6563:madde-5:1"
    assert not answer.is_refusal


def test_followup_triggers_rewrite_and_retrieves_standalone_query():
    retriever = FakeRetriever([make_chunk()])
    client = FakeChatClient(
        [
            ANSWER_WITH_MARKERS,  # first ask: generation
            "6563 sayılı kanunun kimlik doğrulama maddesi",  # rewrite of the follow-up
            ANSWER_WITH_MARKERS,  # second ask: generation
        ]
    )
    service = MevzuatChatService(client, retriever)

    service.ask("Kimlik doğrulama zorunlu mu?")
    answer = service.ask("Ceza nedir?")

    assert answer.standalone_query == "6563 sayılı kanunun kimlik doğrulama maddesi"
    # union retrieval: standalone query first, then the raw follow-up
    assert retriever.queries[-2] == answer.standalone_query
    assert retriever.queries[-1] == "Ceza nedir?"
    assert answer.text == ANSWER_WITH_MARKERS
    assert len(client.calls) == 3


def test_followup_unions_raw_question_retrieval():
    chunk_from_rewrite = make_chunk(chunk_id="6563:madde-6:1")
    chunk_from_raw = make_chunk(chunk_id="6563:madde-5:1")
    raw_question = "Esnaf ve tacirler için durum farklı mı?"
    retriever = FakeRetriever(
        [chunk_from_rewrite],
        per_query={raw_question: [chunk_from_raw]},
    )
    client = FakeChatClient(
        [
            ANSWER_WITH_MARKERS,
            "ticari elektronik ileti onay istisnalar",  # rewrite
            ANSWER_WITH_MARKERS,
        ]
    )
    service = MevzuatChatService(client, retriever)

    service.ask("Ticari elektronik ileti koşulları?")
    answer = service.ask(raw_question)

    # standalone-query chunks first, raw-question chunks unioned in
    assert answer.retrieved_count == 2
    assert retriever.queries[-2] == "ticari elektronik ileti onay istisnalar"
    assert retriever.queries[-1] == raw_question


def test_history_is_trimmed_to_limit():
    client = FakeChatClient([ANSWER_WITH_MARKERS] * (MAX_HISTORY_TURNS + 3))
    service = MevzuatChatService(client, FakeRetriever([make_chunk()]))

    for _ in range(MAX_HISTORY_TURNS + 2):
        service.ask(f"soru {len(service._history)}")

    assert len(service._history) == MAX_HISTORY_TURNS


def test_reset_clears_history():
    client = FakeChatClient([ANSWER_WITH_MARKERS, ANSWER_WITH_MARKERS])
    service = MevzuatChatService(client, FakeRetriever([make_chunk()]))

    service.ask("bir")
    service.reset()
    service.ask("iki")

    # after reset, the second ask must not have triggered a rewrite call
    assert len(client.calls) == 2


def test_refusal_is_detected_mechanically():
    service = MevzuatChatService(FakeChatClient([REFUSAL_TR]), FakeRetriever([make_chunk()]))

    answer = service.ask("Bu konuda bir şey var mı?")

    assert answer.is_refusal
    assert answer.sources == []

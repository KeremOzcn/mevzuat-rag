"""Rejected drafts must never reach a reader or another conversation."""

import json

from helpers import FakeChatClient, FakeRetriever, make_chunk
from mevzuat_rag.chat.generator import REFUSAL_EN, REFUSAL_TR
from mevzuat_rag.chat.service import MevzuatChatService


def supported_verdict(**changes):
    result = {
        "supported": True,
        "answers_question": True,
        "language_correct": True,
        "citations_correct": True,
        "evidence": [{"marker": 1, "quote": "örnek hüküm metni."}],
    }
    result.update(changes)
    return json.dumps(result, ensure_ascii=False)


def test_unresolved_citation_failures_never_publish_the_draft():
    for draft in ["Uncited claim.", "Wrong source [99].", "Malformed source [1, 12.1]."]:
        client = FakeChatClient([draft, draft])
        service = MevzuatChatService(client, FakeRetriever([make_chunk()]))
        answer = service.ask("What does the statute say?")
        assert answer.text == REFUSAL_EN
        assert answer.is_refusal
        assert answer.sources == []
        assert answer.verification_status == "rejected"
        assert answer.refusal_reason == "citation_contract"
        assert len(client.calls) == 2
        assert draft not in service._history[0].answer_text


def test_semantically_unsupported_draft_is_repaired_once_then_withheld():
    failed = supported_verdict(answers_question=False)
    client = FakeChatClient(["Wrong topic [1].", failed, "Wrong topic again [1].", failed])
    answer = MevzuatChatService(client, FakeRetriever([make_chunk()])).ask(
        "What is the VAT rate?", language="en"
    )
    assert answer.text == REFUSAL_EN
    assert answer.refusal_reason == "grounding"
    assert len(client.calls) == 4


def test_valid_repair_uses_a_verified_source_passage():
    client = FakeChatClient(["Uncited draft.", "A supported answer [1].", supported_verdict()])
    answer = MevzuatChatService(client, FakeRetriever([make_chunk()])).ask(
        "What applies?", language="en"
    )
    assert not answer.is_refusal
    assert answer.verification_status == "accepted"
    assert answer.sources[0].quote == "örnek hüküm metni."
    assert answer.sources[0].mevzuat_no == "6563"


def test_empty_retrieval_refuses_without_calling_the_model():
    client = FakeChatClient([])
    answer = MevzuatChatService(client, FakeRetriever([])).ask("What applies?", language="en")
    assert answer.text == REFUSAL_EN
    assert answer.refusal_reason == "no_context"
    assert client.calls == []


def test_model_refusal_is_normalized_to_the_requested_language():
    client = FakeChatClient([REFUSAL_TR])
    answer = MevzuatChatService(client, FakeRetriever([make_chunk()])).ask(
        "What applies?", language="en"
    )
    assert answer.text == REFUSAL_EN
    assert answer.language == "en"


def test_session_factory_does_not_reuse_or_mutate_another_sessions_history():
    root = MevzuatChatService(FakeChatClient([]), FakeRetriever([]))
    history = [("First session", "First answer")]
    first = root.new_session(history=history)
    second = root.new_session()
    first.reset()
    assert history == [("First session", "First answer")]
    assert second._history == []
    assert root._history == []


def test_rewrite_cannot_replace_original_followup_intent_in_generation_or_review():
    rewrite = "The general rule for sending commercial messages"
    client = FakeChatClient([rewrite, "A supported answer [1].", supported_verdict()])
    service = MevzuatChatService(client, FakeRetriever([make_chunk()])).new_session(
        history=[("What is the consent rule?", "Consent applies [1].")]
    )
    service.ask("What about the exceptions?", language="en")
    for _, prompt in client.calls[1:]:
        assert "What about the exceptions?" in prompt
        assert rewrite in prompt


def test_a_premature_refusal_gets_one_bounded_source_recheck():
    client = FakeChatClient([REFUSAL_EN, "A supported answer [1].", supported_verdict()])
    answer = MevzuatChatService(client, FakeRetriever([make_chunk()])).ask(
        "What applies?", language="en"
    )
    assert not answer.is_refusal
    assert answer.verification_status == "accepted"
    assert len(client.calls) == 3

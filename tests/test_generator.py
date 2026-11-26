"""Tests for prompt construction under the citation contract."""

from helpers import FakeChatClient, make_chunk
from mevzuat_rag.chat.generator import (
    REFUSAL_EN,
    REFUSAL_TR,
    SYSTEM_PROMPT,
    build_user_prompt,
    generate_answer,
)


def test_user_prompt_numbers_chunks_and_carries_metadata():
    retrieved = [make_chunk(), make_chunk(chunk_id="6563:madde-6:1", article_label="MADDE 6")]

    prompt = build_user_prompt("Kimlik doğrulama zorunlu mu?", retrieved)

    assert "[1] 6563 sayılı Elektronik Ticaretin Düzenlenmesi Hakkında Kanun — MADDE 5" in prompt
    assert "[2] 6563 sayılı Elektronik Ticaretin Düzenlenmesi Hakkında Kanun — MADDE 6" in prompt
    assert "Question: Kimlik doğrulama zorunlu mu?" in prompt


def test_preamble_chunk_rendered_with_preamble_label():
    chunk = make_chunk(chunk_id="6563:preamble:1", article_label=None)
    prompt = build_user_prompt("soru", [chunk])
    assert "— Preamble" in prompt


def test_generate_answer_uses_system_prompt_and_context():
    client = FakeChatClient(["Yükümlüdür [1]."])

    answer = generate_answer(client, "Kimlik doğrulama?", [make_chunk()])

    assert answer == "Yükümlüdür [1]."
    system, user = client.calls[0]
    assert system == SYSTEM_PROMPT
    assert "Question: Kimlik doğrulama?" in user


def test_refusal_strings_are_canonical():
    assert "does not contain enough information" in REFUSAL_EN
    assert "yeterli bilgi içermiyor" in REFUSAL_TR
    assert REFUSAL_EN in SYSTEM_PROMPT and REFUSAL_TR in SYSTEM_PROMPT


def test_generation_pins_output_language_separately_from_source_language():
    client = FakeChatClient(["Consent is required [1]."])
    generate_answer(client, "What applies?", [make_chunk()], language="en")
    assert "Answer language: English" in client.calls[0][1]
    assert "Statute number: 6563" in client.calls[0][1]


def test_question_language_detection_handles_both_ui_languages():
    from mevzuat_rag.chat.generator import detect_language

    assert detect_language("What are the exceptions?") == "en"
    assert detect_language("Peki istisnalar nelerdir?") == "tr"
    assert detect_language("Kimlik dogrulama zorunlu mu?") == "tr"
    assert detect_language("Under what conditions may messages be sent?") == "en"

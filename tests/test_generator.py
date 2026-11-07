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

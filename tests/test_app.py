"""Behavior checks at the Gradio callback boundary."""

from types import SimpleNamespace

import gradio as gr
import pytest
import requests

from mevzuat_rag.app import build_default_service, create_app, render_sources
from mevzuat_rag.chat.service import ChatAnswer


class SessionService:
    def __init__(self):
        self.sessions = []
        self.shared_questions = []
        self.reset_calls = 0

    def new_session(self, history=None):
        session = Session(history or [])
        self.sessions.append(session)
        return session

    def ask(self, question):
        self.shared_questions.append(question)
        return ChatAnswer(text="Shared answer")

    def reset(self):
        self.reset_calls += 1


class Session:
    def __init__(self, history):
        self.history = list(history)
        self.questions = []

    def ask(self, question):
        self.questions.append(question)
        return ChatAnswer(text=f"Answer to {question}")


def callbacks(service):
    app = create_app(service, "fake-model")
    return {function.name: function.fn for function in app.fns.values()}


@pytest.mark.parametrize(
    "content",
    [
        "Earlier answer",
        [{"type": "text", "text": "Earlier answer"}],
    ],
)
def test_chat_sessions_use_only_their_browser_transcript(content):
    service = SessionService()
    respond = callbacks(service)["respond"]
    first_history = [
        {"role": "user", "content": "First browser question"},
        {"role": "assistant", "content": content},
    ]

    _, first_messages, _ = respond("  Its exceptions?  ", first_history)
    _, second_messages, _ = respond("Second browser question", [])

    assert service.shared_questions == []
    assert service.sessions[0].history == [("First browser question", "Earlier answer")]
    assert service.sessions[0].questions == ["Its exceptions?"]
    assert service.sessions[1].history == []
    assert service.sessions[1].questions == ["Second browser question"]
    assert first_messages[-2:] == [
        {"role": "user", "content": "Its exceptions?"},
        {"role": "assistant", "content": "Answer to Its exceptions?"},
    ]
    assert len(second_messages) == 2
    assert len(first_history) == 2


def test_new_conversation_clears_only_browser_state():
    service = SessionService()

    messages, notice = callbacks(service)["reset"]()

    assert messages == []
    assert "Ask a question" in notice
    assert service.reset_calls == 0


def test_new_conversation_cancels_both_submission_routes():
    app = create_app(SessionService(), "fake-model")
    response_ids = {index for index, fn in app.fns.items() if fn.name == "respond"}
    cancelled = {index for item in app.config["dependencies"] for index in item["cancels"]}
    assert len(response_ids) == 2
    assert response_ids <= cancelled


def test_blank_submission_preserves_previous_sources_and_history():
    service = SessionService()
    history = [{"role": "assistant", "content": "Previous answer"}]

    question, messages, sources = callbacks(service)["respond"](" \n ", history)

    assert question == ""
    assert messages == history
    assert sources == gr.skip()
    assert service.sessions == []


def test_provider_failure_shows_a_useful_message_without_connection_details():
    class UnavailableService(SessionService):
        def new_session(self, history=None):
            return self

        def ask(self, question):
            raise requests.ConnectionError("http://private-host/?token=secret-value")

    respond = callbacks(UnavailableService())["respond"]

    with pytest.raises(gr.Error, match="Ollama") as error:
        respond("Question", [])

    assert "secret-value" not in str(error.value)
    assert "private-host" not in str(error.value)


@pytest.mark.parametrize("reason", ["citation_contract", "grounding"])
def test_source_panel_distinguishes_withheld_answers_from_missing_corpus_support(reason):
    answer = SimpleNamespace(is_refusal=True, refusal_reason=reason)

    panel = render_sources(answer)

    assert "Answer withheld" in panel
    assert "Source verification did not pass" in panel
    assert "corpus does not contain an answer" not in panel


@pytest.mark.parametrize("rebuild", [False, True])
def test_startup_synchronizes_an_existing_index_before_opening_it(monkeypatch, tmp_path, rebuild):
    chunks_dir = tmp_path / "chunks"
    chunks_dir.mkdir()
    (chunks_dir / "6563.jsonl").write_text("{}\n", encoding="utf-8")
    events = []
    client = SimpleNamespace(model_name=lambda: "fake-model")
    collection = SimpleNamespace(count=lambda: 9)

    def synchronize(chunks_path, index_path, embedder, *, rebuild=False):
        events.append(("sync", chunks_path, index_path, embedder, rebuild))

    def open_collection(index_path, *, rebuild=False):
        events.append(("open", index_path, rebuild))
        return collection

    monkeypatch.setattr("mevzuat_rag.app.OllamaClient", lambda: client)
    monkeypatch.setattr("mevzuat_rag.app.build_index", synchronize)
    monkeypatch.setattr("mevzuat_rag.app.get_collection", open_collection)

    _, model_name = build_default_service(tmp_path, rebuild=rebuild)

    assert model_name == "fake-model"
    assert events == [
        ("sync", chunks_dir, tmp_path / "index", client, rebuild),
        ("open", tmp_path / "index", False),
    ]

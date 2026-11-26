"""Provider-boundary failures should be clear and must not become model output."""

import pytest
import requests

from mevzuat_rag.chat.clients import CHAT_OPTIONS, OllamaClient


class Response:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_chat_calls_the_local_provider_with_bounded_generation(monkeypatch):
    calls = []

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return Response({"message": {"content": " An actual provider reply. "}})

    monkeypatch.setattr(requests, "post", post)
    assert (
        OllamaClient(base_url="http://provider/").chat("System", "Question")
        == "An actual provider reply."
    )
    assert calls[0][0] == "http://provider/api/chat"
    assert calls[0][1]["json"]["options"] == CHAT_OPTIONS
    assert CHAT_OPTIONS["num_predict"] > 0


@pytest.mark.parametrize("payload", [{}, {"message": {}}, {"message": {"content": None}}])
def test_chat_rejects_invalid_provider_schema_as_a_provider_error(monkeypatch, payload):
    monkeypatch.setattr(requests, "post", lambda *args, **kwargs: Response(payload))
    with pytest.raises(requests.RequestException):
        OllamaClient().chat("System", "Question")


@pytest.mark.parametrize(
    "payload",
    [{}, {"embeddings": []}, {"embeddings": [[]]}, {"embeddings": [[float("nan")]]}],
)
def test_embeddings_reject_invalid_shape_or_nonfinite_vectors(monkeypatch, payload):
    monkeypatch.setattr(requests, "post", lambda *args, **kwargs: Response(payload))
    with pytest.raises(requests.RequestException):
        OllamaClient().embed(["A provision"])


def test_embeddings_validate_cardinality_across_batches(monkeypatch):
    calls = []

    def post(url, **kwargs):
        calls.append(kwargs["json"]["input"])
        return Response({"embeddings": [[1.0, 0.0] for _ in kwargs["json"]["input"]]})

    monkeypatch.setattr(requests, "post", post)
    assert len(OllamaClient().embed(["A provision"] * 33)) == 33
    assert [len(batch) for batch in calls] == [32, 1]
    assert OllamaClient().embed([]) == []


def test_verifier_requests_provider_json_mode(monkeypatch):
    calls = []

    def post(url, **kwargs):
        calls.append(kwargs["json"])
        return Response({"message": {"content": '{"supported":false}'}})

    monkeypatch.setattr(requests, "post", post)
    assert OllamaClient().chat_json("Audit", "Draft") == '{"supported":false}'
    assert calls[0]["format"] == "json"

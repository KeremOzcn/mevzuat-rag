"""Prevent cross-model or cross-arm contamination of exact-prompt response caches."""

import json

import pytest

from mevzuat_rag.finetune.batch_compare import call_key, load_generation_cache
from mevzuat_rag.finetune.prepare import digest


def cache(tmp_path):
    (tmp_path / "model").mkdir()
    (tmp_path / "model/model.safetensors").write_bytes(b"base weights")
    frozen = tmp_path / "evaluation.json"
    frozen.write_text("frozen")
    path = tmp_path / "generation-1.jsonl"
    path.write_text(
        json.dumps(
            {
                "key": call_key("system", "user"),
                "system": "system",
                "user": "user",
                "response": "actual response",
                "elapsed_seconds": 1.2,
            }
        )
        + "\n"
    )
    origin = tmp_path / "completed-memory.json"
    origin.write_text("completed actual generation")
    provenance = {
        "trace_sha256": digest(path),
        "model_weight_sha256": digest(tmp_path / "model/model.safetensors"),
        "adapter_sha256": None,
        "generation": {"temperature": 0, "seed": 0, "max_tokens": 768},
        "frozen_sha256": digest(frozen),
        "arm": "base",
        "origin_artifacts": [{"path": str(origin), "sha256": digest(origin)}],
    }
    path.with_suffix(".provenance.json").write_text(json.dumps(provenance))
    return path, frozen, provenance


def test_correct_origin_can_replay_actual_response(tmp_path):
    path, frozen, _ = cache(tmp_path)
    rows, _ = load_generation_cache(path, tmp_path, "base", frozen)
    assert rows[call_key("system", "user")]["response"] == "actual response"


@pytest.mark.parametrize("change", ["arm", "model_weight_sha256", "generation", "trace_sha256"])
def test_prompt_identity_alone_cannot_prove_cache_identity(tmp_path, change):
    path, frozen, provenance = cache(tmp_path)
    provenance[change] = "different"
    path.with_suffix(".provenance.json").write_text(json.dumps(provenance))
    with pytest.raises(ValueError, match="provenance"):
        load_generation_cache(path, tmp_path, "base", frozen)


def test_changed_origin_evidence_rejected(tmp_path):
    path, frozen, provenance = cache(tmp_path)
    evidence = tmp_path / "original-result.json"
    evidence.write_text("original")
    provenance["origin_artifacts"] = [{"path": str(evidence), "sha256": digest(evidence)}]
    path.with_suffix(".provenance.json").write_text(json.dumps(provenance))
    evidence.write_text("changed")
    with pytest.raises(ValueError, match="origin"):
        load_generation_cache(path, tmp_path, "base", frozen)


def test_unattributed_cache_is_rejected(tmp_path):
    path, frozen, provenance = cache(tmp_path)
    provenance["origin_artifacts"] = []
    path.with_suffix(".provenance.json").write_text(json.dumps(provenance))
    with pytest.raises(ValueError, match="origin artifacts"):
        load_generation_cache(path, tmp_path, "base", frozen)


def test_unloading_reviewer_preserves_request_and_discards_only_its_model(monkeypatch):
    from mevzuat_rag.chat.clients import OllamaClient
    from mevzuat_rag.finetune.batch_compare import UnloadingReviewer

    calls = []

    def review(self, system, user, *, schema):
        calls.append((system, user, schema))
        return "actual review"

    monkeypatch.setattr(OllamaClient, "chat_json", review)
    monkeypatch.setattr(
        "requests.post",
        lambda url, **kw: (
            calls.append((url, kw))
            or type("Response", (), {"raise_for_status": lambda self: None})()
        ),
    )
    reviewer = UnloadingReviewer(chat_model="qwen2.5:7b")
    schema = {"type": "object"}
    assert reviewer.chat_json("original system", "original user", schema=schema) == "actual review"
    assert calls[0] == ("original system", "original user", schema)
    assert calls[1][1]["json"] == {"model": "qwen2.5:7b", "keep_alive": 0}


def test_real_review_is_persisted_before_later_generation_can_suspend(tmp_path):
    from types import SimpleNamespace

    from mevzuat_rag.finetune.batch_compare import DeferredClient

    path = tmp_path / "reviews.json"
    client = DeferredClient(
        {}, {}, SimpleNamespace(chat_json=lambda *a, **kw: "actual"), "base", path
    )
    client.chat_json("system", "prompt", schema={})
    saved = json.loads(path.read_text())
    assert saved[call_key("system", "prompt", {})]["response"] == "actual"

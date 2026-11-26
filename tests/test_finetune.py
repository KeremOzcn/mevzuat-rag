"""Safety contracts for source-grounded experiment data and local inference."""

from copy import deepcopy

import pytest

from mevzuat_rag.finetune.dataset import validate_records
from mevzuat_rag.finetune.local_client import LocalMLXClient


def record():
    return {
        "id": "t1",
        "split": "train",
        "group": "right-of-way",
        "question": "Who pays?",
        "language": "en",
        "answerable": True,
        "target": "The operator pays. [1]",
        "context": [
            {
                "id": "x",
                "mevzuat_no": "5809",
                "article_label": "MADDE 27",
                "text": "All costs are paid by the operator.",
            }
        ],
        "support": [{"source_id": "x", "quote": "All costs are paid by the operator."}],
        "provenance": {
            "method": "source-grounded authoring",
            "semantic_review": "agent",
            "human_review": None,
        },
    }


def test_source_grounded_record_is_accepted():
    validate_records([record()], [])


@pytest.mark.parametrize("change", ["quote", "marker", "source", "human"])
def test_bad_evidence_and_unattributed_review_fail_closed(change):
    r = record()
    if change == "quote":
        r["support"][0]["quote"] = "The state pays."
    elif change == "marker":
        r["target"] = "The operator pays. [2]"
    elif change == "source":
        r["support"][0]["source_id"] = "other"
    else:
        r["provenance"]["human_review"] = True
    with pytest.raises(ValueError):
        validate_records([r], [])


def test_article_variants_cannot_cross_splits():
    a = record()
    b = deepcopy(a)
    b.update(id="v1", split="valid", group="different-name", question="Who bears the costs?")
    with pytest.raises(ValueError, match="article"):
        validate_records([a, b], [])


def test_topic_group_cannot_cross_splits():
    a = record()
    b = deepcopy(a)
    b.update(id="v1", split="valid", question="Other question")
    b["context"][0]["article_label"] = "MADDE 28"
    with pytest.raises(ValueError, match="group"):
        validate_records([a, b], [])


def test_golden_article_or_question_cannot_enter_training():
    a = record()
    golden = [
        {"question": "different question", "expected_law": "5809", "expected_article": "MADDE 27"}
    ]
    with pytest.raises(ValueError, match="golden"):
        validate_records([a], golden)
    golden[0].update(question=a["question"], expected_article="MADDE 9")
    with pytest.raises(ValueError, match="golden"):
        validate_records([a], golden)


def test_negative_requires_canonical_refusal_and_no_support():
    a = record()
    a.update(answerable=False, target="I cannot answer.", support=[])
    with pytest.raises(ValueError, match="refusal"):
        validate_records([a], [])


def test_training_target_must_pass_the_full_publication_citation_contract():
    a = record()
    a["target"] += " [Statute 5809]"
    with pytest.raises(ValueError, match="citation"):
        validate_records([a], [])


@pytest.mark.parametrize(
    "url", ["https://example.com", "http://10.0.0.1:8080", "http://localhost.evil.test:8080"]
)
def test_experiment_client_only_allows_loopback(url):
    with pytest.raises(ValueError):
        LocalMLXClient(url, "test")


def test_local_client_uses_identical_explicit_generation_settings(monkeypatch):
    captured = []

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": "Answer [1]"}}]}

    def post(url, **kwargs):
        captured.append((url, kwargs))
        return Response()

    monkeypatch.setattr("requests.post", post)
    client = LocalMLXClient("http://127.0.0.1:8088", "base")
    assert client.chat("system", "prompt") == "Answer [1]"
    assert captured[0][1]["json"]["temperature"] == 0
    assert captured[0][1]["json"]["seed"] == 0
    assert captured[0][1]["json"]["max_tokens"] == 768
    # MLX maps this alias to the CLI model AND adapter; a literal path skips the adapter.
    assert captured[0][1]["json"]["model"] == "default_model"


def test_local_client_rejects_bad_provider_shape(monkeypatch):
    from mevzuat_rag.chat.clients import OllamaProtocolError

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": []}

    monkeypatch.setattr("requests.post", lambda *a, **kw: Response())
    with pytest.raises(OllamaProtocolError):
        LocalMLXClient("http://127.0.0.1:8088", "base").chat("system", "user")


def test_adapter_changes_generation_but_never_the_reviewer():
    from mevzuat_rag.chat.generator import SYSTEM_PROMPT
    from mevzuat_rag.finetune.local_client import FixedReviewerClient

    class Client:
        def __init__(self, name):
            self.name = name

        def model_name(self):
            return self.name

        def chat(self, *args):
            return self.name

        def chat_json(self, *args, **kwargs):
            return self.name + "-review"

    client = FixedReviewerClient(Client("adapter"), Client("fixed"))
    assert client.chat(SYSTEM_PROMPT, "q") == "adapter"
    assert client.chat("rewrite", "q") == "fixed"
    assert client.chat_json("review", "q", schema={}) == "fixed-review"


def test_comparison_summary_separates_coverage_from_quality():
    from mevzuat_rag.finetune.compare import summarize

    rows = [
        {
            "suite": "fresh",
            "answerable": True,
            "language": "en",
            "expected_law": "5809",
            "expected_article": "MADDE 47",
            "elapsed_seconds": 1,
            "answer": {
                "is_refusal": False,
                "sources": [{"mevzuat_no": "5809", "article_label": "MADDE 47"}],
            },
        },
        {
            "suite": "fresh",
            "answerable": True,
            "language": "tr",
            "elapsed_seconds": 2,
            "answer": {"is_refusal": True},
        },
        {
            "suite": "fresh",
            "answerable": False,
            "language": "en",
            "elapsed_seconds": 3,
            "answer": {"is_refusal": True},
        },
    ]
    s = summarize(rows)["fresh"]
    assert s["gate_accepted_answerable"] == 1
    assert s["answerable_withheld"] == 1
    assert s["out_of_scope_declined"] == 1
    assert s["published_expected_article"] == 1
    assert s["semantic_quality"].startswith("Requires attributed review")


def test_comparison_rejects_prompt_or_settings_drift():
    from mevzuat_rag.chat.generator import SYSTEM_PROMPT
    from mevzuat_rag.finetune.compare import verify_freeze

    frozen = {
        "system_prompt": SYSTEM_PROMPT,
        "generation": {"temperature": 0, "seed": 0, "max_tokens": 768},
        "cases": [],
    }
    verify_freeze(frozen)
    frozen["system_prompt"] = "changed"
    with pytest.raises(ValueError, match="prompt"):
        verify_freeze(frozen)
    frozen["system_prompt"] = SYSTEM_PROMPT
    frozen["generation"]["temperature"] = 1
    with pytest.raises(ValueError, match="settings"):
        verify_freeze(frozen)


def test_checkpoint_selection_uses_validation_and_saved_checkpoints_only(tmp_path):
    from mevzuat_rag.finetune.select import select_checkpoint

    (tmp_path / "0000024_adapters.safetensors").write_bytes(b"first")
    (tmp_path / "0000048_adapters.safetensors").write_bytes(b"second")
    metrics = [
        {"kind": "validation", "iteration": 0, "val_loss": 0.1},
        {"kind": "train", "iteration": 48, "train_loss": 0.01},
        {"checkpoint": "0000024_adapters.safetensors", "val_loss": 1.2},
        {"checkpoint": "0000048_adapters.safetensors", "val_loss": 1.6},
    ]
    loss, checkpoint = select_checkpoint(tmp_path, metrics)
    assert loss == 1.2
    assert checkpoint.name == "0000024_adapters.safetensors"


def test_staged_execution_preserves_the_original_repair_and_gate():
    import json

    from mevzuat_rag.chat.retriever import RetrievedChunk
    from mevzuat_rag.chat.service import MevzuatChatService
    from mevzuat_rag.finetune.batch_compare import DeferredClient, MissingGeneration
    from mevzuat_rag.finetune.compare import FrozenRetriever

    chunk = RetrievedChunk(
        "x",
        "5809",
        "Statute 5809",
        "MADDE 27",
        27,
        "https://example.com",
        "The operator pays all costs.",
        0.1,
    )

    class Reviewer:
        calls = 0

        def chat_json(self, *args, **kwargs):
            self.calls += 1
            return json.dumps(
                {
                    "supported": True,
                    "answers_question": True,
                    "language_correct": True,
                    "citations_correct": True,
                    "evidence": [{"marker": 1, "quote": chunk.text}],
                }
            )

    reviewer = Reviewer()
    generations, reviews = {}, {}
    client = DeferredClient(generations, reviews, reviewer, "base")

    def ask():
        return MevzuatChatService(client, FrozenRetriever([chunk])).ask("Who pays?", language="en")

    with pytest.raises(MissingGeneration) as first:
        ask()
    generations[first.value.key] = {"response": "The operator pays. [9]", "elapsed_seconds": 1}
    with pytest.raises(MissingGeneration) as repair:
        ask()
    assert "unresolved_citations" in repair.value.user
    generations[repair.value.key] = {"response": "The operator pays. [1]", "elapsed_seconds": 1}
    assert not ask().is_refusal
    assert reviewer.calls == 1
    assert not ask().is_refusal
    assert reviewer.calls == 1  # Actual review is replayed, not changed by another model call.

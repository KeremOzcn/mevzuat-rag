"""A lower-loss checkpoint cannot hide factual or output-contract regressions."""

import json
import subprocess
import sys
from copy import deepcopy

import pytest

from mevzuat_rag.chat.generator import REFUSAL_EN, SYSTEM_PROMPT, build_user_prompt
from mevzuat_rag.chat.retriever import RetrievedChunk
from mevzuat_rag.finetune.guarded_select import QUALITY_FIELDS, digest_text, main, review_errors
from mevzuat_rag.finetune.prepare import digest


def data():
    records = [
        {
            "id": "answer",
            "answerable": True,
            "language": "en",
            "context": [
                {
                    "id": "source",
                    "mevzuat_no": "1",
                    "law_title": "Example statute",
                    "article_label": "MADDE 1",
                    "article_number": 1,
                    "source_url": "https://example.test",
                    "text": "The operator pays when licensed.",
                    "distance": 0.1,
                }
            ],
        },
        {"id": "negative", "answerable": False, "language": "en", "context": []},
    ]
    review = [
        {"id": "answer", **dict.fromkeys(QUALITY_FIELDS, True)},
        {"id": "negative", **dict.fromkeys(QUALITY_FIELDS, None)},
    ]
    actual = [
        {"id": "answer", "response": "The licensed operator pays. [1]"},
        {"id": "negative", "response": REFUSAL_EN},
    ]
    return records, review, actual


def test_source_safe_canonical_candidate_passes():
    records, baseline, actual = data()
    assert review_errors(baseline, deepcopy(baseline), actual, records) == []


def test_condition_omission_rejected_despite_valid_markers():
    records, baseline, actual = data()
    reviewed = deepcopy(baseline)
    reviewed[0]["conditions_complete"] = False
    actual[0]["response"] = "The operator pays. [1]"
    assert "answer:regressed_conditions_complete" in review_errors(
        baseline, reviewed, actual, records
    )


def test_agent_cannot_approve_noncanonical_negative_format():
    records, baseline, actual = data()
    actual[1]["response"] = "No. The sources do not state that."
    assert "negative:noncanonical_negative" in review_errors(baseline, baseline, actual, records)


def test_duplicate_actual_row_cannot_hide_behind_same_id_map():
    records, baseline, actual = data()
    actual.append(deepcopy(actual[0]))
    assert review_errors(baseline, baseline, actual, records) == [
        "validation_case_coverage_mismatch"
    ]


def test_new_false_refusal_cannot_pass_as_a_safe_answer():
    records, baseline, actual = data()
    actual[0]["response"] = REFUSAL_EN
    assert "answer:new_unnecessary_refusal" in review_errors(baseline, baseline, actual, records)


def selection_fixture(tmp_path, monkeypatch, corruption):
    """A self-contained exact-weight selection fixture with authenticated artifacts."""
    monkeypatch.chdir(tmp_path)
    records, judgments, actual = data()
    for record, row, judgment in zip(records, actual, judgments, strict=True):
        record["question"] = record["id"]
        row.update(
            system=SYSTEM_PROMPT,
            user=build_user_prompt(
                record["question"],
                [RetrievedChunk(**c) for c in record["context"]],
                language=record["language"],
            ),
        )
        judgment["response_sha256"] = digest_text(row["response"])

    def write(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))
        return path

    records_path = tmp_path / "records.jsonl"
    records_path.write_text("\n".join(map(json.dumps, records)))
    write(
        tmp_path / "experiments/lora-v3/validation-manifest.json",
        {
            "allowed_task_hashes": ["tasks"],
            "validation_records": str(records_path),
            "validation_records_sha256": digest(records_path),
        },
    )
    run = tmp_path / "run"
    run.mkdir()
    weight = run / "0000016_adapters.safetensors"
    weight.write_bytes(b"checkpoint")
    write(run / "adapter_config.json", {})
    adapter = tmp_path / "inference"
    adapter.mkdir()
    (adapter / "adapters.safetensors").write_bytes(weight.read_bytes())
    write(adapter / "adapter_config.json", {})
    exact = write(
        run / "checkpoint-validation.json",
        {"checkpoints": [{"checkpoint": weight.name, "val_loss": 1.0}]},
    )
    metadata = dict(
        model="base-model",
        tasks_sha256="tasks",
        temperature=0,
        seed=0,
        max_tokens=768,
        repetition_penalty=1,
        repetition_context=20,
        top_p=0.8,
        top_k=20,
        status="completed",
        adapter=None,
    )
    base = tmp_path / "base.jsonl"
    base.write_text("\n".join(map(json.dumps, actual)))
    base_meta = write(base.with_suffix(".metadata.json"), metadata)
    base_judgments = deepcopy(judgments)
    if corruption == "baseline_judgment":
        base_judgments[0]["response_sha256"] = "stale"
    baseline = write(
        tmp_path / "baseline-review.json",
        {
            "variants": {
                "greedy": {
                    "artifact": str(base),
                    "artifact_sha256": digest(base),
                    "metadata_sha256": digest(base_meta),
                    "rows": base_judgments,
                }
            }
        },
    )
    candidate = tmp_path / "candidate.jsonl"
    candidate.write_bytes(base.read_bytes())
    candidate_meta = write(
        candidate.with_suffix(".metadata.json"),
        {**metadata, "adapter": str(adapter) if corruption != "adapter" else "other-adapter"},
    )
    source_review = write(
        tmp_path / "review.json",
        {
            "base_review_sha256": digest(baseline),
            "tasks_sha256": "tasks",
            "exact_saved_checkpoint_loss_record_sha256": digest(exact),
            "checkpoints": {
                "16": {
                    "saved_checkpoint": str(weight),
                    "saved_checkpoint_sha256": digest(weight),
                    "inference_adapter": str(adapter),
                    "artifact": str(candidate),
                    "artifact_sha256": digest(candidate),
                    "metadata_sha256": digest(candidate_meta),
                    "rows": judgments,
                }
            },
        },
    )
    argv = [
        "select",
        "--run",
        str(run),
        "--review",
        str(source_review),
        "--baseline-review",
        str(baseline),
        "--output",
        str(tmp_path / "selected"),
        "--decision-output",
        str(tmp_path / "decision.json"),
    ]
    monkeypatch.setattr(sys, "argv", argv)
    return argv


@pytest.mark.parametrize(
    "corruption, message",
    [
        ("adapter", "different adapter"),
        ("baseline_judgment", "does not bind actual response"),
    ],
)
def test_selection_rejects_authenticated_but_mismatched_provenance(
    tmp_path, monkeypatch, corruption, message
):
    selection_fixture(tmp_path, monkeypatch, corruption)
    with pytest.raises(ValueError, match=message):
        main()
    assert not (tmp_path / "selected").exists()


def test_optimized_python_cannot_disable_provenance_guards(tmp_path, monkeypatch):
    argv = selection_fixture(tmp_path, monkeypatch, "adapter")
    result = subprocess.run(
        [sys.executable, "-O", "-m", "mevzuat_rag.finetune.guarded_select", *argv[1:]],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "different adapter" in result.stderr
    assert not (tmp_path / "selected").exists()

"""Guard validation-only scope and retain evidence when an MLX probe fails."""

import hashlib
import json
import runpy
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "experiments/lora-v3/probe.py"


def manifest(tmp_path):
    tasks = tmp_path / "tasks.json"
    tasks.write_text(json.dumps([{"id": "validation-only"}]))
    records = tmp_path / "records.jsonl"
    records.write_text("approved validation")
    policy = tmp_path / "manifest.json"
    policy.write_text(
        json.dumps(
            {
                "allowed_task_hashes": [hashlib.sha256(tasks.read_bytes()).hexdigest()],
                "validation_records": str(records),
                "validation_records_sha256": hashlib.sha256(records.read_bytes()).hexdigest(),
                "validation_ids": ["validation-only"],
            }
        )
    )
    return tasks, records, policy


def test_probe_rejects_final_questions_before_loading_model(tmp_path):
    tasks, _, policy = manifest(tmp_path)
    tasks.write_text(json.dumps([{"id": "final-holdout"}]))
    validate = runpy.run_path(str(SCRIPT))["validate_tasks"]
    with pytest.raises(ValueError, match="approved validation"):
        validate(tasks, policy)


def test_probe_rejects_modified_validation_provenance(tmp_path):
    tasks, records, policy = manifest(tmp_path)
    records.write_text("changed labels")
    validate = runpy.run_path(str(SCRIPT))["validate_tasks"]
    with pytest.raises(ValueError, match="records changed"):
        validate(tasks, policy)


def test_model_load_failure_still_retains_measurements(tmp_path, monkeypatch):
    namespace = runpy.run_path(str(SCRIPT))
    main = namespace["main"]
    main.__globals__["validate_tasks"] = lambda *a: []
    tasks = tmp_path / "tasks.json"
    tasks.write_text("[]")
    output = tmp_path / "response.jsonl"
    core = ModuleType("mlx.core")
    core.set_memory_limit = core.set_cache_limit = core.set_wired_limit = lambda *a: None
    core.get_peak_memory = lambda: 42
    mlx = ModuleType("mlx")
    mlx.core = core
    lm = ModuleType("mlx_lm")

    def fail(*a, **kw):
        raise RuntimeError("model load failed")

    lm.load = fail
    lm.generate = lambda *a, **kw: None
    samplers = ModuleType("mlx_lm.sample_utils")
    samplers.make_logits_processors = samplers.make_sampler = lambda *a, **kw: None
    for name, module in [
        ("mlx", mlx),
        ("mlx.core", core),
        ("mlx_lm", lm),
        ("mlx_lm.sample_utils", samplers),
    ]:
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setattr("mevzuat_rag.finetune.train.swap_used_mib", lambda: 12)
    monkeypatch.setattr(
        sys,
        "argv",
        [str(SCRIPT), "--model", "missing", "--tasks", str(tasks), "--output", str(output)],
    )
    with pytest.raises(RuntimeError, match="model load failed"):
        main()
    metadata = json.loads(output.with_suffix(".metadata.json").read_text())
    assert metadata["status"] == "failed"
    assert metadata["error"]["type"] == "RuntimeError"
    assert metadata["mlx_peak_memory_bytes"] == 42
    assert metadata["initial_swap_mib"] == metadata["final_swap_mib"] == 12

"""Failed generation retains measurements and any real responses already produced."""

import builtins
import json
import sys
from types import ModuleType, SimpleNamespace

import pytest

from mevzuat_rag.finetune.generate_batch import main


@pytest.mark.parametrize("failure", ["load", "swap"])
def test_generation_failure_keeps_measurements(tmp_path, monkeypatch, failure):
    output = tmp_path / "actual.jsonl"
    tasks = tmp_path / "tasks.json"
    tasks.write_text(json.dumps([{"key": "a", "system": "s", "user": "u"}]))
    core = ModuleType("mlx.core")
    core.set_memory_limit = core.set_cache_limit = core.set_wired_limit = lambda *a: None
    core.clear_cache = lambda: None
    core.get_peak_memory = lambda: 42
    core.random = SimpleNamespace(seed=lambda *a: None)
    mlx = ModuleType("mlx")
    mlx.core = core
    lm = ModuleType("mlx_lm")

    def load(*a, **kw):
        if failure == "load":
            raise RuntimeError("model load failed")
        return object(), SimpleNamespace(apply_chat_template=lambda *a, **kw: "prompt")

    lm.load = load
    lm.generate = lambda *a, **kw: "Actual model response"
    samplers = ModuleType("mlx_lm.sample_utils")
    samplers.make_sampler = lambda **kw: None
    for name, module in (
        ("mlx", mlx),
        ("mlx.core", core),
        ("mlx_lm", lm),
        ("mlx_lm.sample_utils", samplers),
    ):
        monkeypatch.setitem(sys.modules, name, module)
    samples = iter([0, 600])
    monkeypatch.setattr("mevzuat_rag.finetune.train.swap_used_mib", lambda: next(samples))
    monkeypatch.setattr(sys, "argv", ["generate", "--tasks", str(tasks), "--output", str(output)])
    original_import = builtins.__import__

    def isolated_import(name, *args, **kwargs):
        if name in {"mevzuat_rag.finetune.prepare", "requests", "chromadb"}:
            raise ModuleNotFoundError(f"Application dependency forbidden in isolated MLX: {name}")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", isolated_import)
    with pytest.raises(RuntimeError, match="model load failed|Generator safety stop"):
        main()
    memory = json.loads(output.with_suffix(".memory.json").read_text())
    assert memory["status"] == "failed"
    assert memory["error"]["type"] == "RuntimeError"
    assert memory["mlx_peak_memory_bytes"] == 42
    if failure == "swap":
        assert memory["max_swap_growth_mib"] == 600
        assert json.loads(output.read_text())["response"] == "Actual model response"
    else:
        assert memory["load_seconds"] is None
        assert not output.exists()

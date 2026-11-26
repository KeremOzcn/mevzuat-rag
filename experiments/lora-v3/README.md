# V3 local diagnostic experiment

Read the [experiment report](../../docs/experiments/v3-report.md),
[pre-run plan](../../docs/experiments/v3-plan.md) and
[selection protocol, including the diagnostic deviation](../../docs/experiments/v3-selection-protocol.md).
All eighteen saved full-run checkpoints failed a declared promotion guard.
The final paired comparison uses one explicitly rejected diagnostic candidate;
the folder name `selected` is required by the existing runner interface.

This workflow uses the existing isolated MLX environment at
`data/experiments/lora/.venv`; application commands use `uv run python`.
Do not install application dependencies into the MLX environment. Observed versions
are MLX 0.32.4, MLX-LM 0.32.2, Transformers 5.22.2 and Hugging Face Hub 2.4.0.
The official source is `Qwen/Qwen3-4B-Instruct-2507`, pinned to
`cdbee75f17c01a7cc42f958dc650907174af0554`, converted locally to affine 4-bit/group64.
[Research](../../docs/experiments/v3-model-research.md) provides the pinned conversion
recipe; the actual output directory for this run is `data/experiments/lora-v3/model`.

In a fresh data root, source review precedes `freeze.py`, then
`prepare_training.py`. The optional audited contrasts use `prepare_contrasts.py`.
The scripts deliberately refuse to overwrite existing datasets or results.
The final eighteen questions and previous 78 regressions never enter training.

```bash
PYTHONPATH=src data/experiments/lora/.venv/bin/python \
  -m mevzuat_rag.finetune.train --config experiments/lora-v3/pilot.json
PYTHONPATH=src data/experiments/lora/.venv/bin/python \
  experiments/lora-v3/probe.py --model data/experiments/lora-v3/model \
  --adapter data/experiments/lora-v3/pilot --output /path/to/new-pilot-reload.jsonl
```

After pilot reload, the three full-run configurations are `full.json`,
`full-lr5e5.json` and `full-contrasts.json`. Exact saved-weight validation uses
`-m mevzuat_rag.finetune.checkpoint_eval --run RUN_DIRECTORY`. Actual validation
generation uses `probe.py` and only its hash-allowlisted validation tasks.
Each saved checkpoint must be staged as `adapters.safetensors` with its unchanged
`adapter_config.json` in a separate inference directory before probing it.
Every checkpoint then receives attributed source review of the actual answers.

The guard consumes that hash-bound review and refuses an inadmissible checkpoint:

```bash
uv run python -m mevzuat_rag.finetune.guarded_select \
  --run data/experiments/lora-v3/full-contrasts \
  --review docs/experiments/v3-contrast-checkpoint-review.json \
  --output /path/to/new-selection \
  --decision-output /path/to/new-decision.json
```

For the actual contrast run this writes a rejection decision and exits 1 without
creating a selected adapter directory. This is the expected measured result.

`prepare_diagnostic.py` separately locks the exact update16 higher-rate adapter,
explicitly retaining its failed refusal-format guard. `run_comparison.py` runs
96 cases per arm through the original service using actual responses and staged
model residency. `experiments/lora-v2/replay_comparison.py` reproduces completed
outcomes without any live model calls. No further tuning follows this holdout.

No new Hugging Face upload or application promotion is authorized by a failed
guard. The original private v1 revision is retained. Dataset/base-weight uploads,
public release, Git staging/commit/push and paid compute are outside this workflow.

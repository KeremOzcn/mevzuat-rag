# Reviewed-data iteration with an official Instruct base

All work is local except the separately documented private upload of v1. Nothing
is staged, committed or pushed. The polished UI, qwen2.5:7b default and fail-closed
publication pipeline are unchanged. Original results and adapter remain under
`data/experiments/lora/`.

See `docs/experiments/v2-plan.md` for decisions and the final report for measured
outcomes. The experiment changes both base provenance and data, so it cannot
isolate which change caused an outcome. It is a paired base/adapter experiment,
not a controlled ablation of the first run.

## Reproduce

Run from the repository root. The application uses its existing uv environment;
MLX uses `data/experiments/lora/.venv`, with the dependency lock in
`experiments/lora/requirements-lock.txt`. Do not add MLX to application dependencies.
Output paths refuse overwrites; choose a new root/configuration for reproduction.

1. Download/convert the exact official base using the Python API. MLX-LM 0.32.2's
   converter resolves its source twice; passing the downloaded local snapshot
   avoids a second unpinned/default cache lookup:

```python
from huggingface_hub import snapshot_download
from mlx_lm.convert import convert

source = snapshot_download(
    "Qwen/Qwen2.5-1.5B-Instruct",
    revision="989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
    allow_patterns=["*.safetensors", "*.json", "*.txt", "README.md", "LICENSE"],
)
convert(
    hf_path=source,
    mlx_path="data/experiments/lora-v2/model",
    quantize=True,
    q_bits=4,
    q_group_size=64,
    trust_remote_code=False,
)
```

`base-provenance.json` records the resulting local model, tokenizer and config
hashes; paired generation uses that exact directory. This reproduction downloads
the base locally but never uploads its weights.

2. Inspect `seeds.json` and the separate agent review before freezing. This set
   has 24 train records (22 supported, 2 negatives), 7 validation records and 14
   new final probes. Source groups and every span are checked. Human/legal review
   remains empty. The training directory contains **only train/valid messages**.

```bash
uv run python -m mevzuat_rag.finetune.iteration
```

The first freeze had one misbound reference label: the expected source was
present at marker [2], but the split-context target still used marker [1]. The
pre-training corrective freeze rebinds the target to marker [2] and also retains
source-bound text. The binder returns null only if a source is actually absent. Original freeze
artifacts remain, and actual prompts/retrieval were unchanged. The checked-in
preparation code now applies this correction directly.

3. Run the bounded pilot, reload its actual adapter, and only then run the full
   configuration from the identical base. The original 3072-token preflight
   rejected a 3655-token sequence before updates; the reviewed six-source dataset
   requires a 4096-token cap. That aborted attempt remains in local artifacts.

```bash
PYTHONPATH=src data/experiments/lora/.venv/bin/python -m mevzuat_rag.finetune.train \
  --config experiments/lora-v2/pilot.json
# Reload/inference proof: pilot-reload.json (validation prompt only)
PYTHONPATH=src data/experiments/lora/.venv/bin/python -m mevzuat_rag.finetune.train \
  --config experiments/lora-v2/full.json
PYTHONPATH=src data/experiments/lora/.venv/bin/python -m mevzuat_rag.finetune.checkpoint_eval \
  --run data/experiments/lora-v2/full
uv run python -m mevzuat_rag.finetune.select \
  --run data/experiments/lora-v2/full --output data/experiments/lora-v2/selected
```

4. Evaluate only after selection is recorded. Both arms share the exact frozen
   prompts/contexts/settings and the same fixed reviewer. Generator and reviewer
   residency are staged, preserving actual repair feedback and service logic.

```bash
python3 experiments/lora-v2/run_comparison.py --root NEW_EVALUATION_ROOT
# Recorded recovery reused the 78 actual base drafts with checked provenance:
# --base-cache data/experiments/lora-v2/base-phases/generation-1.jsonl
```

Choose a fresh root with copies of evaluation.json/freeze.json and symlinks to
model, selected, dataset and the isolated .venv. Never overwrite a prior attempt.
The recorded completed comparison location is described in the final report.
Each review delegates the original request unchanged, then unloads only that
reviewer to discard accumulated prompt caches. Each real review is persisted
immediately. Original 16k context and decoding settings are retained for both arms.
The supervisor stops its process group after three 5-second samples over 512 MiB
global swap growth. Both earlier 16k and 8k residency attempts are retained separately
and excluded from final scores. A cached generation must match model/arm/settings,
the frozen input and retained origin-artifact hashes, in addition to exact prompts.

The isolated MLX environment can be symlinked at `data/experiments/lora-v2/.venv`
pointing to `../lora/.venv`. Both arms explicitly use `root/model`; they cannot
silently route back to the first experiment's ambiguous conversion. Global swap
is sampled per generation and training report; >512 MiB growth stops that phase.
Existing system swap is not treated as new growth. The monitor cannot isolate
unrelated machine activity or guarantee a hard memory cap.

## Data integrity and interpretation

All 27 golden target articles and every old-fresh context article are excluded
from train/validation. Entire new final groups 6698:14–18 and 5809:15–21, and old
fresh/adjacent 5809:31,32,34,47–54 remain outside gradient updates. Variants and
resolved-reference follow-ups stay in their article group. All corpus articles
remain available through retrieval. Pretraining contamination is unknown.

Training uses up to six full-ranked split-allowed chunks with no source anchoring
needed in this freeze. This reduces, but does not eliminate, the mismatch with
full-index retrieval. Validation is still a small administration group, so its
loss may not predict broad generation quality. Two training negatives are easy
passport/weather mismatches; the new final negatives test invented payments.
No claim of adversarial refusal robustness is warranted.

Published coverage, literal citations and agent semantic review are distinct
measurements. The trained generator is not its sole judge. Neither gate approval,
loss decrease nor a successful reload establishes legal accuracy. No tuning or
checkpoint changes follow final output inspection. The 64 old cases are regression
sets, never fresh evidence. Resolved-reference follow-ups do not test live rewriting.

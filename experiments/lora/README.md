# Local MLX QLoRA experiment

Run from the repository root on Apple Silicon with Python 3.12. The ordinary
application environment and default Ollama model remain separate. Use a fresh
output directory for a new run: preparation, training and evaluation refuse to
overwrite existing artifacts. Model weights, data and adapters remain local.

## Isolated setup

```bash
uv venv --python 3.12 data/experiments/lora/.venv
uv pip sync --python data/experiments/lora/.venv/bin/python experiments/lora/requirements-lock.txt
data/experiments/lora/.venv/bin/python - <<'PY'
from pathlib import Path
from huggingface_hub import snapshot_download
model = snapshot_download(
    'mlx-community/Qwen2.5-1.5B-Instruct-4bit',
    revision='8b403126fc14f14cfc99bb4cfa72ecbc129ea677',
)
Path('data/experiments/lora/model').symlink_to(model, target_is_directory=True)
PY
```

The upstream model weights are approximately 869 MB. See the
[official-source stack research](../../docs/experiments/mlx-stack-research.md)
for licensing, architecture, adapter support and export limits. No credential,
paid API, model publication or cloud training is involved.

## Prepare and freeze

The application index must exist, use bge-m3, and correspond to the selected
official snapshot. Inspect source changes before repeating labels on a new
snapshot. A source-span check does not prove a translation or inference correct.

```bash
uv run --frozen python -m mevzuat_rag.finetune.prepare
uv run --frozen python -m mevzuat_rag.finetune.freeze_eval
```

Preparation produces traceable `*-records.jsonl`, model-facing `train.jsonl`
and `valid.jsonl`, and a fingerprinted manifest under
`data/experiments/lora/dataset/`. The fresh test is not placed in MLX's training
input. `evaluation.json` freezes full-index context for all 18 fresh probes and
the unchanged 46-question regression suite. Follow-up reference resolution is
fixed; it does not evaluate live rewriting.

Read [the failure diagnosis](../../docs/experiments/failure-audit.md),
[dataset/split design](../../docs/experiments/dataset.md), and
[agent source review](../../docs/experiments/dataset-source-review.md) before
training. Test data must not select hyperparameters or checkpoints.

## Pilot, reload, full run and selection

Unload only the experiment's generation/embedding models from Ollama before
training, after pending requests finish. Leave unrelated applications, services
and containers running. Pre-existing swap is recorded separately; the training
callback stops on more than 512 MiB additional swap at a reporting boundary.
The MLX 4 GiB allocation limit is a guideline, not a hardware-enforced limit.

```bash
ollama stop qwen2.5:7b
ollama stop bge-m3
PYTHONPATH=src HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false \
  data/experiments/lora/.venv/bin/python -u -m mevzuat_rag.finetune.train \
  --config experiments/lora/pilot.json > data/experiments/lora/pilot.log 2>&1
```

Prove saved-adapter inference in a **new process** before the full run:

```bash
HF_HUB_OFFLINE=1 data/experiments/lora/.venv/bin/python - <<'PY'
import json
from mlx_lm import load, generate
from mlx_lm.sample_utils import make_sampler
model, tokenizer = load('data/experiments/lora/model', adapter_path='data/experiments/lora/pilot')
sample = json.loads(open('data/experiments/lora/dataset/valid.jsonl').readline())
prompt = tokenizer.apply_chat_template(sample['messages'][:-1], tokenize=False, add_generation_prompt=True)
print(generate(model, tokenizer, prompt=prompt, max_tokens=180, sampler=make_sampler(temp=0)))
PY
PYTHONPATH=src HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false \
  data/experiments/lora/.venv/bin/python -u -m mevzuat_rag.finetune.train \
  --config experiments/lora/full.json > data/experiments/lora/full.log 2>&1
PYTHONPATH=src HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false \
  data/experiments/lora/.venv/bin/python -u -m mevzuat_rag.finetune.checkpoint_eval
uv run --frozen python -m mevzuat_rag.finetune.select
```

The frozen run is 72 updates from the base, not a resumed optimizer state.
Each run saves local step-level `metrics.jsonl`, software/configuration/memory
`run.json`, `adapter_config.json` and safetensors adapters. Selection copies
the lowest-validation-loss saved checkpoint to `selected/`. It preserves the
final checkpoint and the earlier checkpoints. `selection.json` records the hash.
Selection uses `checkpoint-validation.json`, which directly evaluates each saved
adapter on validation examples. MLX's training-time validation happens **before**
the named update/save, so its callback loss must not be attached to that saved
checkpoint by adding one to the iteration number.

## Paired application evaluation

On this busy 24 GiB host, use **staged model residency** for the full comparison:

```bash
uv run --frozen python -u -m mevzuat_rag.finetune.batch_compare --arm base \
  > data/experiments/lora/base-staged.log 2>&1
uv run --frozen python -u -m mevzuat_rag.finetune.batch_compare --arm adapter \
  > data/experiments/lora/adapter-staged.log 2>&1
```

The unchanged service first requests real generations. A separate MLX process
loads the appropriate base/adapter, generates the queued exact prompts, records
real response times and memory, and exits. Only then is qwen2.5:7b loaded for
review. Exact-prompt caches let the same service replay those actual responses
and request its normal repair prompts. A second MLX phase and review complete
the original bounded pipeline. These caches contain real outputs, not fixtures
or invented labels; first drafts, repair prompts and reviewer JSON are retained.
A regression test checks the original citation/repair/gate behavior.

`base-results.json` and `adapter-results.json` contain all final outcomes and
traces. `*-phases/` contains raw generations, exact tasks, review caches, logs
and per-process memory. Timing is the **sum of actual component calls**, with
batch waiting excluded; batch wall time is recorded separately. This is not
browser or interactive request latency. Both arms use this same execution mode.

### Optional loopback integration path

The following interactive seam is useful for short inference smoke checks.
Co-resident full-corpus evaluation was stopped twice on this host because of
sustained swap growth, including after lowering server memory budgets. It is
**not** the retained complete comparison. The staged commands above are used.

Start the base server in one terminal, then run its evaluator in another:

```bash
PYTHONPATH=src HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false \
  data/experiments/lora/.venv/bin/python -u -m mevzuat_rag.finetune.serve \
  --metrics data/experiments/lora/base-server-memory.json
uv run --frozen python -u -m mevzuat_rag.finetune.compare \
  --arm base --output data/experiments/lora/base-results.json
```

Stop that server with Ctrl-C **after evaluation completes** to write its lifetime
peak memory. Start the selected adapter server and repeat:

```bash
PYTHONPATH=src HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false \
  data/experiments/lora/.venv/bin/python -u -m mevzuat_rag.finetune.serve \
  --adapter data/experiments/lora/selected \
  --metrics data/experiments/lora/adapter-server-memory.json
uv run --frozen python -u -m mevzuat_rag.finetune.compare \
  --arm adapter --output data/experiments/lora/adapter-results.json
```

The client must request the official server's **`default_model` alias**: sending
the literal model path bypasses the CLI adapter mapping. This behavior has a
regression test. Only answer generation uses MLX; the unchanged qwen2.5:7b
reviewer checks both arms. Both receive identical evidence/prompts/settings,
with one repair and the original gate. Raw drafts and reviews are retained.
`verify_freeze` fails on prompt/settings drift and results include pipeline hashes.

The optional `--arm ollama-reference` runs the same frozen probes using the
application's original generator. The existing retained qwen report is a
historical reference and must not be presented as this paired experiment's base.

Interactive timing includes answer generation, repair and Ollama review; report
model cold starts/cache/order effects. Server memory excludes the reviewer and application.
Both servers disable the prompt cache, use prefill batches of 512 tokens, limit
the allocator cache to 256 MiB and set a 2 GiB MLX wired-memory budget. The first
baseline attempt with the upstream ten-entry prompt cache was stopped when system
swap grew; its partial results are preserved as `base-results-memory-pressure.json`.
The second stopped attempt is `base-results-bounded-concurrent-stopped.json`.
Both are excluded from the completed staged comparison. Memory pressure and concurrent
applications still limit timing claims. A wired limit is not a total-process
memory cap.
Source/semantic review of outcomes remains necessary: gate acceptance and exact
quotation checks are not legal accuracy. The existing Gradio UI is untouched;
this opt-in experiment exercises its backend service seam, not a new UI setting.

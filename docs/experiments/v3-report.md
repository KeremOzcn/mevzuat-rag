# V3: stronger base, guarded selection and diagnostic comparison

Status reviewed on 12 November 2026: training and validation are complete; the
paired diagnostic evaluation stopped during base review. **No checkpoint qualifies for promotion.**
No new adapter upload or application-model change is justified by validation.
The original [private v1 release](huggingface-v1-release.md) remains intact.

## What was fixed and what remains unresolved

The earlier experiment failed source-grounded answering despite successful
training. A retained validation response reproduces its citation and length
failures. Controlled validation probes do not support quantization as the sole
cause: full-precision 1.5B still fails. Explicit repetition control reduces
repetition but leaves actor errors and weak English explanations. Official
Qwen3 4B Instruct follows the format more reliably, but still makes legal mistakes.

Checkpoint selection now enforces source and output-contract guards before
considering exact saved-weight loss. It binds reviews to actual responses,
original validation prompts, generation metadata and reloaded adapter weights
and configuration. Mismatched adapters or stale baseline judgments cannot pass;
checks remain active under optimized Python. Failed generation now retains
memory, swap, timing and error measurements without importing application
dependencies into the isolated MLX environment.

These are verified engineering fixes. They do not establish that legal answering
is fixed. No prompt, repair instruction, citation/evidence check, reviewer criterion
or application publication logic was changed. The UI and `qwen2.5:7b` default
remain unchanged.

## Model and controlled probes

The new official base is `Qwen/Qwen3-4B-Instruct-2507`, revision
`cdbee75f17c01a7cc42f958dc650907174af0554`, Apache-2.0, locally converted with
MLX-LM 0.32.2 / MLX 0.32.4 to affine 4-bit, group 64. Its converted weight SHA-256
is `2a73c6c248601ab904e035548abd8e6abb65ea27dcb5f342fb0a8910eb44173f`.
The snapshot, configuration, tokenizer and converter are retained in
`data/experiments/lora-v3/base-provenance.json`. Download plus conversion took
1,240.879 seconds and peaked at 3.033 GB of MLX allocation; global swap decreased.
See [primary-source model research](v3-model-research.md).

| Validation-only probe | Basic format passes | Strict useful positive answers |
|---|---:|---:|
| Official 1.5B, 4-bit, greedy | 2/7 | See attributed case review |
| Same 1.5B, repetition 1.1 / context 20 | 4/7 | 2/6 under scoped who-question rubric |
| Same official 1.5B, unquantized, greedy | 0/7 | See attributed case review |
| Qwen3 4B, 4-bit, greedy | 6/7 | 4/6 |
| Same Qwen3, official sampling tuple | 6/7 | 4/6 |

Basic checks cover citation/length/refusal format, not factual accuracy. Sampling
uses temperature 0.7, top-p 0.8 and top-k 20. It changed which actor response failed
without demonstrating superiority, so both final arms retain greedy temperature 0,
seed 0, maximum 768 output tokens. The validation has only six answerable cases
and one negative; repeated model/recipe selection on it limits generalization.
Some earlier source judgments required unnecessary procedural detail for a who
question; the corrected scoped interpretation is disclosed in the later review.
No final labels were used as training targets.

## Data and protection of the final holdout

All 24 original reviewed v2 training targets remain unchanged. Initial and actual
service-constructed repair prompts yield 48 views of those 24 questions. Scripted
first failures used to obtain feedback are synthetic training inputs, explicitly
separate from actual response caches. Validation remains the same seven records.

A separate recipe adds four audited evidence-absence contexts from the same
training questions, with two views each: 56 views, 24 authored questions,
28 question/context pairs and 12 negative views. Each context contains six real
same-training-pool sources, with all parts of its supporting article removed.
These synthetic contexts are not retrieval rankings. Negative labels mean that
the supplied context is insufficient; the answer remains in the full corpus.
Equal source counts remove one obvious shortcut but do not prove evidence reading.
See [contrast source review](v3-contrastive-source-review.md).

The genuinely new final set was frozen before model/decoding/checkpoint tuning:
18 cases, including seven bilingual pairs, two resolved follow-ups and two
negatives; 16 are answerable. Entire groups 5809 articles 61–66 and 5651 EK MADDE
4/5 are excluded from training and validation, including distractors. These
statutes remain retrievable. All 16 expected supporting sources occur in the
actual full-index retrieved contexts; there was no source injection. Some laws
had appeared as earlier distractors, so this is not unseen-law evidence.
The existing 78 inspected questions are retained as regressions.

Frozen 96-case evaluation SHA-256:
`28d8941e81dbb76271c5a0fe452aebd4e7e9d5f9dab28909a9bcb0dd3eaa2aa9`.
Targets retain literal source spans, offsets, URLs and attributed agent acceptance.
The author and parent agent separately inspected the 18 final labels. This is
agent review, not human legal validation. Follow-ups use frozen resolved references;
live query rewriting is outside this experiment.

## Training that actually ran

All runs used the identical converted 4B base, batch 1, rank 4 / scale 8, last four
layers, seed 17, prompt masking, gradient checkpointing and maximum sequence 4,096.
Preflight found actual lengths 1,033–3,666 tokens, with no truncation. MLX allocator
guideline was 8 GiB, wired limit 4 GiB and cache limit 256 MiB. Limits do not measure
total process/system memory. The stop threshold was 512 MiB swap growth.

| Run | Updates / learning rate | Run seconds | Peak MLX GB | Max sampled swap growth MiB |
|---|---|---:|---:|---:|
| Pilot, original 48 views | 4 / 1e-5 | 36.052 | 5.526 | 44.63 |
| Full, original 48 views | 48 / 1e-5 | 256.567 | 5.802 | 0 |
| Controlled restart, same 48 views | 48 / 5e-5 | 255.965 | 5.802 | 0 |
| Source-absence recipe, 56 views | 56 / 5e-5 | 318.273 | 5.802 | 0 |

Pilot weights were reloaded in a separate process for actual validation inference
before full training. All 18 saved full-run checkpoints were reloaded for exact
validation loss and actual generation on all seven validation prompts. Callback
loss is not assigned to the next saved checkpoint. Full runs each made one pass
over their view datasets. Final training callbacks reported approximately
5.44, 6.37 and 5.26 prompt-masked target tokens/second respectively; this is not
whole-prompt throughput or interactive serving latency. Run times include validation.
See [complete training records](v3-training-record.json) for callback scope, versions,
checkpoint hashes, RSS, exact losses and sample-level swap evidence.

## Selection result and diagnostic deviation

| Recipe | Saved updates | Lowest exact loss | Promotion result |
|---|---|---:|---|
| Original views, 1e-5 | 12/24/36/48 | 1.452456 at 48 | All rejected |
| Original views, 5e-5 | 8/16/24/32/40/48 | 1.096286 at 32 | All rejected |
| Contrast views, 5e-5 | 7/14/21/28/35/42/49/56 | 1.105061 at 28 | All rejected |

Lower loss did not prevent actor substitutions, missing no-gain qualifications,
wrong-language copying or noncanonical negatives. Later checkpoints learned the
refusal line while introducing positive factual regressions. Independent source
reviews and machine-readable rejection decisions retain every adverse result.

The [protocol](v3-selection-protocol.md) records an explicit deviation: conduct an
**exploratory diagnostic** comparison of one rejected candidate, rather than a
confirmatory evaluation of an eligible adapter. The higher-rate update 16 has
five of six strict useful positive validation answers versus its own base's four,
with no per-case positive quality regression, but fails the negative format.
Its exact SHA-256 is
`8a73a519be0e859e3a900ab18efa7eabdd4b93a52ce3db077947d2d415be332d`.
The diagnostic lock predates both final arms. No further tuning is permitted.
The runner's `selected` directory denotes its interface, not promotion eligibility.
Final results cannot retroactively erase the declared validation failure.

## Paired diagnostic evaluation

The attempt stopped after three consecutive samples exceeded the swap threshold:
950.38 MiB initial global swap rose to 1,493.50 MiB, a 543.12 MiB increase.
All 96 real base first drafts and 22 actual reviewer-call responses were retained.
Those 22 calls are not 22 completed cases. The interrupted result file still has
zero finalized rows and stale `running`/96-pending fields; the supervisor log is
the stopping evidence. The adapter arm did not run. There is no completed paired
result, final replay proof or measured final adapter gain.

Further training and completion of this comparison are outside the agreed
portfolio-release scope. Historical files remain unchanged. The existing
source review of the 18 new base first drafts is explicitly a raw-draft result,
not supported published coverage or human legal validation.

The registered comparison used identical frozen retrieval, prompts, deterministic
generation settings, unchanged service and fixed `qwen2.5:7b` reviewer. MLX exits
before reviewer residency, and each review unloads the experiment's reviewer to
discard prompt caches. Raw drafts, repair drafts and actual review responses are
retained; no synthetic response substitutes for inference. A swap supervisor
samples every five seconds and stops the owned process group after three samples
above 512 MiB growth.

The first base-generation subprocess loaded the previous generator source before
a telemetry-only change. That exact source is archived as
`diagnostic-comparison/generator-source-initial.py`; later subprocesses record
their generator source hashes. Sampling, prompts, limits and model calls are
identical across those revisions. No application pipeline source changed.

## Reproduction

Existing output directories are protected; use a fresh checkout/data root with
the pinned artifacts and isolated environment to rerun. Do not delete prior runs.

```bash
# Source-reviewed input preparation; run once, before tuning.
uv run python experiments/lora-v3/freeze.py
uv run python experiments/lora-v3/prepare_training.py
uv run python experiments/lora-v3/prepare_contrasts.py

# Example real training and exact saved-weight validation.
PYTHONPATH=src data/experiments/lora/.venv/bin/python \
  -m mevzuat_rag.finetune.train --config experiments/lora-v3/full-lr5e5.json
PYTHONPATH=src data/experiments/lora/.venv/bin/python \
  -m mevzuat_rag.finetune.checkpoint_eval --run data/experiments/lora-v3/full-lr5e5

# Lock the rejected diagnostic candidate before outcomes, then stage inference.
uv run python experiments/lora-v3/prepare_diagnostic.py
python3 experiments/lora-v3/run_comparison.py \
  --root data/experiments/lora-v3/diagnostic-comparison

# Replay a completed arm using only retained actual responses.
uv run python experiments/lora-v2/replay_comparison.py \
  --root data/experiments/lora-v3/diagnostic-comparison --arm base
```

The commands above describe the registered research procedure, not completed
paired evaluation. In particular, the V3 replay command cannot succeed without
a completed result. The research is archived as incomplete; no improved adapter
release or application promotion is claimed.

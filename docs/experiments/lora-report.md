# Local QLoRA experiment: completed, not promoted

Training and paired evaluation ran locally on **8 November 2026**. Final source
review, HTTP reload proof and engineering checks finished on **9 November**.
The adapter is saved and reloadable. **No overall application-quality improvement
was established.** The default remains `qwen2.5:7b`.

## Paired results

Both arms use the same pinned Qwen2.5 1.5B 4-bit weights, frozen retrieval and
answer prompts, greedy decoding, seed 0, 768-token output limit, fixed
qwen2.5:7b reviewer, original publication gate and one bounded repair. Each
completed 64 cases: 18 fresh probes and the unchanged 46-question regression
set. The larger default model's old report is a separate historical reference,
not this experiment's base-model control.

| Final pipeline outcome | Base 1.5B | Adapter |
|---|---:|---:|
| Fresh answerable cases published | 0/14 | 1/14 |
| Regression answerable cases published | 4/41 | 0/41 |
| Fresh out-of-scope probes declined | 4/4 | 4/4 |
| Regression out-of-scope probes declined | 5/5 | 5/5 |
| Published answers with mechanical citation bindings | 4/4 | 1/1 |
| Published evidence passages literally present in source | 4/4 | 1/1 |
| Fresh supported publications, agent source review | 0/14 | 1/14 |
| Regression supported publications, agent source review | 1/41 | 0/41 |

One fresh answerable case, `local-034`, lacks its expected article in full-index
retrieval. Its failure is retained separately. Expected articles were retrieved
for the other 13 fresh answerable cases and all 41 regression cases. Article
presence does not establish that every necessary passage was retrieved.

The adapter's sole publication, `local-026`, followed a rejected first draft and
quoted the exact source on who determines consumer-protection procedures. It is
factually supported, but its English introduction largely delegates explanation
to a Turkish quotation. This is weak evidence of useful English summarization.
Fresh publication was base 0/7 English and 0/7 Turkish, adapter 1/7 English and
0/7 Turkish. Regression publication was base 3/12 English and 1/29 Turkish,
adapter zero in both languages.

## Source review beyond the gate

A separate Codex source-review agent inspected all fresh first drafts and all
published finals. This is **agent review, not human review or independent legal
validation**. Neither the trained generator nor the qwen publication reviewer
served as ground truth. Rubrics, case notes and result hashes are retained in
base review (local research artifact: `docs/experiments/semantic-review-base.json`) and adapter review (local research artifact: `docs/experiments/semantic-review-adapter.json`).

| Fresh first-draft observation | Base | Adapter |
|---|---:|---:|
| Supported substantive assertions | 9/17 assessable | 0/9 substantive |
| Unsupported substantive drafts | 8 | 9 |
| Unnecessary refusals on answerable questions | 0/14 | 6/14 |
| Correct canonical refusals on negative questions | 0/4 | 3/4 |
| Material missing conditions, exceptions or negation | 4/13 assessable | 7/8 assessable |
| Citation/evidence correctness in substantive drafts | 3/18 | 0/9 |

The denominators differ because the adapter produced nine canonical refusals;
the base had one empty repetitive output. Some supported base assertions merely
copy sources and are not useful answers. Requested language choice passed 18/18
in both arms; that does not establish fluency, translation quality or relevance.
Adapter errors include reversing prohibitions on discrimination, paid 112 access,
portability barriers and seizure of usage rights. All six unnecessary adapter
refusals had the expected article in context.

Only `g027` is supported among the base's four published regression answers.
`g022` incorrectly denies processing without explicit consent, ignoring the
source's exceptions. `g038` changes the authorized alternative tax period from
three months to one and misbinds additional citations. `g028` is an incomplete
Turkish source/footnote dump for an English question, with paragraph/source
errors. The fixed gate both rejects supported drafts and accepts incorrect ones.
It was not weakened to improve publication counts.

## Training that actually ran

Hardware was an Apple M5 Pro with **24 GiB unified memory**. MLX-LM 0.32.2 and
MLX 0.32.4 ran in `data/experiments/lora/.venv`, separate from application
dependencies. The model is `mlx-community/Qwen2.5-1.5B-Instruct-4bit`, revision
`8b403126fc14f14cfc99bb4cfa72ecbc129ea677`, with Apache-2.0 model-card licensing.
Weights are also SHA256-pinned. The community card has an origin-metadata
inconsistency; see [primary-source research](mlx-stack-research.md).

The dataset contains **24 train, 8 validation and 18 fresh test examples**, with
both languages, conditions, exceptions, negation, negatives and follow-ups.
Related articles/variants are grouped. All 27 golden target articles are excluded
from training and validation, including distractors. Source correspondence is
checked mechanically; labels received agent review, with human/legal review
fields empty. See [dataset design](dataset.md) and [label review](dataset-source-review.md).

| Run | Updates | Elapsed | Peak MLX allocation | Training swap growth |
|---|---:|---:|---:|---:|
| Bounded pilot | 8 | 23.6 s | 2.85 GB | 0 MiB |
| Full run from base | 72 | 62.3 s | 2.86 GB | 0 MiB |

Both used batch size 1, rank 8 on the last eight layers, scale 16, learning rate
5e-5, seed 17, prompt-masked loss and gradient checkpointing. Only 2.638 million
parameters were trainable. Complete sequences were 887–1,314 tokens, below the
3,072-token limit; silent target truncation is rejected. Full-run median reported
throughput was **60.7 supervised target tokens/s**, not total prompt tokens/s.
Per-step losses/rates remain in the logs. The last training sample loss, 0.0528,
is not a quality score. The pilot adapter reloaded in a new process before full
training; its sampled response was a refusal, so reload proves execution only.

Review caught an incorrect mapping between MLX's *pre-update* validation callback
and its *post-update* saved weights. Each saved checkpoint was therefore reloaded
and evaluated directly on all eight validation examples, without fresh test data:

| Exact saved checkpoint | Validation loss |
|---|---:|
| Update 24 | **1.3871** |
| Update 48 | 1.6403 |
| Update 72 | 1.7277 |

Initial unadapted validation loss was 2.1148. Update 24 was selected solely by
exact validation loss. No test-based tuning, additional search or model promotion
followed the comparison. All checkpoints remain. The selected adapter is
**10,563,230 bytes**, SHA256
`86e0d1a438db88bd596a5bee1faf1db18d2bb7d6d418c76b8284d64c0523afd7`.

## Memory, timing and integration

Two co-resident generator/reviewer evaluation attempts were stopped for sustained
system swapping, including after lowering memory budgets. Their partial artifacts
remain and are excluded from the final comparison. Substantial swap use already
existed before training. Unrelated apps/containers were left alone; no paid API
or compute was used.

The completed comparison stages residency: a real MLX subprocess generates queued
prompts and exits before the 7B reviewer loads. Exact-prompt caches replay actual
responses through the unchanged service and its normal repair/gate logic. All
**128 final answers** reproduced from retained real generations/reviews during
engineering review.

| Execution measure | Base | Adapter |
|---|---:|---:|
| Peak generator MLX allocation across phases | 1.86 GB | 2.25 GB |
| Median summed model-call cost, fresh | 8.10 s | 4.48 s |
| Median summed model-call cost, regression | 12.65 s | 2.28 s |
| Complete staged batch wall time | 762.7 s | 320.9 s |

Summed model-call cost excludes phase waiting and can reuse the measured duration
of an exact cached call. It is **not interactive/browser request latency**.
Shorter refusals contribute to lower adapter cost. Memory is generator-only,
not total machine/reviewer peak. Global swap samples, loading effects and
concurrent workload limit performance claims. No matched-quality speedup is
asserted, and memory budgets are guidelines rather than hard physical caps.

On 9 November the selected adapter also reloaded through the loopback MLX server.
Its actual response to the retained repair prompt matched the staged answer
exactly and passed citation validation; see
HTTP proof (local artifact: `data/experiments/lora/adapter-http-smoke.json`).
The server's `default_model` alias is required to apply its adapter and has a
regression test. Direct MLX inference is proven; this pinned version does not
support built-in Qwen2 GGUF export.

No adapter choice was added to Gradio. The original UI, session/reset logic,
source cards, defaults and publication gate remain unchanged. The default app
was restarted at `http://127.0.0.1:7861`; a real Gradio API question returned a
cited answer and official-source card, then reset successfully. This is API
evidence, not a newly performed browser or adapter-UI check.

## Reproduce and inspect

- [Commands, dependency lock and configs](../../experiments/lora/README.md)
- [Failure audit](failure-audit.md)
- [Training/provenance record](training-record.json)
- [Verified comparison and artifact fingerprints](comparison-report.json)
- Inputs, generations, reviews and logs:
  `data/experiments/lora/{dataset,base-phases,adapter-phases}/`.
- Full final results: `data/experiments/lora/{base,adapter}-results.json`.
- Saved adapter/config: `data/experiments/lora/selected/`.
- Checkpoints and metrics: `data/experiments/lora/{pilot,full}/`.

Final checks: **186 tests passed**, Ruff format/lint passed, wheel build passed,
and container entrypoint shell syntax passed. Training dependencies were not
added to the application lockfile. The dirty checkout was preserved; changes are
experiment files and additive documentation. Nothing was staged, committed,
pushed, deployed or published.

The supported portfolio claim is a reproducible local QLoRA experiment, reloadable
adapter, memory-aware evaluation and honest negative comparison. The tiny grouped
test, known regression questions, model-card ambiguity, small model capacity,
resolved-reference follow-ups and lack of human legal validation prevent broader
claims. Future iteration needs new held-out evidence; these outcomes must not
become tuning labels for the same test claim.

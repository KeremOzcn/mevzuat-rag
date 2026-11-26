# V3 training and selection protocol — before training

The1.5B controlled probes were inadequate. Four-bit greedy passed2/7 mechanical
checks; adding repetition control passed4/7 but retained role errors and wrong
English claims. Full-precision greedy passed0/7, so quantization alone does not
explain the failure. The official4B nonthinking base passed6/7 basic checks with
both greedy and the documented sampling recipe. Sampling changed which actor
answer failed and did not fix canonical refusal. Retain deterministic greedy
seed0,768tokens, original prompts and gate for both final arms.

The fresh18-case holdout and full-index retrieval were frozen before these probes;
none of its model outcomes has been generated or inspected. Existing78 cases are
regression evidence. Validation questions are used only for candidate/decoding and
checkpoint selection, never as new training targets.

Training targets remain the exact24 source-reviewed v2 training targets. Do not
author examples from the observed validation failures. Export two views for every
training case: initial prompt and the original service's repair prompt. The latter
is constructed with a scripted missing-citation draft (positive case) or canonical
refusal (negative case), solely to obtain the service's exact feedback. These
scripted failures are counterfactual training inputs, not actual model responses
or evaluation caches. Both views retain the same reviewed target and source group.
This yields48 model-facing views of24 independent authored examples, not48 new facts.
Validation messages remain the original seven records and are never augmented into
training.

Use one4-update feasibility pilot with real reload, then one48-update full run from
the identical base: one pass over the48 views, batch1, last4 layers, rank4/scale8,
lr1e-5, seed17, gradient checkpointing and prompt masking. Reserve8GiB MLX allocator
guideline/4GiB wired memory, cache256MiB; stop on512MiB swap growth. Save at12/24/36/48.
Record failed attempts as well as successful runs; reject silent target truncation.

Reload all four exact saved checkpoints on the seven validation records. Generate
the same seven actual validation prompts for each, then source-check actors,
conditions, language, relevance and citation meaning separately from mechanical
format checks. The trained generator is not its own judge. Prefer only a checkpoint
that introduces no new unsupported assertion, actor reversal or negation error
relative to its own base and does not lower basic contract compliance. Among those,
select lowest exact validation loss. Canonical negative behavior remains a separate
required diagnostic. If none qualifies, report that failure rather than choosing by
loss alone or tuning on the final holdout.

Freeze selection before the single final paired evaluation. Keep the original7B
application default; any supported experimental improvement is separate from public
readiness or human legal validation. Existing private v1 upload is retained exactly.

## Controlled continuation before final evaluation

The first48-update run completed and every saved checkpoint still failed the
canonical negative validation contract. Later checkpoints also dropped the
amateur-radio no-gain qualification despite lower loss. This blocks treating the
loss winner as a fix. No new final outcomes have been generated.

Run one controlled restart from the identical base with the identical48 views,
rank/layers/seed and one-pass budget, changing only learning rate from1e-5 to5e-5.
Save every8 updates to allow validation selection before semantic regressions.
This tests whether the conservative update strength failed to learn the output
contract. Canonical negative compliance and no new positive source errors are
required before final evaluation, not merely reported after a loss-only choice.

Separately, audit four evidence-absence contrasts from existing training questions,
one per source group. No validation question/fact becomes a training target. If
needed, a final source-reviewed contrastive-data recipe may be tested on validation;
its changes and cost must be separate, never silently replace the control. The
initial21 small-model probes,4B decoding probes and all rejected checkpoints remain.

## Final bounded data-recipe check

The controlled higher-rate run learned exact canonical refusal at updates40/48,
but inspection also found new positive role/condition changes. Source review will
record those decisions; a format fix cannot cancel a factual regression.

The four training-only source-absence contrasts are independently source-reviewed.
Each has six real same-training-split sources, matching its positive partner's
source count; no removed article part is reintroduced. Questions/facts come only
from the original training cases. Two views per contrast yield56 model-facing
views of24 authored questions/28 question-context pairs, with12 negative views.
No validation or test target is added to training. The canonical wording denotes
insufficient supplied context, not absence of an answer in the full corpus.

Test this last recipe from the same base at5e-5, same rank/layers/seed, for one
pass(56updates), saving every7updates. Other architecture/optimizer/decoding
conditions stay fixed. This is a bounded data-recipe comparison, not proof that a
single mechanism caused any gain. Select exclusively on validation under the same
source/nonregression/canonical guards; all final96outcomes remain ungenerated.
Do not launch another tuning recipe after final evaluation.

## Diagnostic evaluation decision — 11 November 2026

All eighteen saved checkpoints across the three recipes failed at least one
promotion guard. No adapter is eligible for application promotion or an improved
release. This is the result of the selection procedure, not an incomplete choice.

The earlier protocol required both guards before final evaluation. The subsequent
decision is an explicit **diagnostic deviation**: measure one rejected candidate
against its identical base to establish whether the remaining error generalizes.
This is an exploratory comparison, not confirmation of an eligible model. Choose
the higher-rate control's update16: five of six strict useful validation answers
versus four for its base, no positive per-case quality regression, but a noncanonical
negative response. Its selection and rejection are locked before either arm's final
outcomes in `data/experiments/lora-v3/diagnostic-comparison/diagnostic-lock.json`.
The runner's `selected` folder name is an interface convention only.

The failure remains visible even if final coverage looks favorable. Neither the
canonical requirement nor publication logic is relaxed. No further tuning follows
this evaluation; these eighteen new questions become regression evidence afterward.

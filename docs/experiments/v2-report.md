# Reviewed-data QLoRA iteration — completed, not promoted

The paired evaluation completed on **10 November 2026**. The experiment is
reproducible and its adapter reloads, but **no overall answering-quality improvement
was established**. Supported coverage increased on known regression cases, while
the genuinely new article-group holdout remained at zero supported publications.
More defective answers passed the fixed gate. The application stays on
`qwen2.5:7b`; v2 is retained locally and is not uploaded or promoted.

The original v1 adapter was separately uploaded **privately**, downloaded from its
exact commit and used for actual inference. See [release proof](huggingface-v1-release.md).
No dataset, base weights, credentials, cache, environment or arbitrary logs were
uploaded. Nothing was staged, committed or pushed to GitHub.

## Paired results

Both arms used the same locally converted official Qwen2.5 1.5B Instruct weights,
frozen retrieval and prompts, greedy decoding, seed 0, maximum 768 output tokens,
fixed qwen2.5:7b reviewer, original 16k review context, citation/evidence checks and
one bounded repair. The original service and all chat pipeline file hashes match
the first experiment. Only answer generation receives the adapter.

“Supported” below requires a published answer whose substantive claims are grounded,
responsive, condition-complete, correctly attributed to their cited sources and
in the requested language. These are **agent source-review judgments, not human
review, independent legal validation or legal accuracy**. Readability is separate.

| Suite | Base published | Adapter published | Base supported | Adapter supported |
|---|---:|---:|---:|---:|
| New final holdout, answerable | 0/12 | 0/12 | 0/12 | 0/12 |
| Old 18-probe regression, answerable | 0/14 | 1/14 | 0/14 | 1/14 |
| Golden 46 regression, answerable | 4/41 | 9/41 | 2/41 | 3/41 |
| All negative probes declined | 11/11 | 11/11 | Not a semantic accuracy score | Not a semantic accuracy score |

All 12 new answerable cases had their exact expected source in context. The known
old-fresh retrieval miss, local-034, remains:13/14 expected articles were retrieved.
All 41 golden expected articles were retrieved. Article presence alone does not
prove that every required paragraph was present.

All 14 publications had mechanically valid citation bindings and literal evidence
passages. Nevertheless, only 2/4 base publications and 4/10 adapter publications met
the full source rubric. Thus the descriptive supported proportion among publications
fell from 50% to 40%; this tiny sample does not establish a population precision rate.
Both arms' **78 final outcomes** replayed exactly from retained actual generations
and reviews, with zero live calls during replay.

The favorable result is four supported known-regression answers instead of two.
The adverse results are no supported new-holdout publications, more defective
publications and worse actor confusion. This does not satisfy the criterion for
uploading v2 as an improved version. Its checkpoint and all negative outcomes remain
available locally. Public release and application promotion are not justified.

## What source review found

Separate source-review agents inspected every raw new-final draft, every new-final
repair and all 14 publications across both arms. Neither the trained generator nor
the fixed publication reviewer was its sole judge. Agents knew the arm identities;
there was no blinded human review or measured inter-rater agreement.

| New-final first-draft observation | Base | Adapter |
|---|---:|---:|
| Fully supported, responsive, complete, cited, requested-language answer | 1/12 answerable | 0/12 answerable |
| Unnecessary canonical refusals | 0/12 | 0/12 |
| Correct canonical negative refusals | 0/2 | 0/2 |
| Unsupported substantive drafts | 9 | 11 |
| No substantive claim to assess | 2 | 0 |
| Material missing conditions | 11/12 answerable | 11/12 answerable |
| Actor-confusion drafts | 3 | 8 |
| Negation-error drafts | 2 | 1 |
| Useful English explanations on answerable probes | 0/6 | 0/6 |

Three drafts in each arm contained only source-supported substantive fragments,
but copied text, missing conditions or wrong semantic citation attribution usually
made those fragments poor answers. The counts above separate nominal support from
useful answering. Follow-ups used frozen resolved references; they did not test live
query rewriting. Neither of the two new follow-ups produced a supported publication.

The adapter correctly answered the old-fresh non-seizability follow-up local-049;
its unnecessary Board wording is noted in the review. Its supported golden answers
were g025, g027 and g029. But g015 falsely denied consent exceptions, g035 made
services rather than providers the taxpayer, and g005 lost the up-to-tenfold rule.
g003 and g038 omitted material requirements/alternatives, while g026 did not answer
the requested grounds and misattributed the URL rule. The base's supported golden
answers were g027 and g035; g018 transferred actors/powers and g039 misbound source
categories to a different cited article.

The fixed reviewer is a separate source of error. For the supported base v2-035
first draft, it returned all semantic booleans true but corrupted its quotation
ending. The unchanged mechanical check correctly rejected that quote. Its later
repair review rejected a draft the source agent judged supported. Other incorrect
answers were approved. Neither the gate nor exact quotation matching is legal
validation. The gate was not weakened.

See base review (local research artifact: `docs/experiments/v2-semantic-review-base.json`),
adapter review (local research artifact: `docs/experiments/v2-semantic-review-adapter.json`) and
[adapter review notes](v2-adapter-source-review.md) for case-level judgments,
response hashes and limitations.

## Data changes and protected evaluation

The [pre-run plan](v2-plan.md) and [failure audit](v2-failure-audit.md) distinguish
observations from hypotheses. V1 had one training topic group, 25% negative examples,
two source-anchored chunks and ambiguous community base/Instruct ancestry.
The new run changed both base provenance and data, so it is not a causal ablation.

V2 contains **24 training records** (22 supported, 2 negatives), **7 validation
records** and **14 new final probes** (12 answerable,2 negative). Training covers
four topic groups across Statutes 5651, 5809 and 6698. Up to six split-allowed chunks
are selected from actual full ranking; no source anchoring was needed in this
freeze. Filtering still differs from unrestricted evaluation retrieval.

Every target has exact supporting spans and offsets, full source IDs/URLs, source
and seed hashes, explicit agent acceptance and empty human/legal review fields.
All 45 labels were separately source-reviewed. Eight source/wording issues were
corrected before freezing, including missing actor spans and the complaint
prerequisite. Review acceptance is bound to the exact reviewed seed hash.

All 27 golden target articles and old-fresh context articles are excluded from
train/validation. Related variants and follow-ups stay grouped. Entire new-final
groups **6698:14–18** and **5809:15–21**, plus old-fresh/adjacent
**5809:31,32,34,47–54**, remain outside gradient updates. Every statute remains
available through RAG. Only train/valid message files enter the MLX dataset directory.
The known 46 and 18 questions are regression sets, never fresh tuning evidence.

The original freeze had a reference marker copied from split-local ordering:
v2-030's evidence was present at marker [2] but its target used marker [1]. This reference
metadata was corrected **before successful training**, while preserving both freeze
versions; inference prompts and contexts were unchanged. The current freeze is
`13107c96f2606f01f6a8de438c621fc0d0dc2936fcbf1812ecca94b831d1ba52`.
No training, checkpoint or hyperparameter changes followed final-output inspection.

## Training actually performed

Base: official `Qwen/Qwen2.5-1.5B-Instruct`, revision
`989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, converted locally with MLX-LM 0.32.2
to affine 4-bit/group 64. The resulting base weight SHA256 is
`5b6abb3e8bbb783216a1a034fe742de5f25a836f3c642910ce327199c51217e7`.
The original conversion's ancestry ambiguity remains disclosed only for v1;
v2 has an auditable official origin. [Primary-source research](huggingface-release-research.md)
records the Apache-2.0 licensing and conversion details.

Apple M5 Pro, 24 GiB unified memory; isolated MLX-LM 0.32.2 / MLX 0.32.4 environment.
Both runs used batch 1, last 8 layers, rank 8/scale 16/dropout 0, Adam lr 5e-5,
seed 17, prompt-masked loss and gradient checkpointing. An initial 3072-token
preflight rejected a 3655-token sequence **before updates**. The fresh pilot/full
runs used 4096 tokens, retaining complete prompts and targets.

| Run | Updates | Elapsed | Peak MLX allocation | Median supervised-target tokens/s | Peak sampled swap growth |
|---|---:|---:|---:|---:|---:|
| Pilot | 8 | 16.7 s | 4.02 GB | 32.6 | 201 MiB |
| Full from base | 48 | 58.2 s | 4.23 GB | 42.6 | 51 MiB |

The pilot adapter reloaded in a separate process for real validation-prompt
inference before the full run. All saved full-run checkpoints reloaded and were
scored on all seven validation examples, without final-test examples:

| Exact saved update | Validation loss |
|---|---:|
| 16 — selected | 1.4393 |
| 32 | 1.5546 |
| 48 | 1.6463 |

The initial unadapted pre-update validation loss was 2.2500. Callback losses were
not naively assigned to later saved weights. The selected adapter SHA256 is
`050854272b260477e6746f73193557330cf8eaabfd1a5faf63e941f970cf3a66`.
Lower loss did not establish better answering.

## Memory and timing scope

Three serial-review attempts were stopped: initial 16k context (+1,647 MiB global
swap), 8k (+9,941 MiB), and a resumed original 16k attempt (+971 MiB). Their partial
outcomes are excluded. Logs showed retained prompt-cache accumulation; reducing
context alone did not solve it. No unrelated app, service, container or lasting
setting was changed.

The completed run generated drafts, exited MLX, called the original fixed reviewer,
and unloaded **only that reviewer after each actual review** to discard retained
caches. Each real response was saved immediately. The original 16k context, review
requests, schema, decoding, citation checks and repair feedback remained unchanged.
The supervisor samples whole-machine swap every 5 seconds and stops its own process group
after three samples more than 512 MiB above its starting level.

Both completed arms had **0 MiB maximum sampled swap growth**. Base generator MLX
peak was 1.87 GB; adapter 2.25 GB. These are generator-only allocator measurements,
not whole-machine/reviewer peaks or hard physical memory caps.

Completed batch wall times were 704.4 s base and 610.0 s adapter. The base reused 78
actual first drafts from a prior 261.8-second generation batch, bound to exact prompts,
model/arm/settings, trace hashes and retained origin records. Consequently these
wall times are **not matched end-to-end latency or evidence of speedup**. Per-case
summed costs include reviewer unload overhead and exclude stage waiting. Machine
state and unrelated workload also limit performance interpretation.

## Artifacts and reproduction

- [Paired report and hashes](v2-comparison-report.json).
- [Training record](v2-training-record.json) and [artifact manifest](v2-artifact-manifest.json).
- [Seed/span source review](v2-dataset-source-review.md).
- [Complete training/conversion commands](../../experiments/lora-v2/README.md).
- Selected weights/config: `data/experiments/lora-v2/selected/`.
- Frozen data/records: `data/experiments/lora-v2/{dataset,*-records.jsonl,evaluation.json}`.
- Actual results, phase traces, swap samples and replay proofs:
  `data/experiments/lora-v2/evaluation-bounded-residency/`.
- Original first experiment and uploaded v1 package remain separate and unchanged.

Replay the complete unchanged service without loading models:

```bash
uv run python experiments/lora-v2/replay_comparison.py \
  --root data/experiments/lora-v2/evaluation-bounded-residency --arm base \
  --cache data/experiments/lora-v2/base-phases/generation-1.jsonl
uv run python experiments/lora-v2/replay_comparison.py \
  --root data/experiments/lora-v2/evaluation-bounded-residency --arm adapter
```

For a fresh real comparison, prepare a fresh root as documented, then use
`python3 experiments/lora-v2/run_comparison.py --root NEW_EVALUATION_ROOT`.
Output paths reject overwrites. No paid model API or compute was used.

Final checks: **212 tests passed**, Ruff format/lint, frozen lock check,
wheel/source build and entrypoint shell syntax passed. Code review found no
remaining material issue in the experiment/upload/replay code. No new browser,
container deployment or adapter-UI integration is claimed. The UI and original
pipeline were preserved by file hashes and existing regression checks.

Small authored samples, concept overlap across article groups, easy training
negatives, a narrow validation group, unknown pretraining contamination, unblinded
agent review, poor English utility and reviewer errors prevent broader reliability
claims. The final questions are now regression evidence for any future experiment;
a further tuning round would require another frozen holdout.

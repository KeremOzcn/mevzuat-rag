# Source-grounded QLoRA dataset

The dataset has **24 training, 8 validation and 18 fresh test examples**. It is
a small behavioral experiment, with size determined by the reviewed source
cases rather than an artificial volume target. All data are local. No legal
rule is intended to be learned as a substitute for retrieved legislation.

## Provenance and review

`experiments/lora/seeds.json` contains the source-authored bilingual questions,
answers and exact span selectors. Codex authored the candidates from the local
official consolidated-text snapshot. A separate agent inspected every target
against its span; see [source review](dataset-source-review.md). Its two wording
refinements were applied before preparation. No teacher-model bulk generation
was used. No human or independent legal review has occurred.

Preparation retrieves among the appropriate split's article group using existing
bge-m3 index vectors. It takes the authored supporting source and the best
distractor in rank order. This is a **source-anchored, two-source training
distribution**, not the application's full-index top-six distribution. The
full ranking and selection method are retained. Evaluation instead freezes
actual full-index retrieval, allowing a test of distribution transfer.

Every record contains question, requested language, source IDs and full context,
target and citation markers, literal supporting spans with offsets, original
official URL, corpus/seed hashes, authoring method, agent-review status and
explicitly empty human/legal-review fields. Unanswerable labels mean the
supplied sources do not establish the answer, not that no law anywhere could.

## Splits and leakage controls

| Split | Statute 5809 article groups | Composition |
|---|---|---|
| Train | MADDE 22–29, right of way | 16 bilingual supported, 6 negatives, 2 follow-ups |
| Validation | MADDE 35, 38, 43, domain/radio administration | 6 bilingual supported, 2 negatives |
| Fresh test | MADDE 31, 32, 34, 47–49, consumer/numbering/continuity | 12 bilingual supported, 4 negatives, 2 follow-ups |

Variants, follow-ups and distractors from an article/group remain within one
split during dataset preparation. All 27 article pairs targeted by the existing
46-question golden set are excluded from both training and validation contexts,
including as distractors. Golden question strings are checked mechanically;
source/topic exclusion and agent inspection reduce paraphrase leakage, but do
not mathematically prove its absence.

The fresh question/target files and their fingerprints were frozen before the
pilot. Test examples are **not exported as MLX training/test input**; only
`train.jsonl` and `valid.jsonl` are given to MLX. The existing golden set is
unchanged and is retained as a separate regression suite, already visible during
failure diagnosis. It is therefore not a fresh blind test.

All statutes remain available to **RAG retrieval** at evaluation/inference time.
Article holdout concerns gradient updates, not access to answer evidence. Base
pretraining contamination is unknown. Shared statute vocabulary, headings,
cross-references and known questions limit independence. With only 18 fresh
cases, no population legal-accuracy claim or statistical significance is made.

## Evaluation fixed before comparison

Both experimental arms use exactly the same frozen full-index contexts, answer
system/user prompts, greedy decoding (temperature 0), seed 0, maximum 768 output
tokens, original fail-closed gate, fixed qwen2.5:7b reviewer and one repair.
The adapter changes answer generation only. Follow-ups receive the same frozen
resolved reference and union of resolved/raw retrieval hits; these test answering
after resolution, not the quality of live query rewriting or browser history.

Report publication coverage, withholding, negative refusals, source/article
bindings, language slices, raw drafts, reviewer errors, component-call latency,
batch wall time and memory. Model residency is staged to avoid sustained swapping
from simultaneously loading MLX and the 7B reviewer. Actual responses are cached
by exact prompt while the unchanged service requests its normal bounded repairs.
Component timing excludes batch waiting and is not interactive browser latency.
Published coverage is not supported-answer accuracy. A separate attributed
agent source inspection assesses semantic claims/qualifications; it is distinct
from the generating model and publication reviewer, but still not human legal
validation. Retain failed and negative outcomes.

## Training decision rule

The feasibility pilot is 8 updates. If it completes without significant swap
growth and a saved adapter reloads for real inference, run **72 updates from the
same base**, batch size 1, rank 8 on the last 8 layers, learning rate 5e-5,
prompt-masked loss, seed 17 and gradient checkpointing. Save at 24/48/72.
Evaluate each exact saved checkpoint on validation data, then select only by
lowest validation loss among those checkpoints; do not use fresh
test results to choose steps or hyperparameters. There is one full run, no search.
The pilot is a feasibility check, not the selected final model.

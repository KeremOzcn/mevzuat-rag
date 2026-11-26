# Fixing the answering experiment — pre-run decisions

The user requested a fix after v2's negative/mixed result. V1, v2, their datasets,
checkpoints, reports and the original private HF revision remain unchanged.
The application UI, default7B model, original prompts, citation checks, review
criteria and bounded-repair logic remain unchanged. No gate relaxation is allowed.

A deterministic validation-only replay already reproduces the failure:

```bash
uv run python experiments/lora-v3/check_validation.py \
  --responses data/experiments/lora-v2/pilot-reload.jsonl --ids v2-021
```

Actual result:0/1, unresolved citations and violation of the150-word instruction.
These checks identify concrete instruction-following failures, not legal accuracy.
The retained response also confuses the responsible actor. Source review is needed
in addition to mechanical checks.

Ranked falsifiable hypotheses, before testing:

1. Missing repetition controls contribute to copied/repeated sources. Holding the
   pinned1.5B model, prompts and greedy decoding fixed, add repetition penalty1.1
   with MLX's explicit20-token context and compare the same seven validation cases.
2. Four-bit quantization/conversion contributes to factual degradation. Compare the
   same official pinned1.5B source weights without quantization, keeping greedy
   decoding and prompts fixed. No new model facts enter training from this probe.
3. The1.5B model is too weak for these source-bound multilingual instructions.
   If neither small-model intervention passes source review, test a pinned official
   nonthinking4B Instruct model using its documented sampling recipe on validation.
   Base/decoding improvements must be separated from any subsequent LoRA effect.

Freeze a genuinely new final holdout before these tuning decisions. Its groups are
5809:61–66 (telecom sanctions/appeals) and5651:EKMADDE4/5 (platform-specific duties).
The source-authored gaming/appeal probes have literal evidence, explicit agent
review and empty human/legal review fields. All previous46+18+14 questions become
regression evidence. Original reserved articles and all prior final groups remain
excluded from updates; all statutes remain available through RAG.

Only validation is used for decoding/model feasibility. Do not evaluate the new
final questions until model/decoding/checkpoint choices are locked. Keep dependencies
isolated and memory bounded. Stop for sustained swap growth; stage residency and
unload only the experiment reviewer after each review as established in v2.

If a stronger base is needed, prove unadapted source-grounded behavior before
training. Use one short pilot plus reload and one bounded low-rate run, rather
than increasing training volume or steps to chase the failed tests. Every exact
saved checkpoint is evaluated on validation. Do not select a loss-only winner
that introduces source/actor/condition regressions relative to its own base.

No quality improvement, new training, HF update or public readiness is represented
by this plan. Only measured results will justify those claims. The existing HF
repository remains private; no dataset or GitHub publication is permitted.

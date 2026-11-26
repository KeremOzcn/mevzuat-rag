# Failure audit before QLoRA

The retained 46-question report is a small regression set. It records 25/41
answerable questions published, 16 withheld, and 5/5 negative probes declined.
All expected articles occur within five retrieval hits. These are mechanical
and model-review outcomes, not independent legal accuracy.

The old artifact retained final responses and rejection reasons but not rejected
drafts. Therefore this audit replayed **all 16 withheld cases** against the same
local snapshot and qwen2.5:7b, recording both drafts and verifier responses in
`data/experiments/lora/audit-replay.json`. All 16 were withheld again. Replay
details are new observations, not reconstructed historical drafts.

| Cases | Observed failure | Interpretation |
|---|---|---|
| g008 | Correct removal/reporting answer rejected twice | Agent source inspection supports a verifier false rejection of the direct MADDE 9(2) paraphrase. |
| g032, g039 | Direct supported English answers rejected | Verifier says unsupported despite a matching prohibition/taxpayer clause. Strong false-rejection candidates. |
| g012 | Broad consent exception | Draft loses the restriction to changes, use and maintenance of the supplied goods/services. Gate rejection is useful. |
| g013 | Adds an intellectual-property procedure | Ancillary claims and restoration conditions are imprecise; more than a citation-format problem. |
| g017, g018 | Review says true but quotes contain unrelated Chinese characters/truncation | Mechanical evidence checks correctly fail. Drafts also omit qualifications/rights, so a fixed quote alone would not establish completeness. |
| g026 | Answers who decides instead of which circumstances; paraphrased evidence | Question relevance, source quotation and completeness failures coexist. |
| g028 | Long bracketed article title | Citation contract rejects malformed brackets; a formatting behavior target. |
| g030, g033 | Device restrictions and debt-related exceptions confused | Incorrect generation, missed qualifications and English translation failures. |
| g010, g031, g041 | Refuses despite retrieved answer | Generation fails to use evidence; attempted repair adds a marker to refusal instead of answering. |
| g034 | Model fabricates/truncates its evidence quotation | Genuine mechanical failure; broad answer also needs scope review. |
| g006 | Broad question retrieves another statute first; repair fails | Benchmark ambiguity and retrieval ranking coexist with malformed initial citation text. The question does not name the intended statute. |

Representative **published** responses also require caution. g003 weakens an
obligation to “may”; g015 lists only some consent exceptions after an overly
broad opening; g019 mistranslates the internal audit duty; g022 omits conditions
on the vital-interest and legitimate-interest grounds; g040 loses the “less
than” relationship at the revenue thresholds. These are source-inspection
findings by Codex, not attributed human legal review. g002, g020 and g029 are
representative short, directly supported responses. Their success does not
establish population-level accuracy.

The historical benchmark has no multi-turn follow-up cases, so follow-up quality
cannot be inferred from it. New frozen probes include resolved-reference turns.

## Chosen target

Train **answer generation only**: concise source-bound claims, precise [n]
markers, conditions, exceptions, negation, bilingual explanations, and canonical
refusal when the supplied evidence is insufficient. Keep legislation in RAG.
The publication gate is unchanged. A fixed qwen2.5:7b reviewer and rewriter are
used for both experimental arms, rather than allowing an adapted generator to
be its own sole judge. Reviewer false rejections remain a known ceiling on
published coverage. Training this adapter cannot be claimed to fix that ceiling.

Dataset targets are source-authored candidates, checked mechanically and reviewed
by agents. No human review or independent legal validation has occurred.

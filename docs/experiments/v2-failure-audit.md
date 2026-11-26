# Failure diagnosis and bounded intervention

This audit uses the retained first experiment's real outputs, its source reviews,
exact-checkpoint losses and frozen-context records. It distinguishes observed
errors from hypotheses; it does not infer causality from a single tiny run.

| Observation from v1 | Component and evidence | Intervention / remaining limit |
|---|---|---|
| Six unnecessary first-draft refusals on 14 answerable probes; all six had expected evidence | Generator: independent agent source review and expected-source flags, not retrieval absence | Reduce negatives from 6/24 to 2/24 and broaden source/task groups. This changes example balance; it is not proof that refusal imbalance caused the failures. |
| Reversed free emergency access, portability prohibition, discrimination and seizure protection | Generator: source-supported negative conditions became positive claims | Use explicit modal/conditional targets and counter-assumption questions, checked against exact spans. No old test question or paraphrase becomes a training target. |
| Provider/Authority/Board responsibilities transferred between actors | Generator: source role comparison; citation binding alone cannot validate meaning | Provider information/retention, authorization and institution/Board targets identify actor, trigger and duty. Review expanded six spans to include their subjects. |
| English publication mostly delegates explanation to Turkish quotation | Generator delivery; language choice alone overstates usefulness | English targets directly explain in English; Turkish source remains in evidence cards. English utility is reviewed separately from nominal language. |
| One right-of-way training group, two anchored sources, new full-index contexts | Generalization hypothesis: narrower training distribution than evaluation | Four training topic groups across three statutes; six ranked split-allowed chunks, with no injection needed. Split-filtered contexts still differ from unrestricted full-index retrieval. |
| Validation loss worsened at exact saved updates 48/72 after winning at 24 | Observed overfitting signal, not legal-quality measurement | Bounded 48-update v2; independently reload 16/32/48 and select using validation only. |
| local-034 lacks its expected article | Retrieval miss; cannot be blamed solely on generator | Preserve as regression, no source injection into final evaluation. New source-missing probes remain failures, with source-bound reference labels instead of invented numeric citations. |
| Supported drafts rejected and incorrect finals approved | Fixed publication reviewer plus mechanical gate: see prior semantic review | Preserve reviewer, original citation checks and bounded repair. Agent source review scores meaning separately; no coverage inflation through weaker rules. |
| Community card disagrees about base/Instruct parent | Provenance ambiguity, not proof of mislabelled weights | New auditable conversion from official pinned Instruct snapshot. Compare adapter with its own identical conversion. This is a multi-change experiment, not an ablation of instruction tuning. |

New label review corrected eight source/target issues before data freezing,
including the Article14 complaint prerequisite. The initial freeze then received
a pre-training metadata correction for one misbound reference marker (the
expected source was present at marker2, not missing);
old freeze artifacts are retained, and inference prompts and contexts did not
change. The 3072-token preflight failed before updates; complete six-context
sequences require 4096. These are recorded failures, not successful training.

The final holdout's entire groups 6698:14–18 and 5809:15–21 are excluded from
train/validation. Old golden reservations and old fresh/adjacent article groups
are also protected. The existing 64 questions are regression evidence. All legal
articles remain visible through retrieval; no claim of unseen-law pretraining or
population independence is made. Two training negatives are easy mismatches,
so hard refusal calibration remains weakly tested. Resolved follow-ups do not
measure live rewriting, and repair-specific demonstrations were not added.

Source review is by agents, not human legal validation. The trained model is not
its own sole judge. Final results must be interpreted against these limits and
are not used for another tuning iteration in this run.

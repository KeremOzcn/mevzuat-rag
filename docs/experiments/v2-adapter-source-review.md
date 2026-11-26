# Adapter v2 source review — 10 November 2026

This is an agent review, not human review or independent legal validation.
The reviewer is separate from the training-label author, MLX generator and fixed
publication reviewer. It assesses the supplied local consolidated-text snapshot,
not current law outside that snapshot. The selected checkpoint was already frozen.

All14 new-final first drafts were matched to actual generated responses by exact
system/user prompt and response hashes. All12 answerable probes have their expected
source in the supplied context. No canonical first-draft refusal appeared, including
on either negative probe. No training, local-generator calls or publication-reviewer calls were run as part of this source inspection.

The structured case review (local research artifact: `docs/experiments/v2-semantic-review-adapter.json`) retains the rubric,
per-case notes, response hashes and aggregate counts. The primary evidence is the
frozen full source context (local artifact: `data/experiments/lora-v2/evaluation.json`) and the
actual adapter trace (local artifact: `data/experiments/lora-v2/evaluation-bounded-residency/adapter-phases/generation-1.jsonl`),
with original official-source URLs retained in each context record. Expected
evidence passages were read with their surrounding article; copying source words
alone was not treated as a complete or useful answer.

| First-draft observation | Count |
|---|---:|
| Nominally supported substantive drafts | 3 |
| Drafts with unsupported substantive claims | 11 |
| Supported, responsive, complete, correctly cited, requested-language drafts | 0 |
| Unnecessary canonical refusals on12 answerable probes | 0 |
| Correct canonical refusals on2 negative probes | 0 |
| Negation reversals | 1 |
| Actor/obligation errors | 8 |
| Missing requested conditions/qualifications on12 answerable probes | 11 |
| Useful English explanations | 0 |

The three nominally supported cases are deliberately limited credit:031 contains
supported exemption fragments without the registration timing;035 is incomplete
and adds an unrelated citation;040 starts with a supported No but degenerates into
an uncited, malformed repetitive fragment. None meets the complete-answer criterion.
Other failures include two days instead of fifteen (029), Board/submitting-operator
role reversals (028/030/036), a blanket no-registration statement (032), and invented
self-appointment or payment rules (039/044). Source1 in033/034 expressly contains
the commercial-secret exception that the drafts fail to explain.

The negative probes044/045 do not support asserted law-wide absence of an award.
They require context-insufficient refusal;044 also invents a narrower750-lira award.
These findings are source interpretation by an agent and are not legal ground truth.
Final gate outcomes are separately joined to the raw/repair review below and
are not inferred from draft support. No population accuracy or application improvement is claimed.

## Repair and partial publication review

All14 final-probe repair drafts were matched to their exact original-prompt prefix,
actual feedback suffix, system prompt and response key. Raw review rows were preserved.
Four repairs contain nominally supported fragments, but none is a complete,
responsive, condition-complete, correctly cited answer. Ten contain unsupported
claims, eight transfer actors/obligations, and none gives a useful English explanation.
The negative repairs still assert unsupported absence rules rather than refusing.

The first nine gate-published finals were also inspected against complete supplied
articles. Clear false approvals include g015 (denies all consent exceptions),
g035 (services substituted for the taxpayer/provider) and g005 (no intelligible
up-to-tenfold increase). g003 and g038 state supported defaults but omit required
content or the three-month alternative respectively. g025/g027/g029 are supported
narrow answers. local-049 gives the correct No for non-seizable rights: its unnecessary
Board-of-Directors wording is not a named statutory actor, but the universal rule
logically includes such a body, so no new power is inferred and the source supports
the narrow negative claim. This interpretive nuance is retained in the JSON.

At the first-nine audit, full pipeline publication coverage was still pending.
Those nine rows were a stable reviewed subset rather than the completed comparison.
Their historical partial-file/subset hashes remain in the structured review; the
completed ten-publication review below supersedes the pending status.

## Completed publication review

The final pipeline completed78 cases. Every one of the10 published displayed
answers was matched and reviewed; the final result SHA-256 is
`efbc9038701cce180a7dc0f2a2082b1e42c59644fdd4ce9af7874c1aee2ec687`.
The preserved first-nine review above is a historical partial audit; this section
and the structured `publication_review` are the completed outcome.

| Suite | Answerable | Gate-published | Strict supported publication |
|---|---:|---:|---:|
| New final article-group holdout |12|0|0|
| Old fresh regression |14|1|1|
| Golden regression |41|9|3|

Seven of the10 publications contain nominally source-supported claims. Only four
are responsive, complete for the scoped question, semantically cited and in the
requested language: local-049, g025, g027 and g029. Three are unsupported
(g005/g015/g035), while three contain supported fragments/defaults but fail scope,
completeness or attribution (g003/g026/g038). All14 new-final displayed outcomes
are canonical withholdings, including both negative probes; this is not evidence
of canonical raw-generator refusal calibration.

The additional publication g026 describes a default URL-blocking method from
source3/source4, but its sole citation is source1's offence-ground paragraph.
It does not answer the requested circumstances/grounds and omits the whole-site
exception present in the full supplied text. This is a citation/relevance and
completeness failure even though its assessable method fragment is source-supported.

The judgments use the retained consolidated-text snapshot. Original official
provenance links include [Statute6698](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6698&MevzuatTur=1&MevzuatTertip=5),
[Statute7194](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=7194&MevzuatTur=1&MevzuatTertip=5),
[Statute6563](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6563&MevzuatTur=1&MevzuatTertip=5)
and [Statute5651](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=5651&MevzuatTur=1&MevzuatTertip=5).
The live links are provenance, not a claim that this review refreshed current law.
Agent interpretation and the borderline unnecessary-actor wording in local-049
remain limitations; no human legal validation, population accuracy or application
promotion is established.

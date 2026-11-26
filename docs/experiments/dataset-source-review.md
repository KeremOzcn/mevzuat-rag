# Dataset source review

Reviewed on 8 November 2026 by a Codex research agent against the local
official-text snapshot. This is an **agent source-correspondence and semantic
review**, not human review, independent legal validation, or a finding that
the downloaded text is continuously current. No model responses or training
results were used to select the conclusions below.

## Materials and procedure

Reviewed all entries in seeds.json (local artifact: `experiments/lora/seeds.json`):
17 bilingual positive seeds, 12 negative seeds, and four follow-up seeds.
Expanding the bilingual positives yields 50 intended records: 24 training,
eight validation, and 18 fresh-test records. The reviewed seed file's SHA-256
was `cfb3d13ffba35edd88107aaceee1f12c9c5c79aef2faab334a045bae95a25928`.
If seeds change, this hash identifies the reviewed version and any subsequent
corrections must be checked separately.

For each positive and follow-up, the agent selected the specified article
and part in `data/chunks/5809.jsonl`, located the start and end strings, and
read the complete supporting span and surrounding article. All **21 selectors
matched nonempty exact spans**. The agent compared English and Turkish
claims with those spans, including actors, conditions, exceptions, deadlines,
and negation. Span occurrence is a mechanical fact; semantic support is the
agent's reading of the text.

The source URL carried by these chunks is the
[official Statute 5809 text](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=5809&MevzuatTur=1&MevzuatTertip=5).
The local snapshot, rather than a fresh download of that page, was reviewed.
See the dataset manifest for corpus hashes and retrieval provenance.

## Positive claims

| Article | Split | Review finding |
|---|---|---|
| 22 | Train | Both targets preserve the electronic-communications purpose, public/private property, listed work and statutory limitation. The targets summarize rather than exhaust every possible analogous purpose. |
| 23 | Train | Both preserve no permanent damage, no continuing disruption, technical feasibility, absence of alternatives, proportionate cost and reasonable/justified-ground reservation. The question concerns conditional acceptance; omission of paragraph 2's separate procedure is appropriate to that question. |
| 24 | Train | Both preserve existing network, Authority-imposed sharing/co-location obligation and priority. They do not turn priority into an unconditional sharing right. |
| 25 | Train | Both preserve freedom of agreement, compliance with legislation/Authority rules and the Civil Code reservation. |
| 26 | Train | Both preserve protection of trees/environment, the heritage-law reservation and the sixty-day permit-application determination period. They do not promise automatic permission after sixty days. |
| 27 | Train | Both distinguish the right-of-way user's compensation for necessary public-service protection measures from the operator bearing all work costs. |
| 28(3) | Train | Both preserve the provider's additional damage outside exercise of the right and the maximum one-month compensation period. No unsupported starting date is invented. |
| 29 | Train | Both preserve transfer of authorization, unchanged agreement terms, continuity purpose and the provider's ability to assert otherwise. |
| 35 | Validation | Both follow the snapshot's actor, `Başkanlık`. English `Presidency` is literal but institutionally ambiguous; prefer `the body named Başkanlık in the source` or retain `(Başkanlık)`. Do not infer an expanded institution name from this snippet. |
| 38 | Validation | Both preserve Authority responsibility, Ministry coordination and the international-planning/criteria qualification. |
| 43 | Validation | English preserves voluntary national/international amateur-radio activity without material/personal/political gain and the Directorate's rules/fees. Turkish preserves purpose, voluntary effort, prohibited gain and rules/fees, but omits national/international amateur activity; restoring that phrase would improve bilingual completeness. |
| 47 | Fresh test | Both preserve similarly situated consumers/end users, equal terms and non-discrimination. |
| 48 | Fresh test | Both preserve Authority responsibility and rights/interests plus equal-access purpose. |
| 49(2) | Fresh test | Both preserve informing without a request, service-choice/contract formation contexts and the good-faith disclosure qualification. |
| 31(4), part 2 | Fresh test | Both preserve payphone inclusion, publicly available telephone services, free 112/Authority-designated emergency access and the competent emergency organization. The question does not ask for the separate location-reporting duty. |
| 32(5), part 2 | Fresh test | Both preserve directly passed subscriber charges and the prohibition on charges obstructing access to portability. They do not claim all portability must be free. |
| 34(3) | Fresh test | Both preserve disruptive-interference prohibition and the court/Authority/Ministry/other competent-body decision exception under applicable legislation. |

No contradictory positive answer was identified in this review. The two
translation/completeness refinements above are advisable before dataset freeze.
This does not establish general legal accuracy or remove the need for human
review before consequential use.

## Follow-ups

| Article and language | Review finding |
|---|---|
| 25, English, train | The prior exchange establishes the agreement parties. The follow-up and resolution concern notification on Authority request; the target preserves request, agreement/annexes/amendments and related records. |
| 28(2), Turkish, train | The prior exchange identifies the provider and Article 28. The target preserves the restriction while exercising those rights and both endangered activities and network damage. |
| 34(1), English, fresh test | The prior exchange explicitly names continuity and usage rights. The target preserves non-seizure of subscriber/user frequency, number, line/domain-name rights and operators' authorizations. |
| 49(2), Turkish, fresh test | The prior exchange concerns information for a subscription decision. The target preserves disclosure without request and the good-faith qualification. |

Follow-up histories are manually authored seed context. They have not
themselves been published by the application's citation gate. Evaluation must
state whether it supplies these histories/resolutions or actually exercises
automatic reference resolution; these are different claims of capability.

## Negative answerability

All negative questions ask for rules, amounts or penalties absent from the
reviewed source spans. They cover right-of-way fixed rents/euro rates,
tree-related prison terms or per-tree compensation, labor wages/hours,
current certificate/domain-name prices, universal delay compensation and
mandatory current retail tariffs. Nearby provisions can name fees or legal
frameworks without providing the requested numeric value.

A canonical insufficient-corpus refusal is therefore defensible **for a
supplied context containing no such answer**. It is not evidence that another
statute, secondary rule, fee schedule or a later source cannot establish one.
Questions worded `Does the statute specify ...?` could invite a qualified
negative explanation; the experiment deliberately tests abstention when
provided evidence is insufficient, rather than a statute-wide absence proof.
Before freezing prepared records, inspect their actual retrieved context:
seed-only review cannot certify a negative against unseen context.

## Golden-set and split leakage

The agent compared all authored questions and follow-ups with the 46 existing
golden questions. No direct paraphrase of a golden question was identified.
The new cases concern different specific obligations, not merely rewritten
commercial-message, personal-data, hosting, device-identity or tax questions.
All selected positive/follow-up articles are distinct from the golden target
articles. Train/validation use Statute 5809 Articles 22–29, 35, 38 and 43;
the golden 5809 targets are Articles 55, 57 and Temporary Article 5.

The proposed topic grouping is meaningful but small: all right-of-way variants
are training; radio/domain administration is validation; consumer rights,
numbering and continuity are fresh test. Positive target articles do not
cross these splits. Related broad telecommunications concepts and ordinary
answering patterns remain shared. A single topic cluster per split cannot
establish robust generalization to other statutes or real legal queries.

The final export must also enforce that **distractor context**, not just the
target article, respects article separation and excludes golden target
articles from training/validation. The live RAG index may still contain all
five statutes, including fresh-test/golden material, at inference time. This
is an open-evidence answering experiment: held-out questions and labels do
not imply held-out retrieval knowledge. Exact question matching is only a
mechanical safeguard; the paraphrase assessment above remains agent review.

The source chunks sometimes end with the next article's heading. In the
reviewed selected chunks these headings introduce adjacent material, rather
than a held-out substantive rule. They are still extraction artifacts and
should not be treated as evidence for a claim. The strict supporting spans
avoid those trailing headings.

Freeze prepared fresh-test JSONL and its hash before training or tuning,
retain this review's status as `agent_review`, and leave human/legal reviewer
fields unset. Do not update training or checkpoint choices after observing
fresh-test outputs without declaring that set reused and creating a new test.

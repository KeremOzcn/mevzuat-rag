# V3 final holdout: source authoring and author check

Date:10 November2026. Author/checker: Codex source-authoring agent. This is
**agent-authored and author-source-checked**, not human review, legal validation
or independent approval. A separate parent-agent review remains pending before
freezing or training. No new model outputs, training data or model calls were used
to author these labels; only the primary local statute snapshot and protected
question files were inspected.

Authored file: `experiments/lora-v3/final-seeds.json`, SHA-256
`2d2bcebc391d0cbc1a936b9551dfdd65f8612540e39dc7fb3832300762ed38e0`.

## Primary source identity

| Local primary-source snapshot | SHA-256 | Official provenance |
|---|---|---|
| `data/chunks/5809.jsonl` | `cded49480c40e2cfb1d36b1dc1244cc514bff6b6999958f08cb83087e8ca54a8` | [Statute5809](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=5809&MevzuatTur=1&MevzuatTertip=5) |
| `data/chunks/5651.jsonl` | `23901a7f51db907dc13a00a27e87ab144b075a65ed4300c3dd92e24b567f9665` | [Statute5651](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=5651&MevzuatTur=1&MevzuatTertip=5) |

The live links identify provenance; the exact retained text/hash is the reviewed
source, not a claim that current law was refreshed. Every positive record retains
the actual source ID/URL, a literal contiguous supporting quote and zero-based
`start`/`end` offsets (end exclusive). All16 positive spans were checked by slicing
the named chunk. `[E]` is an unbound source placeholder: preparation must bind it
to the actual retrieved marker, never assume source1. The two negatives contain
no target, source ID or fabricated evidence span; canonical refusal is assigned
only on export after checking the supplied context.

## Cases and author checks

There are18 records: seven bilingual source-concept pairs, two single resolved
follow-ups and two hard negative probes. The original20 count was corrected by
the parent; no examples were added to meet an arbitrary volume target.

| IDs | Source | Author-source check |
|---|---|---|
|001–002|5809 MADDE61|Thirty days runs from notification, payment goes to Authority accounts, and unpaid collection by the relevant tax office requires Authority notification under Statute6183.|
|003–004|5809 MADDE62|Expediency-review prohibition is expressly during administrative oversight of the Authority. The same paragraph allows administrative-sanction challenges in the competent administrative court; no statement is made that courts may conduct expediency review.|
|005–006|5651 EK MADDE5(1)|Default restriction and the conditional highest-age-rating exception are both retained; permission is not unconditional.|
|007–008|5651 EK MADDE5(2)|Foreign-based platform, daily access **from Turkey exceeding**100,000, local natural/legal-person representative and notification to Authority are retained. Neither an at-least threshold nor unique-user counting is invented.|
|009–010|5651 EK MADDE5(3)|Account-setting control and parental permission/approval for paid transactions are both included, within clear/understandable/usable parental-control tools.|
|011–012|5651 EK MADDE5(4)|Information is due immediately and within the Authority-set period, which cannot exceed fifteen days. Fifteen days is not an unconditional waiting entitlement.|
|013–014|5651 EK MADDE5(7)|Fulfilling the notified obligation leads to collection of one quarter of the imposed fines, automatic loss of effect of judicial bandwidth decisions, and Authority notice to end the intervention. No refund of amounts already collected or general cancellation of fines is invented.|
|015|5809 MADDE61 follow-up|History/resolved query retain the thirty-day payment context; tax-office collection still depends on Authority notification.|
|016|5651 EK MADDE5(7) follow-up|Automatic loss of effect is distinguished from the Authority notice needed to end physical bandwidth intervention. No separate judicial cancellation is invented.|
|017|Gaming-platform negative|Parental controls for paid transactions do not establish a forty-eight-hour refund remedy. The probe concerns a transaction bypassing parental permission, not a general online-purchase withdrawal period.|
|018|Telecom-sanction negative|Priority treatment of lawsuits does not establish a mandatory numerical court-decision deadline; the thirty-day fine-payment rule is not transferred to a court.|

## Exact-span and interpretation caveats

The contiguous EK MADDE5(2) source is interrupted by PDF footnote64 before
`Kuruma bildirmekle yükümlüdür`. Its exact quote retains that layout/footnote;
target facts come from the main paragraph, not from the annotation. PDF spacing
such as `talep edi len` is retained in the quoted evidence, while targets use
normal readable language. Offsets refer to the original text without normalization.

The quarter-fine rule says **one quarter is collected**. It does not specify
refund of previously collected money. `Hâkim kararları kendiliğinden hükümsüz kalır`
is scoped to the judicial bandwidth decisions in this paragraph, not every court
ruling. The Authority's subsequent notice is not rephrased as a prerequisite to
automatic loss of judicial effect. These distinctions should be checked again
by the independent reviewer before freeze.

## Protected-question and split audit

The author inspected the actual46 golden questions,18 old fresh questions and14
v2 final questions, including their resolved follow-ups. Normalized exact-question
matching found zero duplicates. Semantic source/topic inspection found no reused
question or paraphrase: fine payment/collection differs from who imposes penalties;
the administrative-oversight rule differs from data-controller complaint routes;
parental-control bypass refund timing differs from the old general withdrawal-period
questions. This is an attributed agent assessment, not a proof of semantic independence.

Protected input hashes:

- `src/mevzuat_rag/eval/golden_set.json`: `6aec01ab99052838440e21fea8e68e0b1d9071c5ce439965e534b470d2a10eb3`.
- `data/experiments/lora/dataset/test-records.jsonl`: `75c8eb37e95b523055cba1ec3cc8288732332d7ea9810ceaf037fd68b9bba0ca`.
- `data/experiments/lora-v2/test-records.jsonl`: `19d2a01ab83d74be28449f3c2acba3fbb26d031b8143bb9852f4066065b35231`.

All5809 articles61–66 and5651 EK MADDE4/5 must stay out of v3 train and validation,
including distractors, related variants and follow-ups. The two final groups are
`telecom-sanction-appeal` and `gaming-platform`; variants remain together. Both
statutes remain available through RAG. Some of these articles appeared as
*distractors* in earlier frozen retrieval contexts, so this is a new-question/
held-out-update design, not unseen-law or pretraining-independence evidence.
The prepared full-index holdout must be frozen before tuning; no output inspection
or score-based revision of this set has occurred in this authoring task.

## Independent parent-agent source review before freeze

All18 records were separately compared with their actual named source chunks and
literal spans. Targets preserve the thirty-day trigger, limited administrative
oversight scope, highest-age exception, strict greater-than access threshold,
parental-control duties, immediate/Authority-set fifteen-day ceiling and scoped
quarter-fine/automatic judicial-effect rule. No corrections were required.
Both negatives lack the requested remedy/deadline in their source groups; export
still freezes full-index context without source injection. This is separate agent
review, not human/legal validation. Accepted seed SHA-256: `2d2bcebc391d0cbc1a936b9551dfdd65f8612540e39dc7fb3832300762ed38e0`.

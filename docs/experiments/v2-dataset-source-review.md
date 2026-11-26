# Second-experiment dataset source review

Review date: 9 November 2026. Reviewer: Codex research agent, separate from
the source-label author. This is **agent source review**, not human review,
independent legal validation, or an assessment of current law outside the local
consolidated-text snapshot.

Reviewed input: `experiments/lora-v2/seeds.json`, SHA-256
`6f59b36389883458875fdeedf1a34a95d67d716e42996ebcc65e8540cb97000a`.
This final review includes reinspection of eight corrections requested on the
initial seed SHA-256
`693be8e8e9e6be183adc45c0175b2135d92f50ef58d3cef207a28b6e718e38b7`.
There are 45 records: 24 train, 7 validation, 14 final-test records. Every
answerable target was compared individually with its literal quoted span and
the surrounding article in `data/chunks/{law}.jsonl`. All 40 current quoted
spans occur exactly in their named source chunks. The five negatives have no
authored target in the seed file; acceptance below concerns their no-support
label and intended source group. Export must separately check the canonical
refusal target and actual assembled context.

Source-file SHA-256 values:

- 5651: `23901a7f51db907dc13a00a27e87ab144b075a65ed4300c3dd92e24b567f9665`.
- 5809: `cded49480c40e2cfb1d36b1dc1244cc514bff6b6999958f08cb83087e8ca54a8`.
- 6698: `99e713379e1123bd0809f2085ae3938c22bddd6a6d48b11f7738ce09cd15e815`.

## Per-record decisions

`accepted` means the target preserves the relevant source meaning for the
question as scoped. `correction` means the target or its selected supporting
span needs the change described before export. Citation placeholder `[E]`
must still be bound mechanically to its actual source position.

| ID | Verdict | Notes |
|---|---|---|
| v2-001 | accepted | 5651:3: all three provider types, own internet environment, user accessibility, currency and regulation qualifier retained. |
| v2-002 | accepted | English explains the same duty and all three actors; no unsupported implementation requirement. |
| v2-003 | accepted | 5651:4: default non-responsibility and conjunctive adoption/intended-access exception both retained. |
| v2-004 | accepted | English preserves the default, exception and general-provisions qualification without reversing negation. |
| v2-005 | accepted | Target is faithful to 5651:6; corrected exact support now includes the access-provider actor lead and the traffic-information duty. |
| v2-006 | accepted | English correctly gives inclusive six-month/two-year bounds and accuracy/integrity/confidentiality; corrected support includes the access-provider actor. |
| v2-007 | accepted | 5809:9: no-allocation notification route versus allocation usage-right route remains conditional. |
| v2-008 | accepted | English retains both authorization branches and Authority procedures without turning a usage right into mere notification. |
| v2-009 | accepted | 5809:10: Authority may grant temporary permission to applicant natural/legal persons, not a mandatory grant. |
| v2-010 | accepted | English preserves discretion, trial/demonstration purpose, applicants and Authority rule-setting. |
| v2-011 | accepted | 5809:24: existing network on the property and a prior Authority sharing obligation remain prerequisites. |
| v2-012 | accepted | English retains both prerequisites and priority for co-location/facility sharing. |
| v2-013 | accepted | 5809:25: operator/provider freedom remains limited by legislation, Authority regulations and Civil Code provisions. |
| v2-014 | accepted | English preserves both actors and statutory qualifications; no unrestricted freedom claim. |
| v2-015 | accepted | 6698:19: Authority consists of Board and Presidency; Board makes decisions. |
| v2-016 | accepted | English distinguishes Authority, Board and Presidency correctly. |
| v2-017 | accepted | Meaning matches 6698:20, including need and remit; corrected exact support identifies these as Authority duties. |
| v2-018 | accepted | English retains need, remit and all four partner categories; corrected support includes the Authority-duty lead. |
| v2-019 | accepted | Answer correctly names the Board under 6698:22; corrected exact support includes the Board-duty lead. |
| v2-020 | accepted | English actor and adequate-measures duty are correct; corrected support includes the Board-duty lead. |
| v2-021 | accepted | 5809:35 names the Presidency as determining the allocator and management rules; it does not conflate allocator selection with allocation itself. |
| v2-022 | accepted | English preserves the Presidency's two determination functions. |
| v2-023 | accepted | 5809:38: Authority acts in coordination with Ministry, within international planning and criteria. |
| v2-024 | accepted | English includes planning, allocation, international coordination and registration with the correct actors. |
| v2-025 | accepted | 5809:43: own will/effort, training purpose, no gain, national/international activity, Directorate principles/fees retained. |
| v2-026 | accepted | English explains the same eligibility and administrative conditions; does not invent a fee amount. |
| v2-027 | accepted | Corrected target and exact support retain Article14(2)'s Article13 exhaustion prerequisite, all three complaint triggers and both deadlines. |
| v2-028 | accepted | Corrected English target retains the exhaustion prerequisite, all three triggers, thirty days from learning the response and the sixty-day absolute limit. |
| v2-029 | accepted | 6698:15(3): controller, fifteen days, state-secret exception and necessary on-site access all retained. |
| v2-030 | accepted | English retains controller/Board roles, time limit, exception and inspection duty. |
| v2-031 | accepted | 6698:16: pre-processing registration plus Board-created exceptions based on objective criteria, rather than an absolute duty. |
| v2-032 | accepted | English retains timing and discretionary exemptions, including examples of criteria. |
| v2-033 | accepted | 5809:18: public agreements rule and commercial-secret exception retained. |
| v2-034 | accepted | English concisely explains the same exception without exposing commercial secrets. |
| v2-035 | accepted | 5809:19: only operators assigned the offer duty, Authority approval, three months from imposition. |
| v2-036 | accepted | English retains all three restrictions and the deadline's starting event. |
| v2-037 | accepted | Follow-up resolves to 6698:19; answer correctly selects Board, not Presidency. |
| v2-038 | accepted | Follow-up resolves to 5651:4; target retains default and conjunctive exception. Mixed-language history is artificial but does not change source support. |
| v2-039 | accepted | Follow-up resolves to 5809:18; commercial secrets remain excluded. |
| v2-040 | accepted | 6698:14(2): correct negation and exhaustion prerequisite; no direct complaint before exhausting the Article13 route. |
| v2-041 | accepted | Telecom authorization Articles9–10 do not support a passport-appointment guarantee. Canonical no-support refusal is appropriate. Easy unrelated negative; limited realism. |
| v2-042 | accepted | Authority institutional-role Articles19–22 do not establish tomorrow's weather. Canonical no-support refusal is appropriate. Easy unrelated negative; limited realism. |
| v2-043 | accepted | Radio/domain administration Articles35,38,43 do not establish a universal minimum salary. No-support label is appropriate. |
| v2-044 | accepted | Complaint/registry Articles14–18 do not guarantee a universal 750-lira complainant award. Article14 preserves general damages rights, and Article18 contains penalties; neither establishes this fixed award. |
| v2-045 | accepted | Access Articles15–21 regulate providers, sharing, agreements and tariffs; they do not guarantee every customer a 900-lira monthly payment. No-support label is appropriate. |

Final result: 45 accepted, 0 pending corrections, 0 rejected. The initial
review requested six actor-span expansions and two complaint-prerequisite
completeness corrections; all eight were reinspected in the final seed above.
The actor-span changes make the selected literal evidence sufficient for the
claims; the original full articles already supported the correct actors.

## Regression and split audit

I read all 46 golden questions and the existing first-experiment seeds,
including their 18 fresh-test questions, negative probes and follow-ups.
None of these new questions was identified as a paraphrase of those protected
questions. The new negative probes reuse a generic unsupported-number pattern
but change both the statutory subject and requested entitlement; they are not
number-swapped versions of the old number-portability questions. This semantic
assessment is an agent judgment, not a mathematical guarantee of independence.

No new train/validation source article is one of the golden articles or old
fresh-test consumer/numbering articles. The train examples use 5651:3,4,6;
5809:9,10,24,25; and 6698:19,20,22. Validation uses 5809:35,38,43. The new
final answerable examples use 6698:14,15,16 and 5809:18,19. All bilingual
variants and follow-ups of each concept remain in the same split. The planned
wider final source exclusions, 6698:14–18 and 5809:15–21, must also hold for
retrieved **distractor contexts**, not merely the selected support article.
That requires an export-time assertion on the actual assembled contexts.

These are held-out article facts, not wholly unseen vocabulary or legal
institutions. The Authority/Board distinction recurs across splits. Training
Article5809:24 also mentions co-location/sharing, while held-out Article5809:17
regulates those obligations; the actual final questions concern the public
agreement exception and reference-offer submission deadline, not Article17's
sharing conditions. Report this conceptual overlap instead of claiming complete
domain independence. The intended test articles remain visible through RAG at
evaluation time, as required for evidence-grounded answering.

No final model outputs or test scores were inspected for this label review.
Freeze the corrected seed/content hashes before the pilot, retain this audit,
and do not tune from final-test outcomes.

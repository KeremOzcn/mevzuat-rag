# V3 training contrast source review

Review date: 11 November 2026. Reviewer: Codex source-review agent, separate
from the contrast proposer. This is agent source review, not human review or
independent legal validation. Human review: `null`. Legal validation: `null`.

Reviewed input: `data/experiments/lora-v3/contrast-candidates.json`, SHA-256
`c1d6e4f6b95f50203778b10d3cf23b94060512f8d5d73a23ea419b1c78ea067e`.

All four labels are accepted **for the full unchanged questions and the exact
remaining contexts reviewed here**. The positive answers remain present in the
corpus. Acceptance means only that these supplied contexts do not establish the
requested answer; it does not mean the legal answer is unknowable, that the
corpus lacks it, or that no such duty exists in law. No new validation/final
questions, model outputs or training logs were inspected for these decisions.

## Decisions

| ID | Verdict | Semantic rationale |
|---|---|---|
| v2-002-evidence-absent | accepted | No remaining source establishes the identifying-information duty in 5651 Article3: its three provider actors, public location/accessibility or currency. Traffic-information retention and supplying documents to an authority are different duties. |
| v2-007-evidence-absent | accepted | The remaining temporary trial/demonstration permission is not Article9's general authorization rule depending on resource allocation. Neither the notification-only branch nor the usage-right prerequisite can be recovered from the retained context. |
| v2-012-evidence-absent | accepted | The retained right-of-way contractual-freedom provision does not establish the priority for co-location/facility sharing or its existing-network/imposed-obligation trigger. Resource-allocation authorization and data-protection governance do not fill that gap. |
| v2-015-evidence-absent | accepted | Board powers and Authority duties are partially relevant, but do not identify the Authority's complete institutional composition or formally designate its decision-making organ. The exact compound question remains unsupported; this is not a valid negative for questions directly about the retained Board powers. |

## Every remaining source inspected

### v2-002-evidence-absent

Question: Under 5651 Article3, who must keep identifying information available,
where and in what state? Removed article: all supplied parts of 5651 MADDE3.

| Remaining chunk | Assessment against this question |
|---|---|
| `5651:madde-6:1` | Regulates access providers' blocking, traffic-information retention/integrity/confidentiality, closure notifications and delivery of traffic records. It names one relevant provider class, but does not state a public identifying-information duty for content, hosting and access providers. |
| `6698:madde-22:1` | Lists data-protection Board functions, including registry and regulatory powers. It does not establish internet providers' identifying details, website display, user accessibility or keeping those details current under 5651 Article3. |
| `5809:madde-25:1` | Requires operators to provide right-of-way agreements and related information to the Authority when requested. Providing documents to an authority is not public display of identifying details on a provider's own internet environment. |
| `6698:madde-19:1` | Describes the data-protection Authority's legal status, affiliation, location and organs. These institutional facts do not answer the provider-identification question. |
| `5651:madde-6:2` | Addresses absence of proactive content-monitoring duties and sanctions for other access-provider duties. It supplies no identifying-information display, accessibility or currency requirement. |

The nearby traffic-information and information-delivery duties must not be
substituted for the removed public-identification duty. There is no alternate
support for the requested rule in this exact remaining set.

### v2-007-evidence-absent

Question: How does the need for resource allocation change authorization under
5809 MADDE9? Removed article: all supplied parts of 5809 MADDE9, including both
parts that occurred in the original six-source context.

| Remaining chunk | Assessment against this question |
|---|---|
| `5651:madde-6:2` | Access providers' monitoring-duty exception and sanctions do not establish electronic-communications authorization or resource-dependent usage rights. |
| `5809:madde-10:1` | Allows temporary permission for trial or demonstration to applicants wishing to provide services or operate networks/infrastructure. This is genuine topical overlap, but a separate permission regime; it does not supply Article9's allocation-needed versus allocation-not-needed branches. |
| `6698:madde-22:1` | Data-protection Board powers do not define telecom authorization or allocation prerequisites. |
| `5651:madde-6:1` | Access-provider blocking, retention and notification obligations are not the telecom authorization rule sought. |

It would be incorrect to infer that Article10 trial permission is a substitute
for the removed general authorization rule, or that failure to show a usage-right
rule establishes that no usage right is needed. The canonical insufficient-evidence
label is appropriate for this exact question/context.

### v2-012-evidence-absent

Question: When does 5809 Article24 prioritize co-location and facility sharing?
Removed article: all supplied parts of 5809 MADDE24.

| Remaining chunk | Assessment against this question |
|---|---|
| `6698:madde-22:1` | Data-protection Board functions do not establish telecom co-location or facility-sharing priority. |
| `5809:madde-9:2` | Covers limiting usage-right numbers, authorization policies, Ministry/Authority roles and auctions for scarce resources. It does not give Article24's property/existing-network/sharing-obligation priority trigger. |
| `6698:madde-19:1` | The data-protection Authority's institutional composition and status do not establish the requested priority. |
| `5809:madde-9:1` | General telecom notification/usage-right authorization, resource-allocation branches and a usage-right timing rule do not address co-location/facility-sharing priority. |
| `5809:madde-25:1` | Right-of-way agreements may be freely concluded subject to legislation, Authority rules and the Civil Code; operators provide documentation on request. This is adjacent subject matter, but contains neither the requested priority nor the conditions establishing it. A cross-reference to another statute is not that statute's unstated content. |

The remaining right-of-way context is deliberately harder than an unrelated
weather or passport distractor. Nevertheless, it does not establish the requested
Article24 condition, so the contrast does not require an unnecessary refusal.

### v2-015-evidence-absent

Question: Under 6698 MADDE19, what components constitute the Authority and which
is its decision-making body? Removed article: all supplied parts of 6698 MADDE19.

| Remaining chunk | Assessment against this question |
|---|---|
| `6698:madde-22:1` | Lists the Board's functions, including deciding complaints, approving plans/budgets and making regulatory or sanction decisions. This shows real decision powers and mentions the Authority, but does not state that the Authority consists of the Board and Presidency or formally identify its decision-making organ. |
| `6698:madde-20:1` | Lists Authority duties and ends with a heading introducing the Board. A heading and a list of duties do not establish the complete institutional composition or formal organ designation. |
| `5651:madde-4:1` | Content-provider responsibility for its own and linked content, plus annotations about other provider provisions, concerns a different statutory role and does not identify the data-protection Authority's organs. |
| `5809:madde-9:4` | Governs telecom over-the-top service providers' authorization and local representation. Its Authority/representative terminology must not be transferred into 6698's institutional composition. |
| `5651:madde-6:2` | Access-provider monitoring duties and sanctions do not establish 6698's Authority composition. References to a President or Authority in another statutory system cannot supply the missing governance definition. |

This is the closest partial-overlap case. The contrast is accepted because the
full unchanged question asks for the formal structure and decision-making organ,
not merely an example of a Board decision. If the question were changed to who
decides complaints, approves the strategic plan, or exercises a named Article22
power, that context would support an answer and this negative label must be
rejected. Do not generalize this acceptance into a rule to refuse whenever
Article19's heading is absent; sufficiency depends on all provided source text.

## Mechanical provenance and scope checks

The four source parents are in the existing 24-record training set at
`data/experiments/lora-v2/train-records.jsonl`, SHA-256
`138d4f5805c9db1ea8b0f84cb222e00376d57cce57f167f9cea7728d07d3cad2`.
The exact question and group match each named parent. Every candidate context
matches its original six-source context after filtering out **all chunks with the
removed statute/article pair**, with retained order and text unchanged. The
resulting context counts are5,4,5,5; the Article9 parent had two parts removed.
No alternate part of a removed article remains in any candidate context.

All19 retained source occurrences were compared byte-for-byte with their named
primary chunk and original official URL. Source snapshot hashes:

| Snapshot | SHA-256 | Official provenance |
|---|---|---|
| `data/chunks/5651.jsonl` | `23901a7f51db907dc13a00a27e87ab144b075a65ed4300c3dd92e24b567f9665` | [Statute5651](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=5651&MevzuatTur=1&MevzuatTertip=5) |
| `data/chunks/5809.jsonl` | `cded49480c40e2cfb1d36b1dc1244cc514bff6b6999958f08cb83087e8ca54a8` | [Statute5809](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=5809&MevzuatTur=1&MevzuatTertip=5) |
| `data/chunks/6698.jsonl` | `99e713379e1123bd0809f2085ae3938c22bddd6a6d48b11f7738ce09cd15e815` | [Statute6698](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6698&MevzuatTur=1&MevzuatTertip=5) |

The linked live pages identify original provenance. The reviewed facts are from
the retained local snapshots, without a claim of current-law refresh.

These are training-only counterparts, deliberately reusing each positive's exact
question. They are not four independent new legal questions or fresh evaluation
cases. Their variants and parent groups must remain in the same training split;
no duplicate-question exception may permit a parent or contrast to cross into
validation/final evaluation. Both the original evidence-present training record
and its evidence-absent counterpart are needed to express the intended contrast.

The retained contexts contain only existing training articles. In particular, no
5809 MADDE61–66, 5651 EK MADDE4/5 or other prior reserved article was added. The
article key is the **statute/article pair**: 6698 MADDE19 is an allowed training
article here and must not be confused with reserved 5809 MADDE19. The prior
48-update/control artifacts should remain intact; an accepted contrast recipe
belongs in separate paths and must use the unchanged prompts and publication gate.

## Meaning of the canonical target

The proposed English and Turkish strings match the established canonical-refusal
contract. That legacy wording refers to the corpus, but this review approves only
`answerable_from_context=false` for the exact supplied evidence. The source corpus
still contains every removed positive rule. This review does not approve a target
that claims the rule is absent from all legislation, nor an unsourced negative
legal conclusion. No new legal facts, amounts or interpretations are introduced
as training targets; the intended behavior is dependence on provided evidence.

## Six-source candidate revision — 11 November 2026

Reviewed additional input: `data/experiments/lora-v3/contrast-candidates-six.json`,
SHA-256
`7dee48e01da01d6b51a3708113873b9411234b08d260cc1a6b75da8334b10b5a`.
This is the current accepted candidate revision. The original input and its
19-occurrence source audit above remain intact as history.

The original negative contexts contained four or five sources while their
positive parents contained six. That creates an unintended source-count cue for
refusal. This revision pads each negative context to six distinct real chunks
from the same original training split. Questions, canonical targets, removed
articles, parent IDs/groups and all original retained sources are unchanged.
Padding is explicitly authored distractor selection: the added `distance=0.0`
values are placeholders, not measured retrieval distances or query rankings.

| ID | Verdict for six-source revision | Added source assessment |
|---|---|---|
| v2-002-evidence-absent | accepted | Added `5809:madde-9:3` concerns usage-right duration, refusal/cancellation, public-interest measures and authorization procedures. It does not establish the requested 5651 Article3 public identifying-information duty, provider classes, location/accessibility or currency. |
| v2-007-evidence-absent | accepted | Added `5651:madde-4:1` concerns responsibility for own/linked content, and `6698:madde-19:1` describes the data-protection Authority's legal status and organs. Neither establishes 5809 Article9's resource-allocation-dependent authorization branches. |
| v2-012-evidence-absent | accepted | Added `5651:madde-3:1` concerns public provider-identification information, related notifications and sanctions. It does not give the 5809 Article24 co-location/facility-sharing priority or its property/existing-network/imposed-obligation trigger. |
| v2-015-evidence-absent | accepted | Added `5809:madde-10:1` permits temporary telecom trials/demonstrations. Its reference to a telecom Authority must not be transferred into the 6698 Authority's formal institutional composition or decision-making-organ definition. The original Board-powers partial-overlap caveat still applies. |

All five new source occurrences were read in full and compared with their exact
primary chunk text and original official URL. Each added ID already occurs in
the original training-context pool, all four revised contexts contain six
distinct sources, and none contains any part of its removed statute/article.
No validation/final article or new legal fact was introduced. The source
snapshot hashes and human/legal-review limitations recorded above still apply.

Each revised context remains insufficient for its full unchanged question.
Matching source counts removes that particular shortcut; it does not prove that
a trained model must read the source content, and it does not establish general
refusal calibration. These remain four deliberately paired, training-only
contexts rather than independent evaluation questions. No validation/final/model
outputs were inspected for this additional source review. Human review: `null`.
Independent legal validation: `null`.

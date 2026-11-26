# Golden-set source audit

The capstone review found incorrect or imprecise expectations in the original
46-question set. These changes follow the ingested consolidated texts; they
are not model-output corrections and are not directly comparable with the
old benchmark scores.

| Questions | Correction | Source anchor |
|---|---|---|
| g008 / g013 | Ask about an intermediary's action after learning that seller content is unlawful. The old wording asked about a general monitoring obligation associated with an older version of the provision. | 6563, MADDE 9(2), headed “Hukuka aykırı içerik” |
| g029 / g032 | Ask specifically about recreating, copying or distributing identity information without the Authority's permission. The former “sharing/transferred” wording was broader than the cited rule. | 5809, MADDE 55(1) |
| g041 | Mark answerable and require EK MADDE 2. The previous out-of-corpus label was wrong: seller identifying information must be verified against documents or public systems. | 6563, EK MADDE 2(1)(ç) |

The revised set has **41 answerable questions** (29 Turkish, 12 English) and
**5 out-of-corpus probes** (3 Turkish, 2 English). All 46 question IDs remain
stable. Five unchanged negative probes cover the Constitution, general VAT
rates and the withdrawal period for online purchases.

Official consolidated source documents:

- [Statute 6563](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6563&MevzuatTur=1&MevzuatTertip=5)
- [Statute 5809](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=5809&MevzuatTur=1&MevzuatTertip=5)

The evaluation report records the corpus fingerprints and model configuration
used for a run. It scores the **statute–article pair**, counts missing citations
as failures for non-refusal answers, and keeps independent human review fields
empty until a named human reviews them. The generating model's own review is
a publication safeguard, not independent evidence of legal correctness.

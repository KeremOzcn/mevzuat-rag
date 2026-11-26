# Mevzuat-RAG portfolio release

Scope agreed and implementation requested on 12 November 2026 after the interview.

## Agreed direction

- Finish the legislation RAG application promptly for a LinkedIn portfolio post.
- Prioritize recruiters and engineering teams evaluating end-to-end AI engineering.
- Keep the current application model. Freeze additional model training for this
  release; retain completed experiments and the private adapter as research evidence.
- Document the interrupted comparison accurately. It is not a running job or a
  completed base-versus-adapter quality result.
- Demonstrate through a short real recording, screenshots and the repository.
  Public hosting is not a release requirement.
- Lead with bilingual retrieval, inspectable statutory citations, local inference,
  interaction quality and honest evaluation.

## Verified starting point

The existing app supports Turkish/English questions, follow-ups, source cards,
official links, copying, reset/cancellation and distinct refusal/withholding states.
The sources panel represents the latest answer. Existing screenshots and native/API
and Linux arm64 container proof are retained in the repository.

The 11 November checks recorded 225 passing tests, lint, formatting, lock and builds.
The audited app and chat files still match those recorded fingerprints; this is
not a fresh browser or model acceptance run. The recorded application evaluation
retrieved the expected article for 41/41 answerable probes, published 25/41 answers,
withheld 16/41, and declined 5/5 negatives. Citation binding is a mechanical measure;
independently reviewed faithfulness and language quality remain unscored.

## Release checklist

- Correct stale V3 running-status claims in README and the experimental report.
- Qualify the UI's reference to current texts: the corpus is a downloaded snapshot
  without continuous amendment monitoring.
- Review the example chips and chosen demonstration questions against the intended
  story; the withdrawal-period example is an intentional corpus boundary.
- Recheck the selected real demo answers against source passages, including any
  exceptions, conditions, actors and English explanations.
- Verify the final native workflow and capture current presentation assets.
- Present the current product and research history clearly in the documentation.
- Check what is actually available in the shared repository before claiming the
  LinkedIn audience can reproduce this checkout's uncommitted work.

## Final acceptance criteria

1. Existing features retained; focused correctness and presentation fixes only.
2. Fresh source-checked demonstration, passing engineering checks and explicit
   evaluation limits. A newly measured answering-quality gain is not required.
3. Two screenshots, a short captioned recording of actual app responses and an
   English LinkedIn draft. Any shortened waiting time is labeled.
4. TR/EN answering, source inspection, follow-up, refusal/withholding and reset
   are verified on the real local workflow. Historical broader evaluations stay dated.
5. A reviewable release package and clear repository-publication status accompany
   the local deliverables. No unsupported claim that uncommitted work is public.

## Existing boundaries

Preserve unrelated dirty work, the UI's existing contracts, statutory evidence,
the application publication gate and historical experiment artifacts. No new paid
compute, model/dataset publication or hosted deployment is needed for this scope.
The post remains a draft; sending it is a separate user action. Git commits/pushes
and changes to private-repository visibility retain their existing approval rules.
The user's subsequent instruction to finalize and complete the project authorizes
these focused local implementation and verification steps.

## Completion record

Local release preparation is complete. The selected browser workflow was recorded
with actual local responses, separately source-checked, and exported as a full
63.84-second captioned MP4 with two new screenshots. Adverse preflight outcomes,
source-review caveats and the incomplete ML evaluation remain documented.

All 232 tests, lint, formatting, lock, builds and shell syntax passed. A separately
assembled source candidate passed all 232 tests, lint, formatting and builds in
its own fresh environment. Main portfolio documentation links were checked inside
that candidate, and credential-pattern checks returned no filename hits.

Release assets: [walkthrough](SHOWCASE.md), [video](assets/mevzuat-rag-demo.mp4),
[portfolio description](PORTFOLIO.md), [LinkedIn draft](LINKEDIN-DRAFT.md),
[demo provenance](portfolio-demo.json), [checks](portfolio-validation.json).

The portable candidate and explicit included/excluded-file manifest are retained
locally in `data/portfolio-release-20261112/`. Authored training/final labels,
private case-level research annotations, data/model caches, credentials, virtual
environments and browser logs are excluded. The existing public evaluation set
and the deliberately public-facing demo evidence remain included.

Publication is the remaining user-controlled step: the approved source candidate
must be committed/pushed before the LinkedIn draft's repository link represents
this final work. No such Git action, LinkedIn posting or visibility change has
been performed. The native app is available at `http://127.0.0.1:7861` while its
local process is running.

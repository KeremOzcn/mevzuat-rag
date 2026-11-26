# Capstone validation — 8 November 2026

## Candidate and scope

Local checkout based on `e5759eb`, with the uncommitted capstone changes.
Nothing was committed, pushed, deployed or published. The original polished
UI remains, with isolated sessions, provider-error handling and reset
cancellation added.

## Automated and package checks

- Ruff formatting and lint: pass.
- Full deterministic test suite: **166 passed**.
- Python source line coverage: **86%**, measured with coverage.py over the
  complete package. Model calls in unit tests use explicit test doubles.
- Real Chroma integration tests cover new/changed/deleted records, partial
  statute synchronization, unchanged embeddings, model compatibility, and
  preservation of the old index on invalid input or embedding failure.
- Reconstructed corpus: **313 chunks across five statutes**, with no duplicate
  IDs. Lettered articles are separate units and oversized paragraphs remain whole.
- Wheel build: pass.
- Clean source snapshot, frozen production installation and non-editable app
  import with **Gradio 6.31.0**: pass. No local `data/` or host virtual
  environment was copied into that installation.
- Container entrypoint shell syntax and stubbed startup/failure/shutdown
  checks: pass. These checks are not container or real-model inference proof.

## Real local inference

The [retained report](eval-report.json) was generated at `2026-11-08T09:45:57+00:00`
using `qwen2.5:7b` and `bge-m3` on the downloaded consolidated-text snapshot.
It contains the exact source, corpus, question-set, prompt and configuration
fingerprints, together with every response, cited passage and rejection reason.
The final UI hover/language polish and provider-error import alias were made after this
run; neither changes retrieval, generation, verification or evaluation behavior.

| Check | Recorded result |
|---|---:|
| Expected statute–article in top-five retrieval | 41/41 |
| Accepted answer on an answerable question | 25/41 |
| Answerable question withheld | 16/41 |
| Out-of-corpus question declined | 5/5 |
| Published answer with mechanically valid citations | 25/25 |
| Expected statute–article cited across all answerable questions | 25/41 |
| Overall refusal/answerability decision | 30/46 |
| Independently reviewed faithfulness | Not scored |

Answerable cases withheld: g006, g008, g010, g012, g013, g017, g018, g026, g028, g030, g031, g032, g033, g034, g039, g041.
Recorded per-question latency ranged from 2.71 to 16.50
seconds on this local run; hardware, model residency and concurrent activity
can materially change those times. This is not a hosted-performance claim.

The strict gate substantially reduces answer coverage. Some accepted summaries
can also omit qualifications or mistranslate legal wording: same-model review
and exact citation binding are not a guarantee of legal accuracy. The original
source should be inspected for every meaningful use.

## Browser verification

Real Ollama responses were exercised through the local Gradio interface:

- The original Turkish commercial-message question renders `[n]` markers and
  the corresponding article card with an official-source link.
- An English personal-data question renders an English explanation with
  original Turkish evidence.
- Resetting one browser does not clear another browser's pending/accepted
  response; browser histories are isolated.
- The desktop chat, source panel and disclaimer fit within 1440×960.
- The UI has matching light/dark theme palettes and a responsive stacked layout.

The reset-during-generation race is also covered by declarative cancellation
regressions; a separate delayed-service browser check exercises the UI path.
Screenshots in `docs/assets/` contain real local responses, not mock product data.

## Limits and readiness

This is a functioning **local capstone research demonstration**, with explicit
quality limits. The false-refusal rate and possible interpretation errors need
further model-quality work before making broad reliability claims. No legal
accuracy percentage or independent reviewer approval is asserted.

Docker Desktop was subsequently started and the image built successfully.
The **Linux arm64 container** ran with cached model weights mounted read-only,
cached official PDFs and an isolated writable data directory. It performed
real embedding/generation readiness checks, rebuilt 313 chunks, reached
healthy HTTP status in 70 seconds and returned an answer through the Gradio
API with one citation card and an official-source link. That sampled request
took 38.9 seconds. See [container-smoke.json](container-smoke.json). The QA
container was stopped afterward; the native local demo remains separate.

Cold model/PDF downloads, amd64 execution and GPU passthrough were not tested.
No public deployment, free-hosting capacity, live-provider SLA or real-user
acceptance is claimed. A final additional agent re-review was interrupted by an
account usage limit; its concrete findings had regression tests added and were
fixed, but no completed final external sign-off is represented.

## Local QLoRA follow-up — 9 November 2026

The [experiment report](experiments/lora-report.md) records actual training and
paired evaluation from 8 November, completed source review and integration checks
on 9 November. A reloadable adapter exists; it was not promoted because no overall
application-quality improvement was established. The default, UI and publication
gate remain unchanged.

- **186 tests passed**, including 20 experiment regressions for evidence,
  split leakage, citation validation, loopback routing, fixed review, prompt drift,
  exact-checkpoint selection and staged repair/gate replay.
- Ruff format/lint, wheel build and entrypoint shell syntax: pass.
- Pilot: 8 updates, 23.6 seconds, 2.85 GB peak MLX allocation, no swap growth.
- Full run: 72 updates, 62.3 seconds, 2.86 GB peak MLX allocation, no swap growth.
- Every saved checkpoint reloaded and scored on validation only. Update 24 had
  the lowest exact loss, 1.3871, and was selected without using test outcomes.
- Both staged arms completed 64 cases with identical frozen inputs, settings and
  pipeline hashes. All 128 final outcomes replay from retained real-model traces.
- A separate selected-adapter HTTP process returned the same cited response as
  the retained repair trace; proof (local artifact: `data/experiments/lora/adapter-http-smoke.json`).
- The default Gradio 6.31.0 API returned a real qwen2.5:7b answer with a source
  card and official link, then reset successfully. No new browser or adapter-UI
  integration is claimed; proof (local artifact: `data/experiments/lora/default-app-smoke.json`).

Fresh publication was 0/14 base versus 1/14 adapter; regression publication was
4/41 versus 0/41. All nine negative probes were declined in both arms. Source
review judged only one of the base's four published regression answers supported;
the adapter's sole fresh publication was supported after repair. Raw adapter
claims and unnecessary refusals worsened. Agent judgments are separate from
mechanical checks and are not human/independent legal validation.

Two concurrent attempts were stopped for memory pressure; their partial artifacts
remain excluded from the staged comparison. Timing is summed model-call cost,
not interactive browser latency. No new container build, public deployment, paid
API, commit or publication occurred in this task.


## Reviewed-data iteration and private archive — 10 November 2026

The [second experiment](experiments/v2-report.md) completed real 8-update pilot and
48-update full training, exact saved-checkpoint validation, and 156 paired final
outcomes. All 156 outcomes replay from retained real responses. All 14 publications
received agent source review, separately from mechanical checks and the fixed gate.
Supported new-holdout publication was 0/12 in both arms. Known-regression gains came
with more defective publications; no overall improvement or public readiness is claimed.

**212 tests passed**; Ruff format/lint, frozen lock, wheel/source build and shell
syntax passed. The UI and chat pipeline hashes are unchanged. No new browser,
container deployment or adapter-UI integration is represented.

V1 was [uploaded privately and downloaded for actual inference](experiments/huggingface-v1-release.md),
with its unfavorable results and unresolved community ancestry disclosed. The
smoke answer was incorrect; this proves execution only. V2 remains local because
improvement was not demonstrated. No dataset upload, Git staging/commit/push,
public repository or paid compute occurred. The original experiment is retained.

## Portfolio release — 12 November 2026

The release scope is the existing RAG application, with model training retained
as supporting research. The application still uses `qwen2.5:7b`; all seven chat
pipeline files match the 11 November fingerprints. UI-only changes qualify the
downloaded corpus snapshot and label the withdrawal example as a corpus boundary.

- **232 tests passed**, including recorder regressions for failure preservation
  and rejecting an uncited guess as a boundary refusal.
- Ruff lint and formatting, frozen lock, source/wheel builds and shell syntax passed.
- A fresh real Playwright browser sequence exercised a Turkish definition,
  contextual follow-up, English quote/explanation, general-VAT refusal and resets.
  The captured sequence had no console or page errors.
- The exact selected responses and displayed quotes received separate agent
  source review against the retained statute text. Style/article-rendering and
  English marker-placement caveats remain visible. This is not human legal review.
- Fresh 390px and 1440px viewport checks under light/dark preferences found no
  horizontal overflow; reset returned each fresh browser to its empty state.
- Two new 1440×960 screenshots and a 63.84-second H.264 captioned demo were
  captured. The full recorded timing and original app pixels are retained;
  editorial captions occupy an added area below the viewport.

[Demo and asset provenance](portfolio-demo.json),
[source review including adverse trials](portfolio-source-review.json),
[checks and sharing status](portfolio-validation.json),
[walkthrough](SHOWCASE.md).

The walkthrough is curated. Preflight also found false approvals with omitted
conditions and false rejections of supported English drafts. Those failures are
retained and prevent interpreting the demonstration as an accuracy benchmark.
The 46-question results above remain the dated evaluation; no new complete
46-question run, container deployment or model-quality improvement is claimed.

V3's final paired evaluation stopped during base review after +543.12 MiB swap
growth. It retained 96 base drafts and 22 reviewer-call responses, with no adapter
arm or completed comparison. Its stale historical result fields are preserved;
the research report now states the stopping point accurately.

The public GitHub repository was checked, but its `main` remained at
`e5759ebd32e317e9a09dd512021475c17099c957`. The final portfolio work is local
until an approved publication step. No Git staging/commit/push, LinkedIn posting,
new dataset/adapter upload, public hosting or Hub visibility change occurred.

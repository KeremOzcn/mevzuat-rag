# Portfolio demonstration

The portfolio release presents Mevzuat-RAG as a local, bilingual legislation
research demonstration. Its main story is document ingestion, multilingual RAG,
inspectable evidence and measured engineering. Training experiments are a
[research appendix](experiments/README.md), including adverse and incomplete results.

This is an independent project applying concepts from the IBM Generative AI
Engineering Professional Certificate. Supply an actual credential separately if
including one; no credential-completion or institutional-acceptance claim is implied.

## Reviewed assets

- [Captioned demonstration, approximately 64 seconds](assets/mevzuat-rag-demo.mp4)
- [Turkish answer and source card](assets/portfolio-turkish.png)
- [English explanation and original Turkish evidence](assets/portfolio-english.png)
- [Caption source](assets/mevzuat-rag-demo.ass)
- [Attributed source review](portfolio-source-review.json)

The recording preserves the full real-time browser workflow. A separate editorial
caption area was added below the original viewport. No waiting periods, questions,
responses or evidence passages were cut, rewritten or substituted. The raw video
and actual callback evidence remain locally under `data/showcase-20261112/run-3/`.
These curated examples are not an estimate of general answering accuracy.

## Chosen workflow

Use the original local `qwen2.5:7b` application and retained corpus snapshot:

1. Ask **KVKK'da açık rıza nasıl tanımlanır?** Inspect the numbered citation,
   MADDE 3, original passage and official-source link.
2. Follow up: **Bu tanımdaki rızanın özgür iradeyle verilmesi gerekir mi?**
   This is a narrow question about the same definition.
3. Start a new conversation. Ask **What is 'açık rıza' under Article 3 of Law
   No. 6698? Quote the Turkish definition and explain it in English.**
4. Start a new conversation. Ask **What is the general VAT rate in Turkey?**
   The selected corpus does not establish a general VAT-rate answer. Show the
   actual refusal and empty source state, then reset.

The displayed follow-up has awkward Turkish and renders the article as MADDE 3-1;
its narrow free-will claim is source-supported. The English explanation follows
its cited original quote without repeating the marker. Those stylistic/format
caveats are retained in the review, not edited out of the recording.

The **Corpus boundary · withdrawal** example chip intentionally tests an
out-of-corpus question. It is not a promised supported topic.

## Record another real run

Start the app using [README instructions](../README.md#run-locally), then use
optional temporary browser tooling:

```bash
uv run --with playwright python -m playwright install chromium
uv run --with playwright python scripts/showcase.py \
  --output-dir data/showcase-my-run
```

The recorder refuses to overwrite an existing output folder. It saves responses,
source HTML, screenshots, browser video, timing, reset checks and failure evidence.
It does not inject answers or change model prompts, service checks or data. Review
the exact new responses against their sources before using another recording;
model/gate approval alone is insufficient. Runtime and browser versions affect
behavior, so retain the generated proof and recorder hash.

## Publication

[PORTFOLIO.md](PORTFOLIO.md) provides the project description and
[LINKEDIN-DRAFT.md](LINKEDIN-DRAFT.md) contains the unposted English draft.
[VALIDATION.md](VALIDATION.md) separates dated evaluation from the current demo.
The [release plan](portfolio-release-plan.md) records scope and acceptance.

Confirm the approved source snapshot is on GitHub before posting its repository
link as the final project. Public main was verified at
`e5759ebd32e317e9a09dd512021475c17099c957`; the portfolio changes were uncommitted.
Public hosting and public visibility for the private Hub adapter are outside scope.

## Claims and limits

The selected workflow establishes local TR/EN generation, a follow-up, article
markers, source passages, official links, refusal and reset. Source checks are
agent judgments, not human legal validation. The broader evaluation records
substantial false refusals. Fresh preflight checks also found omitted conditions
and false reviewer decisions; those failures remain documented in the review.

Citations enable inspection rather than guarantee legal correctness. The source
snapshot is not automatically refreshed. No hosted-performance, production-service,
legal-accuracy percentage or trained-adapter improvement is claimed.

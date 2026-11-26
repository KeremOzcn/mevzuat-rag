# Mevzuat RAG

A local research assistant for **five Turkish statutes**, with Turkish and
English questions, article-level citations, and inspectable source passages.
An independent capstone applying concepts from the
[IBM Generative AI Engineering Professional Certificate](https://www.coursera.org/professional-certificates/ibm-generative-ai-engineering).

![Mevzuat research workspace](docs/assets/portfolio-turkish.png)

[Watch the 64-second captioned demo](docs/assets/mevzuat-rag-demo.mp4) ·
[English screenshot](docs/assets/portfolio-english.png) ·
[Portfolio summary](docs/PORTFOLIO.md)

The project demonstrates document ingestion, multilingual retrieval, local
inference, citation validation, session isolation, and reproducible evaluation.
It is a research demonstration, **not legal advice**. Sources are a downloaded
consolidated-text snapshot; the application does not continuously monitor amendments.

## Run locally

Requires Python 3.12+, [uv](https://docs.astral.sh/uv/), and a running
[Ollama](https://ollama.com/) server. No paid model API or API key is needed.

```bash
ollama pull bge-m3
ollama pull qwen2.5:7b
uv sync --frozen
uv run python -m mevzuat_rag.ingest all
uv run python -m mevzuat_rag.app --port 7861
```

Open **http://127.0.0.1:7861**. The app synchronizes the index at startup:
changed passages are re-embedded, obsolete chunks are removed for the supplied
statutes, and unchanged text is reused.

An index created before the capstone hardening needs one explicit rebuild:

```bash
uv run python -m mevzuat_rag.indexing --rebuild
```

Environment overrides are `MEVZUAT_OLLAMA_URL`, `MEVZUAT_CHAT_MODEL`, and
`MEVZUAT_EMBED_MODEL`; see [.env.example](.env.example). They must be exported
into the process environment. An `.env` file is not loaded automatically.
Changing the embedding model requires rebuilding the index.

## Try the workflow

1. Ask: **KVKK'da açık rıza nasıl tanımlanır?**
2. Inspect the numbered markers and the corresponding article cards.
3. Follow an **Official text** link and compare the excerpt with the statute.
4. Start a new conversation and ask an English question, such as:
   **What is 'açık rıza' under Article 3 of Law No. 6698? Quote the Turkish definition and explain it in English.**
5. Test the boundary with a question about a general VAT rate or the Turkish
   Constitution. The selected corpus does not establish those answers.

The five example chips populate bilingual questions. The withdrawal chip explicitly
labels a corpus-boundary check. A source
verification failure is shown separately from a lack of corpus support.
Each browser conversation reconstructs its own history from its transcript;
model and retrieval resources are shared without sharing conversation turns.

## How answers are published

```mermaid
flowchart LR
    A[Official PDFs] --> B[Normalize and split articles]
    B --> C[bge-m3 embeddings / Chroma]
    Q[Question and browser history] --> R[Resolve references and retrieve]
    C --> R
    R --> G[Local answer draft]
    G --> V[Citation and evidence checks]
    V -->|accepted| U[Answer and source cards]
    V -->|failed| P[One bounded repair]
    P --> V2[Check again]
    V2 -->|accepted| U
    V2 -->|failed| F[Withhold the draft]
```

- Articles retain labels such as **MADDE 6/A**, **EK MADDE 2**, and **GEÇİCİ MADDE 5**.
  Oversized paragraphs remain intact instead of being cut into separate meanings.
- Generation is bounded and pinned to the question's language. Follow-ups retain
  the original intent alongside the reference-resolution query.
- Every published non-refusal must have resolvable `[n]` markers. Missing,
  malformed, and out-of-range citations cannot be published.
- A structured model review checks relevance, source attribution, language and
  claim support. Supporting passages must match the cited source; PDF layout
  whitespace is tolerated, while cards display the original source span.
- Named-tax scope checks prevent substituting digital-services-tax provisions
  for a VAT question. These are entity checks, not stored answers.
- The semantic reviewer uses the same local model. **Its approval is not
  independent proof of faithfulness or legal correctness.** The system can
  still refuse answerable questions or make interpretation errors.

## Evaluation and tests

The source-audited golden set has **46 questions: 41 answerable and 5 out of
corpus**, across Turkish and English. [The audit](docs/golden-set-audit.md)
records corrections to the earlier benchmark, including the formerly
misclassified seller-identification question. Scores before and after those
corrections are not directly comparable.

```bash
uv run ruff format --check .
uv run ruff check .
uv run pytest -q
uv run python -m mevzuat_rag.eval --output data/eval/report.json
# Fast retrieval-only comparison:
uv run python -m mevzuat_rag.eval --retrieval-only --output data/eval/retrieval.json
```

The [recorded evaluation](docs/eval-report.json) reports retrieval hit@k,
statute–article citation matches, refusals, and citation-contract validity.
Missing citations count as failures for substantive answers. It also records
model settings, source-code hashes, corpus hashes and the exact golden-set
fingerprint. Language quality and faithfulness fields remain unscored until
an attributed independent review is supplied; model self-review is only a
diagnostic.

See [VALIDATION.md](docs/VALIDATION.md) for the checked behaviors, package
verification, browser evidence and remaining limits.

### Recorded capstone run

| Check | Result |
|---|---:|
| Expected statute–article retrieved within top five | 41/41 |
| Answerable questions receiving an accepted answer | 25/41 |
| Answerable questions withheld | 16/41 |
| Out-of-corpus questions declined | 5/5 |
| Published answers with valid citation bindings | 25/25 |
| Expected statute–article cited, over all answerable questions | 25/41 |
| Independent faithfulness / language review | Not scored |

This is a conservative publication gate with substantial false refusals.
The 100% citation-binding figure applies only to the 25 published answers;
it is **not overall answer accuracy**. The retained report includes every
response and rejection reason. Automated tests cover the engineering
contracts; they cannot establish legal correctness.

## Research appendix

The application uses `qwen2.5:7b`. Separate local QLoRA experiments produced
reloadable adapters and reproducible comparisons, but did not establish an
overall answering-quality improvement. They remain supporting research.
The original adapter has a private Hugging Face archive with exact-revision
download and real-inference proof; its adverse results are retained.

[Research index](docs/experiments/README.md) ·
[Original private release](docs/experiments/huggingface-v1-release.md) ·
[V3 stopped experiment](docs/experiments/v3-report.md)

## Corpus and refresh

[The manifest](corpus/manifest.json) selects **6563** (e-commerce), **5809**
(electronic communications), **6698** (personal data), **5651** (internet
publications) and **7194** (digital-services-tax provisions and amendments).
Secondary regulations and historical-version reconstruction are not included.

PDF downloads are cached. To fetch a fresh snapshot without deleting the
existing one, use another data directory:

```bash
uv run python -m mevzuat_rag.ingest all --data-dir data/refreshed
uv run python -m mevzuat_rag.app --data-dir data/refreshed --port 7861
```

Compare source changes and rerun evaluation before claiming refreshed results.

## Packaging and portfolio demonstration

[DEPLOY.md](DEPLOY.md) provides local and Docker instructions. The container
recipe installs frozen dependencies and downloads its official corpus and
models at first startup, using persistent data/model volumes. Public hosting
is not configured. The Linux arm64 container build and a real Gradio API
answer were checked with cached weights/PDFs and an isolated index; see
[container evidence](docs/container-smoke.json). Cold downloads, other
architectures and hosted performance have not been established.

[SHOWCASE.md](docs/SHOWCASE.md) gives the demo sequence and the claims that can
be supported by the recorded evidence. No certificate credential, public
hosting, or LinkedIn publication is implied by this repository.

## License

Code: [MIT](LICENSE). Official Turkish statute text is separate source
material; source attribution and the original official links are retained.

## Portfolio presentation

Open the [combined portfolio presentation](docs/portfolio/README.md) for the seven-page carousel, draft LinkedIn post and the seven related public Kaggle studies. The application runs locally; a public source repository does not imply a hosted demo or independent legal validation. [Publication notes](docs/PUBLICATION.md) distinguish the current source release from historical verification records.

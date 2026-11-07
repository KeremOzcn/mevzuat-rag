# mevzuat-rag

Citation-enforced retrieval-augmented generation over Turkish legislation.
Ask questions about Turkish statutes; every answer carries numbered citation
markers bound to the exact article and passage it rests on — and the
evaluation harness checks that binding mechanically, not by trusting the
model.

![CI](https://github.com/KeremOzcn/mevzuat-rag/actions/workflows/ci.yml/badge.svg)

## Why this project

Two differentiators in one repo:

1. **Turkish-language retrieval.** Agglutinative morphology, article-structured
   PDFs, and an all-Turkish corpus stress RAG far more than the usual demo
   datasets do.
2. **Verifiable answers.** The citation contract (see
   [ADR-0003](docs/adr/0003-citation-contract.md)): if the model cites an
   article, that article was in the retrieved context — a property the
   pipeline enforces and the eval harness measures.

## Status — Week 2: citation-enforced RAG core

- [x] Corpus selection, glossary, ADRs
- [x] Polite downloader for mevzuat.gov.tr statute PDFs (cached, validated, retried)
- [x] PDF extraction + artifact normalization
- [x] Article-aware chunking (one chunk per MADDE, overflow at fıkra boundaries)
- [x] Vector index: ChromaDB + local bge-m3 embeddings (cosine, incremental upsert)
- [x] Retrieval + citation-enforced generation with canonical refusals
- [x] Multi-turn sessions (query rewriting from the last 6 turns) + Gradio interface
- [x] Golden-set evaluation: 46 questions (40 answerable + 6 refusal probes), hit@k/MRR,
      citation validity, refusal correctness — numbers below
- [x] Deployment packaging (`Dockerfile`, [DEPLOY.md](DEPLOY.md)); public Space creation
      left as a one-click step for the repo owner

## Evaluation

Hand-built golden set: **46 questions** — 40 answerable (24 Turkish, 16 English)
with known statute+article, 6 out-of-corpus probes that must trigger the
canonical refusal. Retrieval is scored at the article level (any chunk of the
expected article counts). Regenerate with:

```bash
uv run python -m mevzuat_rag.eval                  # both stages
uv run python -m mevzuat_rag.eval --retrieval-only # embeddings only, ~2 s
```

| retrieval mode (40 answerable Qs) | hit@1 | hit@3 | hit@5 | mrr@10 |
|---|---|---|---|---|
| dense top-6 (app default) | 0.875 | 0.950 | 0.950 | 0.9125 |
| dense top-10 | 0.875 | 0.950 | 0.950 | 0.9125 |
| lexical-rescue rerank of top-20 | 0.725 | 0.925 | 0.925 | 0.8208 |

The lexical-rescue experiment is an honest negative result: overlap-based
reranking penalizes paraphrased questions and lost to plain dense retrieval,
so it is not the default. Answer-side metrics come from running the full
pipeline (local `qwen2.5:7b`) on all 46 questions, each with a fresh session;
full per-question detail is committed at
[`docs/eval-report.json`](docs/eval-report.json).

| answer checks (46 questions) | value |
|---|---|
| refusal correctness — out-of-corpus → refuse, in-corpus → answer | **0.935** |
| citation validity — every `[n]` marker resolves to a retrieved chunk | **0.973** |
| cited-article match — expected article among cited sources | **0.850** |

Error analysis (the interesting part):
- **2 false refusals** on in-corpus questions (`g008`, `g032`) — the model
  chose the canonical refusal where the answer existed in context.
- **1 missed refusal**: a KDV-rate question was answered by blending the
  *digital services tax* chunks into an answer about a different tax — the
  exact over-generalization the citation contract exists to expose.
- **1 invalid citation** (`[7]`, `[8]` from a 6-chunk context) — caught
  mechanically, as designed.
- Article-level misses (`0.85 → 0.935` achievable) are mostly the model
  citing a *related* article of the same law instead of the expected one.

## How it works

```
mevzuat.gov.tr PDFs ──download──▶ raw PDFs ──extract/normalize──▶ statute text
        ──chunk (per MADDE, overflow at fıkra)──▶ 351 citation-ready chunks
        ──embed (local bge-m3)──▶ ChromaDB (cosine) ──▶ dense retrieval (top-k)
        ──▶ citation-enforced generation (local qwen2.5:7b) ──▶ [n]-marked answer
        ──▶ mechanical citation validation ──▶ source panel
```

Every answer's `[n]` markers are bound to retrieved chunk ids and checked
mechanically — an answer that cites a chunk outside its retrieved context is
a failure, by construction (see [ADR-0003](docs/adr/0003-citation-contract.md)).
Multi-turn conversations rewrite follow-ups ("what about the exceptions?")
into standalone search queries before retrieval.

## Local-first stack

Zero paid APIs: generation runs on a local Ollama model (qwen2.5:7b) and
embeddings on Ollama's bge-m3 — see [ADR-0004](docs/adr/0004-local-first-generation-via-ollama.md).
The `ChatClient` / `EmbeddingClient` protocols are the seam where a hosted
provider becomes a configuration change.

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and a running [Ollama](https://ollama.com)
server with two models:

```bash
ollama pull bge-m3 && ollama pull qwen2.5:7b
uv sync

uv run python -m mevzuat_rag.ingest all      # download -> extract -> chunk
uv run python -m mevzuat_rag.indexing        # embed chunks -> data/index
uv run python -m mevzuat_rag.app             # Gradio UI on http://127.0.0.1:7860
```

Tests: `uv run pytest`. Lint: `uv run ruff check .`.
Model and endpoint overrides live in `.env` (see [`.env.example`](.env.example)).

## Deployment

See [DEPLOY.md](DEPLOY.md): a self-contained Docker image (Ollama + models
baked in), Hugging Face Spaces steps, and the trade-offs of running
generation locally ([ADR-0004](docs/adr/0004-local-first-generation-via-ollama.md)).

## Corpus

The curated internet/e-commerce subset: **6563** (e-commerce), **5809**
(electronic communications), **6698** (KVKK, personal-data protection),
**5651** (internet publications), **7194** (digital services tax — the
Dijital Hizmet Vergisi provisions). Defined in
[`corpus/manifest.json`](corpus/manifest.json); source rationale in
[ADR-0001](docs/adr/0001-mevzuat-gov-tr-pdfs-as-corpus-source.md).

Domain language (Statute, Article, Fıkra, citation contract, golden set) is
defined in [`CONTEXT.md`](CONTEXT.md).

Legal note: Turkish statute text is excluded from copyright under FSEK
No. 5846 art. 1/4. Downloads are cached, rate-limited, and comply with
mevzuat.gov.tr robots.txt (no disallow, no crawl-delay). Only consolidated
(current) texts are ingested; amendment history is explicitly out of scope.

## License

MIT for the code. Turkish statute text is public official material (FSEK
5846 art. 1/4) and carries no separate license from this project.

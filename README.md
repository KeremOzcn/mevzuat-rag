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
- [ ] Golden-set evaluation: hit@k, MRR, citation validity, faithfulness *(Week 3)*
- [ ] Public deployment *(Week 4 — see [ADR-0004](docs/adr/0004-local-first-generation-via-ollama.md) for the local-generation wrinkle)*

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

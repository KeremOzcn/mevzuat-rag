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

## Status — Week 1: ingestion pipeline

- [x] Corpus selection, glossary, ADRs
- [ ] Polite downloader for mevzuat.gov.tr statute PDFs (cached, delayed, retried)
- [ ] PDF extraction + artifact normalization
- [ ] Article-aware chunking (one chunk per MADDE, overflow at fıkra boundaries)
- [ ] Retrieval + citation-enforced generation *(Week 2)*
- [ ] Golden-set evaluation: hit@k, MRR, citation validity, faithfulness *(Week 3)*
- [ ] Deployment on Hugging Face Spaces *(Week 4)*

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

## Quickstart

```bash
uv sync
uv run python -m mevzuat_rag.ingest all   # download -> extract -> chunk
head data/chunks/6563.jsonl
```

Week 2 adds the Gradio app; it will need an OpenAI API key in `.env`
(see [`.env.example`](.env.example)).

## License

MIT for the code. Turkish statute text is public official material (FSEK
5846 art. 1/4) and carries no separate license from this project.

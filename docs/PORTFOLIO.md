# Mevzuat-RAG

**A bilingual, local RAG research assistant with inspectable statutory evidence.**

Built an end-to-end workflow over five official Turkish statutes: PDF ingestion,
article-aware chunking, multilingual retrieval, local generation and citation/
evidence checks. The Gradio interface pairs Turkish or English answers with
quoted article passages and official links, and supports follow-ups, isolated
browser histories and reset cancellation.

**Stack:** Python · BGE-M3 · Chroma · Ollama/Qwen2.5 · Gradio · Docker · pytest.

The recorded 46-question evaluation retrieved the expected article for all 41
answerable probes; 25 answers were published, 16 withheld and all five negative
probes declined. These measurements describe retrieval, coverage and mechanical
contracts. Independent legal accuracy is not established. Sources are a retained
snapshot without automatic amendment monitoring.

Separate [model-training experiments](experiments/README.md) retain reproducible
methods, reloadable adapters and negative findings. The application uses its
original model because overall adapter improvement was not demonstrated.

- [Repository](https://github.com/KeremOzcn/mevzuat-rag)
- [Run locally](../README.md#run-locally)
- [64-second captioned demonstration](assets/mevzuat-rag-demo.mp4)
- [Turkish screenshot](assets/portfolio-turkish.png) · [English screenshot](assets/portfolio-english.png)
- [Demonstration guide](SHOWCASE.md)
- [Validation and limitations](VALIDATION.md)
- [LinkedIn draft](LINKEDIN-DRAFT.md)

The current portfolio changes require an approved Git publication step before
the public repository can be presented as this final source snapshot. No public
application hosting is required for this portfolio release.

---
status: superseded by ADR-0004
---

# Local multilingual embeddings over API embeddings

Historical proposal: the current implementation uses Ollama for both
embeddings and generation; see ADR-0004. The comparison with API embeddings
below was not established by the retained capstone evaluation.

Embeddings run locally with a multilingual model (`BAAI/bge-m3` default,
via sentence-transformers) instead of a paid API embedding service. The
corpus is Turkish; English-leaning API embeddings measurably lag on Turkish
morphology (agglutinative suffixes, diacritics), local inference keeps the
embedding side of the stack at zero cost, and statute text never leaves the
machine. This decision is scoped to embeddings only: the generation LLM
stays a paid API (`gpt-4o-mini`) behind a provider-agnostic interface
(ADR-0003's citation pipeline does not care where embeddings come from).
"API vs local embeddings" may later become one of the documented Week 3
evaluation experiments rather than a belief.

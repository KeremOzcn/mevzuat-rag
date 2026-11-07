# Local-first generation via Ollama, deliberately without LangChain (ADR-0004)

Generation and embeddings both run on a local Ollama server (qwen2.5:7b for
chat at ~57 tok/s on the development machine, bge-m3 for embeddings) instead
of the previously planned OpenAI gpt-4o-mini: the portfolio constraint
shifted to zero paid API usage, and the M5 Pro/24GB machine runs the stack
comfortably. The ChatClient/EmbeddingClient protocols in
`mevzuat_rag.chat.clients` are the seam where a hosted provider becomes a
config change — the citation pipeline does not know or care.

We also deliberately do not use LangChain for retrieval/chains: the pipeline
is thin enough that hand-rolled retrieval over ChromaDB is easier to audit
and to unit-test, and "no framework" reads better in an interview about
retrieval mechanics. ChromaDB itself stays (ADR scope), as does the cosine
space and the chunk-id-stable incremental upsert.

**Consequence**: the README's deployment story must show how Ollama (or a
hosted equivalent) is provided in each environment — local dev uses the
user's running Ollama server; the Hugging Face Spaces plan needs revisiting
in Week 4 (embedding/indexing is unaffected; generation needs either a small
in-container model or a hosted endpoint).

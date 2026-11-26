# Local-first generation via Ollama, deliberately without LangChain (ADR-0004)

Generation and embeddings both run on a local Ollama server (qwen2.5:7b for
chat, bge-m3 for embeddings) instead
of the previously planned OpenAI gpt-4o-mini: the portfolio constraint
shifted to zero paid API usage, and the M5 Pro/24GB machine runs the stack
comfortably. The ChatClient/EmbeddingClient protocols in
`mevzuat_rag.chat.clients` provide a seam for a future hosted-provider
adapter without rewriting the citation pipeline. Only Ollama is implemented;
a hosted provider cannot currently be enabled through configuration alone.

We also deliberately do not use LangChain for retrieval/chains: the pipeline
is thin enough that hand-rolled retrieval over ChromaDB is easier to audit
and to unit-test, and "no framework" reads better in an interview about
retrieval mechanics. ChromaDB itself stays (ADR scope), as does the cosine
space and the chunk-id-stable incremental upsert.

**Consequence**: local development uses the user's running Ollama server.
The Docker recipe packages the Ollama runtime and downloads models at first
startup. Container execution and public hosting need separate verification;
see DEPLOY.md. Answer latency and quality come from the retained evaluation,
not raw model throughput or the existence of a container recipe.

# Deployment

Deployment status and options for `mevzuat-rag`. The generation and embedding
stack is **local-first** ([ADR-0004](docs/adr/0004-local-first-generation-via-ollama.md)),
which shapes what "deployed" can mean: the app needs an Ollama server with
`bge-m3` and `qwen2.5:7b` wherever it runs.

## Option A — Docker anywhere (works today)

The repo ships a `Dockerfile` that bundles the Ollama runtime, pre-pulls both
models at build time, bakes the chunk store in, and builds the vector index
on first boot:

```bash
docker build -t mevzuat-rag .
docker run -p 7860:7860 mevzuat-rag
```

Notes:
- The image is large (~7 GB) because the models live inside it; that is the
  price of a self-contained, zero-API deployment.
- First boot embeds 351 chunks (~1 minute on CPU); the index is then reused
  from the container filesystem. Mount a volume at `/app/data/index` to
  persist it across restarts.

## Option B — Hugging Face Spaces (needs a free HF account)

A Docker Space runs the same image:

1. Create a Space (SDK: **Docker**, hardware: **CPU basic**, 16 GB RAM — fits
   both models).
2. Push this repo as the Space repo (or set it as a Git remote).
3. Space startup pulls the baked models and serves on port 7860 (Gradio's
   default; Spaces expect the app on 7860 — already the default here).

Caveats (documented in ADR-0004): free CPU Spaces are slow for LLM inference
(qwen2.5:7b on 2 vCPU ≈ 2–4 tok/s); acceptable for a demo, not for load. If
interaction speed matters, switch the chat model to a hosted provider — the
`ChatClient` protocol makes that a configuration change, not a rewrite.

## Option C — local demo only

The app already runs anywhere Ollama does: `uv sync`, `ollama pull bge-m3
qwen2.5:7b`, `uv run python -m mevzuat_rag.app`. This is the supported path
today and what the development numbers were measured on (M5 Pro, 24 GB).

## What deployment must preserve

- The citation contract: the source panel and the eval harness both depend on
  marker → chunk binding; any deployment change must keep
  `mevzuat_rag.chat.citations` as the single validation point.
- The corpus is public law text, so no data privacy constraints apply.

# Deployment and local demo

The supported demo uses a local Ollama server for `bge-m3` embeddings and
`qwen2.5:7b` generation. It needs no hosted inference API key. Python dependency
versions come from `uv.lock`; PDF sources and Ollama model tags can change
upstream, so retain the prepared data and model volumes for a repeatable demo.

No public deployment has been created or verified. On 8 November 2026 the image
built and ran successfully on Linux arm64 through Docker Desktop. The smoke
test used existing model weights mounted read-only, cached official PDFs, and
an isolated data directory with a newly built 313-chunk index. It reached
healthy HTTP status and returned a real answer through the Gradio API with a
citation card. See [the evidence](docs/container-smoke.json). Cold downloads,
amd64 execution, GPU passthrough and public hosting remain separate checks.

## Run locally

Install Python 3.12, [uv](https://docs.astral.sh/uv/getting-started/installation/),
and [Ollama](https://docs.ollama.com/quickstart). Start Ollama in a separate
terminal if the desktop application is not already serving it:

```bash
ollama serve
```

From the repository root, prepare the models, download the official PDFs, and
build the index:

```bash
uv sync --locked
ollama pull bge-m3
ollama pull qwen2.5:7b
uv run --frozen python -m mevzuat_rag.ingest all
uv run --frozen python -m mevzuat_rag.indexing
uv run --frozen python -m mevzuat_rag.app
```

Open <http://127.0.0.1:7860>. Ingestion and indexing create the ignored `data/`
directory; a fresh clone does not contain it. Cached PDFs are reused by later
ingestion runs. A downloaded statute is a snapshot, not an automatic live-law
update. Check the official source when presenting an answer as current law.

## Build and run with Docker

The image retains the complete official Ollama runtime, including its runners
and shared libraries. Ollama and uv image manifests are pinned by digest and
provide Linux amd64 and arm64 variants. Python packages are installed with
`uv sync --frozen --no-dev --no-editable`, including the project's license and
source files. All inputs to `COPY` are tracked source files; local `data/`,
environment files, and the host virtual environment are excluded.

```bash
docker build --pull -t mevzuat-rag .
docker volume create mevzuat-models
docker volume create mevzuat-data
docker run --rm --name mevzuat-rag \
  -p 127.0.0.1:7860:7860 \
  --mount type=volume,src=mevzuat-models,dst=/models \
  --mount type=volume,src=mevzuat-data,dst=/app/data \
  mevzuat-rag
```

The app binds to `0.0.0.0:7860` inside the container. This command exposes it
only on the host's loopback address, at <http://127.0.0.1:7860>. Ollama listens
on the container's loopback interface and does not need a published port.

Startup performs these steps, stopping with a nonzero exit status on failure:

1. Start Ollama and wait for its API to respond.
2. Download either model if absent from `/models`.
3. Run an embedding request and a one-token generation request to check that
   both models can execute. Generation uses the app's 16,384-token context size.
4. Download the official statute PDFs when not cached, then extract and chunk
   them from `/app/corpus/manifest.json` into `/app/data`.
5. Synchronize the Chroma index and start Gradio on port 7860.

Image construction needs network access for image registries, Ubuntu packages,
and locked Python packages. First startup also needs the Ollama model registry
and `mevzuat.gov.tr`; several GB of model downloads and CPU embedding work can
take substantial time. The image includes no model weights, prepared chunks,
or vector index. In the recorded arm64 smoke test, Docker had approximately
8 GB of memory and 15 CPUs available. With cached model weights and PDFs,
startup including index construction took 70 seconds; one sampled question
took 38.9 seconds. These are narrow local observations, not cold-start,
throughput or hosting-capacity guarantees. Provide sufficient RAM and disk
for the models, inference context and index. No particular free hosting tier
is asserted to fit them; GPU passthrough is not verified.

The container runs as UID 1000. Named volumes preserve `/models` and all
prepared data under `/app/data` across container replacement. If using bind
mounts instead, make those directories writable by UID 1000. After preparation,
requests use local inference and the stored index; later restarts still run
cached ingestion and incremental index synchronization. The health check
allows a 30-minute startup period and then checks the HTTP application. The
entrypoint supervises Ollama and Gradio; `tini` forwards shutdown signals and
reaps child processes.

Inspect startup and readiness from another terminal:

```bash
docker logs -f mevzuat-rag
docker inspect --format '{{.State.Health.Status}}' mevzuat-rag
curl --fail http://127.0.0.1:7860/
```

Finally, ask a question and open its citation links to verify the complete
generation path. An HTTP health response alone does not check answer quality.
Use `docker stop mevzuat-rag` to stop the demo; the named volumes remain.

`MEVZUAT_CHAT_MODEL` and `MEVZUAT_EMBED_MODEL` can be overridden with `docker run
-e ...`; the entrypoint prepares those models. Use a separate data volume when
changing embedding models, because an index cannot mix embedding identities.
`MEVZUAT_DATA_DIR` and `OLLAMA_MODELS` can change the data and weight paths;
adjust the corresponding mounts. The bundled entrypoint always uses its local
Ollama server. For an external server, use the local Python launch path with
`MEVZUAT_OLLAMA_URL` set to that server's URL instead.

## Optional Hugging Face Docker Space recipe (unverified)

This is a hosting recipe, not an existing deployment. First complete the local
Docker build, startup, and real-answer checks above on the target architecture.
Then, if choosing to publish, create a Docker Space and use this YAML metadata
at the top of the Space's README:

```yaml
---
title: Mevzuat RAG
sdk: docker
app_port: 7860
---
```

Include the source tree, manifest, `LICENSE`, lockfile, Dockerfile, and startup
script in that Space. The image runs as UID 1000 and the app already binds to
the expected interface and port. Configure writable persistent storage for
both data and models and set the path variables to match the mounted paths.
Without persistence, each replacement can repeat multi-GB downloads and
indexing. Verify available memory, disk, outbound access to the PDF/model
servers, and the platform's startup timeout before selecting hardware; this
project has not established that a free CPU tier can serve the models.

The platform's [Docker Space documentation](https://huggingface.co/docs/hub/spaces-sdks-docker)
describes port metadata, UID 1000 permissions, and runtime storage. Follow its
current storage instructions; do not assume `/data` exists during image build.
After launch, verify logs, a real answer, citation links, and persistence after
a restart before calling the Space ready.

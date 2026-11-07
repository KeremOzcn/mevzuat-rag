# Syntax: docker.io/ollama/ollama provides the ollama runtime; we add the app on top.
FROM docker.io/ollama/ollama:latest AS ollama

FROM python:3.12-slim

# ollama binary + shared libraries from the official image
COPY --from=ollama /bin/ollama /usr/local/bin/ollama
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgcc-s1 ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install the project first so layer caching survives corpus changes
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN pip install --no-cache-dir . && rm -rf src

# Corpus definition and (optionally) a pre-built index. If data/index is
# empty at startup, the app builds it from data/chunks — so we bake the
# chunks in and embed on first boot, keeping the image lean.
COPY corpus ./corpus
COPY data/chunks ./data/chunks

# Pre-pull models at build time so the container starts warm. In HF's
# datacenter these downloads are fast; the models add ~6 GB to the image.
ENV OLLAMA_MODELS=/models
RUN mkdir -p /models && (ollama serve &>/dev/null &) && sleep 3 \
    && ollama pull bge-m3 && ollama pull qwen2.5:7b && pkill ollama || true

ENV MEVZUAT_OLLAMA_URL=http://127.0.0.1:11434
EXPOSE 7860

# Start ollama, build the index if needed, then serve the app.
CMD ["sh", "-c", "(ollama serve &>/dev/null &) && sleep 3 && \
     python -c \"\
from pathlib import Path;\
from mevzuat_rag.indexing.build import get_collection, build_index;\
from mevzuat_rag.chat.clients import OllamaClient;\
col = get_collection(Path('data/index'));\
print('index chunks:', col.count());\
exit(0 if col.count() > 0 else 1)\" || \
     python -m mevzuat_rag.indexing ; \
     exec python -m mevzuat_rag.app --host 0.0.0.0 --port 7860"]
